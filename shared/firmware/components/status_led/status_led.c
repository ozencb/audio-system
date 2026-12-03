#include "status_led.h"

#include "driver/ledc.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include <math.h>
#include <stdio.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "led_logic.h"
#include "sdkconfig.h"

#define TICK_MS 20
#define AUDIO_TIMEOUT_MS 1500  // no wire chunk for this long = idle/paused
#define FLASH_MS 150
#define LEVEL_LOG_MS 10000   // audio level log period (diagnoses "playing but silent")
#define PWM_HZ 25000           // above hearing: the LED shares ground with the audio path
// Resync storm (2026-12-03): the speaker, at RSSI -54 with the mixer off, went into ~15 hard resyncs/s with ping
// 100-450 ms for 10 min; a reboot cleared it at once (ping 4-40 ms, same RSSI). So recover instead of stuttering.
#define STORM_RESYNCS 30       // hard resyncs per LEVEL_LOG_MS period that count as a storm (track change: < 5)
#define STORM_PERIODS 3        // consecutive storm periods before acting: reconnect WiFi, then reboot
#define STORM_RESET_MS 600000  // a storm this long after the reconnect starts over at the reconnect

static const char *TAG = "status_led";
static const int GPIO[3] = {CONFIG_STATUS_LED_GPIO_R, CONFIG_STATUS_LED_GPIO_G, CONFIG_STATUS_LED_GPIO_B};
static const ledc_channel_t CH[3] = {LEDC_CHANNEL_5, LEDC_CHANNEL_6, LEDC_CHANNEL_7};

static volatile bool s_wifi_up, s_server_up, s_muted, s_ota, s_fault, s_have_settings;
static volatile uint32_t s_wifi_down_since, s_last_audio, s_flash_until;
static volatile int s_volume = -1;
static volatile uint16_t s_peak, s_out_peak;
static volatile uint32_t s_resyncs;

static uint32_t now_ms(void) { return (uint32_t)(esp_timer_get_time() / 1000); }

void status_led_server(bool connected) {
  // early boot logs never reach the UDP logger, so repeat why we last reset once the server is up
  if (connected) ESP_LOGW(TAG, "up %lu s, last reset reason %d", (unsigned long)(now_ms() / 1000), (int)esp_reset_reason());
  s_server_up = connected;
  if (!connected) s_have_settings = false;
}
void status_led_audio(void) { s_last_audio = now_ms(); }
void status_led_ota(bool active) { s_ota = active; }
void status_led_fault(bool on) { s_fault = on; }
void status_led_flash(void) { s_flash_until = now_ms() + FLASH_MS; }
void status_led_audio_peak(uint16_t peak) {
  if (peak > s_peak) s_peak = peak;
}
void status_led_out_peak(uint16_t peak) {
  if (peak > s_out_peak) s_out_peak = peak;
}
void status_led_resync(void) { s_resyncs++; }

static void storm_check(uint32_t t, uint32_t resyncs) {
  static int periods;
  static uint32_t reconnected_at;
  periods = resyncs >= STORM_RESYNCS ? periods + 1 : 0;
  if (periods < STORM_PERIODS) return;
  periods = 0;
  if (!reconnected_at || t - reconnected_at > STORM_RESET_MS) {
    ESP_LOGW(TAG, "resync storm (%lu in 10 s): reconnecting WiFi", (unsigned long)resyncs);
    reconnected_at = t;
    esp_wifi_disconnect();  // wifi_interface's handler reconnects, to the strongest AP
  } else {
    ESP_LOGE(TAG, "resync storm persists after WiFi reconnect (%lu in 10 s): rebooting", (unsigned long)resyncs);
    vTaskDelay(pdMS_TO_TICKS(500));  // let the UDP logger send it
    esp_restart();
  }
}

void status_led_settings(bool muted, int volume) {
  if (s_have_settings && volume != s_volume) status_led_flash();
  s_muted = muted;
  s_volume = volume;
  s_have_settings = true;
}

static void net_event(void *arg, esp_event_base_t base, int32_t id, void *data) {
  if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
    s_wifi_up = true;
  } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED && s_wifi_up) {
    s_wifi_up = false;
    s_wifi_down_since = now_ms();
  }
}

static void fmt_level(char *buf, size_t n, uint16_t p) {
  if (p == 0) snprintf(buf, n, "silence");
  else snprintf(buf, n, "%.0f dBFS", 20.0f * log10f(p / 32768.0f));
}

// "in" = decoded by the FLAC decoder, "out" = written to I2S for the DAC (after volume). Diagnoses
// "LED white, logs fine, but no sound": in+out music => DAC/hardware; in music, out silence => player.
static void log_level(uint32_t t) {
  static uint32_t next;
  if ((int32_t)(t - next) < 0) return;
  next = t + LEVEL_LOG_MS;
  uint16_t in = s_peak, out = s_out_peak;
  uint32_t resyncs = s_resyncs;
  s_peak = s_out_peak = 0;
  s_resyncs = 0;
  storm_check(t, resyncs);
  if (!s_last_audio || t - s_last_audio > AUDIO_TIMEOUT_MS) return;  // only while audio is arriving
  char a[16], b[16];
  fmt_level(a, sizeof a, in);
  fmt_level(b, sizeof b, out);
  wifi_ap_record_t ap = {0};
  esp_wifi_sta_get_ap_info(&ap);
  // ap .. ch: which AP/channel we're on, to tell AP-side from node-side trouble in a storm
  ESP_LOGI(TAG, "audio level: in %s, out %s (vol %d%s), resyncs %lu, rssi %d, ap %02x:%02x:%02x ch %d", a, b,
           s_volume, s_muted ? ", muted" : "", (unsigned long)resyncs, ap.rssi, ap.bssid[3], ap.bssid[4],
           ap.bssid[5], ap.primary);
}

static void led_task(void *arg) {
  led_state_t last = LED_BOOT;
  uint32_t changed_at = now_ms();
  for (;;) {
    uint32_t t = now_ms();
    log_level(t);
    led_inputs_t in = {
        .wifi_up = s_wifi_up,
        .wifi_down_ms = t - s_wifi_down_since,
        .server_up = s_server_up,
        .audio_active = s_last_audio && (t - s_last_audio) < AUDIO_TIMEOUT_MS,
        .muted = s_muted,
        .ota = s_ota,
        .fault = s_fault,
    };
    led_state_t st = led_state(&in);
    uint32_t flash_left = (int32_t)(s_flash_until - t) > 0 ? s_flash_until - t : 0;
    if (st != last || flash_left) {
      if (st != last)
        ESP_LOGI(TAG, "state %d -> %d (wifi %d, server %d, audio %d, muted %d)", last, st, in.wifi_up, in.server_up,
                 in.audio_active, in.muted);
      last = st;
      changed_at = t;
    }
    rgb_t c = led_color(st, t, t - changed_at, flash_left);
    const uint16_t duty[3] = {c.r, c.g, c.b};
    for (int i = 0; i < 3; i++) {
      ledc_set_duty(LEDC_LOW_SPEED_MODE, CH[i], duty[i]);
      ledc_update_duty(LEDC_LOW_SPEED_MODE, CH[i]);
    }
    vTaskDelay(pdMS_TO_TICKS(TICK_MS));
  }
}

void status_led_init(void) {
#if CONFIG_STATUS_LED_ENABLE
  s_wifi_down_since = now_ms();
  ledc_timer_config_t tc = {
      .speed_mode = LEDC_LOW_SPEED_MODE,
      .timer_num = LEDC_TIMER_3,
      .duty_resolution = LEDC_TIMER_10_BIT,  // = LED_PWM_MAX
      .freq_hz = PWM_HZ,
      .clk_cfg = LEDC_USE_XTAL_CLK,  // 40 MHz, independent of APB (which drops with power management); 10 bit @ 25 kHz needs > 25.6 MHz
  };
  ESP_ERROR_CHECK(ledc_timer_config(&tc));
  for (int i = 0; i < 3; i++) {
    ledc_channel_config_t cc = {
        .gpio_num = GPIO[i],
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = CH[i],
        .timer_sel = LEDC_TIMER_3,
        .duty = 0,
        .flags.output_invert = 1,  // common anode: pin low = LED on
    };
    ESP_ERROR_CHECK(ledc_channel_config(&cc));
  }
  ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, net_event, NULL));
  ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, net_event, NULL));
  xTaskCreate(led_task, "status_led", 4096, NULL, 2, NULL);  // ESP_LOGI with many args needs > 2.5 kB
  ESP_LOGI(TAG, "on GPIO R%d G%d B%d", GPIO[0], GPIO[1], GPIO[2]);
#endif
}
