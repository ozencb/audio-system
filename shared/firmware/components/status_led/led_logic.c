#include "led_logic.h"

led_state_t led_state(const led_inputs_t *in) {
  if (in->fault) return LED_FAULT;
  if (in->ota) return LED_OTA;
  if (!in->wifi_up) return in->wifi_down_ms >= LED_WIFI_GIVEUP_MS ? LED_NO_WIFI : LED_BOOT;
  if (!in->server_up) return LED_NO_SERVER;
  if (in->muted) return LED_MUTED;
  return in->audio_active ? LED_PLAYING : LED_IDLE;
}

static uint8_t blink(uint32_t t, uint32_t period) { return (t % period) < period / 2 ? 255 : 0; }

// triangle 0..255..0 over the period, squared so the eye sees an even breathe; never below LED_BREATHE_MIN
static uint8_t breathe(uint32_t t, uint32_t period) {
  uint32_t ph = t % period;
  uint32_t tri = ph < period / 2 ? ph * 510 / period : (period - ph) * 510 / period;
  if (tri > 255) tri = 255;
  return (uint8_t)(LED_BREATHE_MIN + tri * tri / 255 * (255 - LED_BREATHE_MIN) / 255);
}

// colour (0-255) x level (0-255) x global brightness (0-255) -> 10-bit duty, rounded (truncating dropped blue first)
static uint16_t ch(uint32_t c, uint32_t level, uint32_t bright) {
  const uint64_t den = 255ull * 255 * 255;
  return (uint16_t)(((uint64_t)c * level * bright * LED_PWM_MAX + den / 2) / den);
}

static rgb_t scale(rgb_t c, uint32_t level, uint32_t bright) {
  return (rgb_t){ch(c.r, level, bright), ch(c.g, level, bright), ch(c.b, level, bright)};
}

rgb_t led_color(led_state_t s, uint32_t t, uint32_t since_change_ms, uint32_t flash_left_ms) {
  static const rgb_t RED = {255, 0, 0}, BLUE = {0, 0, 255}, AMBER = {255, 64, 0},
                     PURPLE = {128, 0, 255}, MAGENTA = {255, 0, 255}, WHITE = {LED_WHITE_R, LED_WHITE_G, LED_WHITE_B};
  if (flash_left_ms > 0) return scale(WHITE, 255, 255);  // full brightness: stands out on white states

  uint32_t steady = since_change_ms >= LED_DIM_AFTER_MS ? LED_DIM : LED_BRIGHT;
  switch (s) {
    case LED_BOOT: return scale(BLUE, breathe(t, 3000), LED_BRIGHT);
    case LED_NO_WIFI: return scale(RED, blink(t, 500), LED_BRIGHT);
    case LED_NO_SERVER: return scale(AMBER, blink(t, 1000), LED_BRIGHT);
    case LED_PLAYING: return scale(WHITE, 255, steady);
    case LED_IDLE: return scale(WHITE, breathe(t, 4000), steady);
    case LED_MUTED: return scale(RED, 255, steady);
    case LED_OTA: return scale(PURPLE, breathe(t, 1000), LED_BRIGHT);
    case LED_FAULT: return scale(MAGENTA, blink(t, 250), LED_BRIGHT);
  }
  return (rgb_t){0, 0, 0};
}
