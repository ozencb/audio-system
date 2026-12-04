#include "encoder_knob.h"

#include "sdkconfig.h"

#if CONFIG_ENCODER_KNOB_ENABLE

#include "driver/gpio.h"
#include "driver/pulse_cnt.h"
#include "enc_logic.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "track_keys.h"

#define TICK_MS 10
#define PCNT_LIMIT 10000
#define GLITCH_NS 1000

static const char *TAG = "encoder_knob";
static pcnt_unit_handle_t s_unit;
static enc_state_t s_enc;
static portMUX_TYPE s_lock = portMUX_INITIALIZER_UNLOCKED;

static uint32_t now_ms(void) { return (uint32_t)(esp_timer_get_time() / 1000); }

static void knob_task(void *arg) {
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(TICK_MS));
    int count = 0;
    pcnt_unit_get_count(s_unit, &count);
    if (count) pcnt_unit_clear_count(s_unit);
#if CONFIG_ENCODER_KNOB_INVERT
    count = -count;
#endif
    taskENTER_CRITICAL(&s_lock);
    int vol = enc_update(&s_enc, count, now_ms());
    taskEXIT_CRITICAL(&s_lock);
    if (vol >= 0) track_keys_send_volume(vol);
  }
}

void encoder_knob_remote_volume(int volume) {
  taskENTER_CRITICAL(&s_lock);
  enc_remote(&s_enc, volume, now_ms());
  taskEXIT_CRITICAL(&s_lock);
}

void encoder_knob_init(void) {
  enc_init(&s_enc, CONFIG_ENCODER_KNOB_COUNTS_PER_PCT);
  pcnt_unit_config_t unit_cfg = {.low_limit = -PCNT_LIMIT, .high_limit = PCNT_LIMIT};
  ESP_ERROR_CHECK(pcnt_new_unit(&unit_cfg, &s_unit));
  pcnt_glitch_filter_config_t filt = {.max_glitch_ns = GLITCH_NS};
  ESP_ERROR_CHECK(pcnt_unit_set_glitch_filter(s_unit, &filt));
  // full quadrature (x4): each channel counts both edges of its pin, direction from the other pin's level
  pcnt_chan_config_t a_cfg = {.edge_gpio_num = CONFIG_ENCODER_KNOB_GPIO_A, .level_gpio_num = CONFIG_ENCODER_KNOB_GPIO_B};
  pcnt_chan_config_t b_cfg = {.edge_gpio_num = CONFIG_ENCODER_KNOB_GPIO_B, .level_gpio_num = CONFIG_ENCODER_KNOB_GPIO_A};
  pcnt_channel_handle_t a, b;
  ESP_ERROR_CHECK(pcnt_new_channel(s_unit, &a_cfg, &a));
  ESP_ERROR_CHECK(pcnt_new_channel(s_unit, &b_cfg, &b));
  ESP_ERROR_CHECK(pcnt_channel_set_edge_action(a, PCNT_CHANNEL_EDGE_ACTION_DECREASE, PCNT_CHANNEL_EDGE_ACTION_INCREASE));
  ESP_ERROR_CHECK(pcnt_channel_set_level_action(a, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE));
  ESP_ERROR_CHECK(pcnt_channel_set_edge_action(b, PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_DECREASE));
  ESP_ERROR_CHECK(pcnt_channel_set_level_action(b, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE));
  gpio_pullup_en(CONFIG_ENCODER_KNOB_GPIO_A);
  gpio_pullup_en(CONFIG_ENCODER_KNOB_GPIO_B);
  ESP_ERROR_CHECK(pcnt_unit_enable(s_unit));
  ESP_ERROR_CHECK(pcnt_unit_clear_count(s_unit));
  ESP_ERROR_CHECK(pcnt_unit_start(s_unit));
  xTaskCreate(knob_task, "encoder_knob", 3072, NULL, 5, NULL);
  ESP_LOGI(TAG, "on GPIO A %d B %d, %d counts per %%", CONFIG_ENCODER_KNOB_GPIO_A, CONFIG_ENCODER_KNOB_GPIO_B,
           CONFIG_ENCODER_KNOB_COUNTS_PER_PCT);
}

#else

void encoder_knob_init(void) {}
void encoder_knob_remote_volume(int volume) {}

#endif
