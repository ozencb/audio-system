#include "motor_knob.h"

#include "sdkconfig.h"

#if CONFIG_MOTOR_KNOB_ENABLE

#include <stdlib.h>
#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "knob_logic.h"
#include "nvs.h"
#include "track_keys.h"

#define TICK_MS 10
#define ADC_AVG 16
#define PWM_HZ 20000         // above hearing
#define PWM_MAX 1023         // 10-bit
#define MOVE_TIMEOUT_MS 15000
#define STALL_MS 600         // driving but the position moved less than STALL_MIN: end stop or stuck
#define STALL_MIN 3
#define USER_WINS 20         // position moved this far against the motor within STALL_MS: a hand is on it
#define LOCAL_HOLDOFF_MS 1000  // ignore server volume this long after a hand turn (echo of our own sends)
#define CAL_PERIOD_MS 25
#define CAL_STALL_MS 400
#define CAL_STALL_COUNTS 8
#define CAL_MAX_SAMPLES 1000  // 25 s at CAL_PERIOD_MS; a full sweep takes ~9-12 s
#define NVS_NS "knob"
#define SLEEP_PIN CONFIG_MOTOR_KNOB_GPIO_SLEEP  // -1: STBY left on the module's own pull-up (driver always awake)

static const char *TAG = "motor_knob";
static const char BY_HAND[] = "turned by hand";
static const ledc_channel_t CH_IN1 = LEDC_CHANNEL_3, CH_IN2 = LEDC_CHANNEL_4;

static adc_oneshot_unit_handle_t s_adc;
static adc_channel_t s_chan;
static knob_table_t s_table;
static int8_t s_pol = 1;  // +1: AO1 high turns the knob CW (ADC up)
static bool s_ready;
static volatile int s_target = -1;  // permille, set by the server; -1 = none
static volatile bool s_recal;
static volatile uint32_t s_local_ms;

static uint32_t now_ms(void) { return (uint32_t)(esp_timer_get_time() / 1000); }

static int read_adc(void) {
  int sum = 0, v;
  for (int i = 0; i < ADC_AVG; i++) {
    adc_oneshot_read(s_adc, s_chan, &v);
    sum += v;
  }
  return sum / ADC_AVG;
}

// Signed permille duty, > 0 = toward CW. 0 = brake, then sleep.
static void motor(int duty) {
  int d = duty * s_pol, pwm = abs(d) * PWM_MAX / 1000;
  if (duty && SLEEP_PIN >= 0) gpio_set_level(SLEEP_PIN, 1);
  ledc_set_duty(LEDC_LOW_SPEED_MODE, CH_IN1, d == 0 ? PWM_MAX : d > 0 ? pwm : 0);
  ledc_set_duty(LEDC_LOW_SPEED_MODE, CH_IN2, d == 0 ? PWM_MAX : d < 0 ? pwm : 0);
  ledc_update_duty(LEDC_LOW_SPEED_MODE, CH_IN1);
  ledc_update_duty(LEDC_LOW_SPEED_MODE, CH_IN2);
  if (!duty) {
    vTaskDelay(pdMS_TO_TICKS(50));  // brake (both high), then coast asleep: no switching while idle
    ledc_set_duty(LEDC_LOW_SPEED_MODE, CH_IN1, 0);
    ledc_set_duty(LEDC_LOW_SPEED_MODE, CH_IN2, 0);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, CH_IN1);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, CH_IN2);
    if (SLEEP_PIN >= 0) gpio_set_level(SLEEP_PIN, 0);
  }
}

// Drive one way at full speed until the ADC stops changing. Optionally record the sweep.
static int sweep(int dir, uint16_t *samples, int max) {
  int n = 0, ref = read_adc();
  uint32_t ref_ms = now_ms(), start = ref_ms;
  motor(dir * 1000);
  while (now_ms() - start < 25000) {
    vTaskDelay(pdMS_TO_TICKS(CAL_PERIOD_MS));
    int v = read_adc();
    if (samples && n < max) samples[n++] = (uint16_t)v;
    if (abs(v - ref) > CAL_STALL_COUNTS) {
      ref = v;
      ref_ms = now_ms();
    } else if (now_ms() - ref_ms >= CAL_STALL_MS) {
      break;
    }
  }
  motor(0);
  int tail = CAL_STALL_MS / CAL_PERIOD_MS;  // the stalled samples at the end are not travel
  return n > tail ? n - tail : 0;
}

static bool calibrate(void) {
  ESP_LOGW(TAG, "calibrating: the knob turns to both ends (~25 s)");
  // which way does AO1 turn it? nudge one way, then the other if it sat on an end stop
  s_pol = 1;
  int a0 = read_adc();
  ESP_LOGW(TAG, "pads idle: IN1 %d IN2 %d", gpio_get_level(CONFIG_MOTOR_KNOB_GPIO_IN1), gpio_get_level(CONFIG_MOTOR_KNOB_GPIO_IN2));
  motor(1000);
  vTaskDelay(pdMS_TO_TICKS(100));
  ESP_LOGW(TAG, "pads driving +: IN1 %d IN2 %d (expect 1 0 or 0 1)", gpio_get_level(CONFIG_MOTOR_KNOB_GPIO_IN1), gpio_get_level(CONFIG_MOTOR_KNOB_GPIO_IN2));
  vTaskDelay(pdMS_TO_TICKS(4900));
  motor(0);
  int a1 = read_adc();
  if (abs(a1 - a0) > 30) {
    s_pol = a1 > a0 ? 1 : -1;
  } else {
    motor(-1000);
    vTaskDelay(pdMS_TO_TICKS(5000));
    motor(0);
    int a2 = read_adc();
    if (abs(a2 - a1) <= 30) {
      ESP_LOGE(TAG, "calibration failed: pot reading did not change (ADC %d -> %d -> %d)", a0, a1, a2);
      return false;
    }
    s_pol = a2 < a1 ? 1 : -1;
  }
  sweep(-1, NULL, 0);  // to the CCW stop
  static uint16_t samples[CAL_MAX_SAMPLES];
  int n = sweep(1, samples, CAL_MAX_SAMPLES);
  if (knob_table_build(&s_table, samples, n) != 0) {
    ESP_LOGE(TAG, "calibration failed: %d samples, ADC %d..%d", n, n ? samples[0] : 0, n ? samples[n - 1] : 0);
    return false;
  }
  nvs_handle_t h;
  if (nvs_open(NVS_NS, NVS_READWRITE, &h) == ESP_OK) {
    nvs_set_blob(h, "table", &s_table, sizeof s_table);
    nvs_set_i8(h, "pol", s_pol);
    nvs_commit(h);
    nvs_close(h);
  }
  ESP_LOGW(TAG, "calibrated: %d samples, ADC %d..%d, polarity %d", n, s_table.adc[0], s_table.adc[KNOB_TABLE_N - 1], s_pol);
  return true;
}

static bool load(void) {
  nvs_handle_t h = 0;
  size_t len = sizeof s_table;
  bool ok = nvs_open(NVS_NS, NVS_READONLY, &h) == ESP_OK && nvs_get_blob(h, "table", &s_table, &len) == ESP_OK &&
            len == sizeof s_table && nvs_get_i8(h, "pol", &s_pol) == ESP_OK;
  if (h) nvs_close(h);
  return ok;
}

static void knob_task(void *arg) {
#if CONFIG_MOTOR_KNOB_HAS_MOTOR
  s_ready = load() || calibrate();
#else
  knob_table_default(&s_table);  // no motor to calibrate with: plain volume pot on a standard A taper
  s_ready = true;
  ESP_LOGW(TAG, "no-motor mode: knob sets volume, does not follow the app");
#endif
  knob_reporter_t rep;
  int pos = s_ready ? knob_pos_from_adc(&s_table, read_adc()) : 0;
  knob_reporter_init(&rep, pos);
  int moving_to = -1, check_pos = pos;
  uint32_t move_start = 0, check_ms = 0;
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(TICK_MS));
    if (s_recal) {
      s_recal = false;
      moving_to = -1;
      s_ready = calibrate();
      knob_reporter_sync(&rep, knob_pos_from_adc(&s_table, read_adc()));
    }
    uint32_t now = now_ms();
    if (!s_ready) {  // not calibrated: log the raw pot reading so the wiring can be checked by hand
      static int last_raw = -100;
      static uint32_t last_log;
      int raw = read_adc();
      if (abs(raw - last_raw) > 40 && now - last_log > 300) {
        ESP_LOGW(TAG, "not calibrated (hold Prev + Next 5 s to retry); pot ADC %d", raw);
        last_raw = raw;
        last_log = now;
      }
      continue;
    }
    static int filt = -1;  // IIR: the raw reading jitters ~±40 counts
    int raw = read_adc();
    filt = filt < 0 ? raw * 8 : filt + raw - filt / 8;
    pos = knob_pos_from_adc(&s_table, filt / 8);

    if (moving_to < 0 && s_target >= 0) {  // start a move to the app's volume
      moving_to = s_target;
      s_target = -1;
      move_start = check_ms = now;
      check_pos = pos;
    }
    if (moving_to >= 0) {
      int duty = knob_drive_duty(pos, moving_to);
      const char *stop = duty == 0 ? NULL : now - move_start > MOVE_TIMEOUT_MS ? "timeout" : NULL;
      if (duty && now - check_ms >= STALL_MS) {
        int progress = (pos - check_pos) * (duty > 0 ? 1 : -1);
        if (progress <= -USER_WINS) stop = BY_HAND;
        else if (progress < STALL_MIN) stop = "stalled";
        check_pos = pos;
        check_ms = now;
      }
      if (duty && !stop) {
        motor(duty);
        continue;
      }
      motor(0);
      if (stop) ESP_LOGW(TAG, "move to %d %% stopped (%s) at %d %%", moving_to / 10, stop, pos / 10);
      moving_to = -1;
      if (stop != BY_HAND) {  // a hand turn is reported below, like any other
        knob_reporter_sync(&rep, knob_pos_from_adc(&s_table, read_adc()));
        continue;
      }
      s_local_ms = now;
    }
    int vol = knob_reporter_update(&rep, pos, now);
    if (rep.pending) s_local_ms = now;
    if (vol >= 0) track_keys_send_volume(vol);
  }
}

void motor_knob_remote_volume(int volume) {
#if !CONFIG_MOTOR_KNOB_HAS_MOTOR
  return;  // no motor: the knob does not follow the app
#endif
  if (now_ms() - s_local_ms < LOCAL_HOLDOFF_MS) return;  // the echo of a hand turn, or it would fight the hand
  s_target = volume < 0 ? 0 : volume > 100 ? 1000 : volume * 10;
}

static void request_recal(void) { s_recal = true; }

void motor_knob_init(void) {
  adc_unit_t unit;
  ESP_ERROR_CHECK(adc_oneshot_io_to_channel(CONFIG_MOTOR_KNOB_GPIO_ADC, &unit, &s_chan));
  adc_oneshot_unit_init_cfg_t ucfg = {.unit_id = unit};
  ESP_ERROR_CHECK(adc_oneshot_new_unit(&ucfg, &s_adc));
  adc_oneshot_chan_cfg_t ccfg = {.atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12};
  ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc, s_chan, &ccfg));

  if (SLEEP_PIN >= 0) {
    gpio_config_t io = {.pin_bit_mask = 1ULL << SLEEP_PIN, .mode = GPIO_MODE_OUTPUT};
    gpio_config(&io);
    gpio_set_level(SLEEP_PIN, 0);
  }
  const int diag[3] = {CONFIG_MOTOR_KNOB_GPIO_IN1, CONFIG_MOTOR_KNOB_GPIO_IN2, 47};  // diagnostics; 47 = unconnected control
  for (int k = 0, pin = diag[0]; k < 3; k++, pin = k < 3 ? diag[k] : 0) {
    gpio_config_t t = {.pin_bit_mask = 1ULL << pin, .mode = GPIO_MODE_INPUT_OUTPUT};
    gpio_config(&t);
    gpio_set_level(pin, 0);
    esp_rom_delay_us(50);
    int lo = gpio_get_level(pin);
    gpio_set_level(pin, 1);
    esp_rom_delay_us(50);
    int hi = gpio_get_level(pin);
    gpio_set_level(pin, 0);
    ESP_LOGW(TAG, "plain GPIO%d: set 0 reads %d, set 1 reads %d", pin, lo, hi);
  }
  ledc_timer_config_t tc = {.speed_mode = LEDC_LOW_SPEED_MODE, .timer_num = LEDC_TIMER_2,
                            .duty_resolution = LEDC_TIMER_10_BIT, .freq_hz = PWM_HZ, .clk_cfg = LEDC_USE_XTAL_CLK};  // LEDC timers share one clock: XTAL, like status_led
  ESP_ERROR_CHECK(ledc_timer_config(&tc));
  const int pins[2] = {CONFIG_MOTOR_KNOB_GPIO_IN1, CONFIG_MOTOR_KNOB_GPIO_IN2};
  const ledc_channel_t chs[2] = {CH_IN1, CH_IN2};
  for (int i = 0; i < 2; i++) {
    ledc_channel_config_t cc = {.gpio_num = pins[i], .speed_mode = LEDC_LOW_SPEED_MODE, .channel = chs[i],
                                .timer_sel = LEDC_TIMER_2, .duty = 0};
    ESP_ERROR_CHECK(ledc_channel_config(&cc));
    gpio_input_enable(pins[i]);  // diagnostics: read the pad level back while LEDC drives it
  }
  track_keys_on_recal(request_recal);
  xTaskCreate(knob_task, "motor_knob", 4096, NULL, 5, NULL);
  ESP_LOGI(TAG, "pot ADC GPIO%d, motor IN1 %d IN2 %d SLP %d", CONFIG_MOTOR_KNOB_GPIO_ADC, CONFIG_MOTOR_KNOB_GPIO_IN1,
           CONFIG_MOTOR_KNOB_GPIO_IN2, CONFIG_MOTOR_KNOB_GPIO_SLEEP);
}

#else

void motor_knob_init(void) {}
void motor_knob_remote_volume(int volume) {}

#endif
