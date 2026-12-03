#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "led_logic.h"

static int fails = 0;
#define EQ(a, b) do { long _a = (long)(a), _b = (long)(b); if (_a != _b) { printf("FAIL %s:%d  %s = %ld, want %ld\n", __FILE__, __LINE__, #a, _a, _b); fails++; } } while (0)

// reference: colour channel c (0-255) at brightness level (0-255) and global brightness (0-255), rounded to 10-bit duty
static long ref(double c, double level, double bright) { return lround(c / 255 * level / 255 * bright / 255 * LED_PWM_MAX); }
static void expect(rgb_t got, int line, double r, double g, double b, double level, double bright) {
  long w[3] = {ref(r, level, bright), ref(g, level, bright), ref(b, level, bright)}, h[3] = {got.r, got.g, got.b};
  for (int i = 0; i < 3; i++)
    if (labs(h[i] - w[i]) > 0) { printf("FAIL line %d ch %d: %ld, want %ld\n", line, i, h[i], w[i]); fails++; }
}
#define COL(got, ...) expect(got, __LINE__, __VA_ARGS__)
#define WHITE LED_WHITE_R, LED_WHITE_G, LED_WHITE_B
#define OFF(got) do { rgb_t _c = (got); EQ(_c.r + _c.g + _c.b, 0); } while (0)

int main(void) {
  led_inputs_t in = {0};

  // state priority
  in.wifi_up = false; in.wifi_down_ms = 0;            EQ(led_state(&in), LED_BOOT);
  in.wifi_down_ms = LED_WIFI_GIVEUP_MS - 1;           EQ(led_state(&in), LED_BOOT);
  in.wifi_down_ms = LED_WIFI_GIVEUP_MS;               EQ(led_state(&in), LED_NO_WIFI);
  in.wifi_up = true;                                  EQ(led_state(&in), LED_NO_SERVER);
  in.server_up = true;                                EQ(led_state(&in), LED_IDLE);
  in.audio_active = true;                             EQ(led_state(&in), LED_PLAYING);
  in.muted = true;                                    EQ(led_state(&in), LED_MUTED);
  in.ota = true;                                      EQ(led_state(&in), LED_OTA);
  in.fault = true;                                    EQ(led_state(&in), LED_FAULT);
  in = (led_inputs_t){.wifi_up = false, .wifi_down_ms = 99999, .ota = true};
  EQ(led_state(&in), LED_OTA);
  in = (led_inputs_t){.wifi_up = true, .server_up = false, .muted = true, .audio_active = true};
  EQ(led_state(&in), LED_NO_SERVER);

  // steady colours, then auto-dim
  COL(led_color(LED_PLAYING, 0, 0, 0), WHITE, 255, LED_BRIGHT);
  COL(led_color(LED_PLAYING, 0, LED_DIM_AFTER_MS - 1, 0), WHITE, 255, LED_BRIGHT);
  COL(led_color(LED_PLAYING, 0, LED_DIM_AFTER_MS, 0), WHITE, 255, LED_DIM);
  COL(led_color(LED_MUTED, 0, 0, 0), 255, 0, 0, 255, LED_BRIGHT);
  COL(led_color(LED_MUTED, 0, 20000, 0), 255, 0, 0, 255, LED_DIM);

  // blinks: fully off in the off phase, never dimmed
  COL(led_color(LED_NO_WIFI, 0, 99999, 0), 255, 0, 0, 255, LED_BRIGHT);
  OFF(led_color(LED_NO_WIFI, 300, 0, 0));
  COL(led_color(LED_NO_WIFI, 500, 0, 0), 255, 0, 0, 255, LED_BRIGHT);
  COL(led_color(LED_NO_SERVER, 0, 0, 0), 255, 64, 0, 255, LED_BRIGHT);
  OFF(led_color(LED_NO_SERVER, 600, 0, 0));
  COL(led_color(LED_FAULT, 0, 0, 0), 255, 0, 255, 255, LED_BRIGHT);
  OFF(led_color(LED_FAULT, 130, 0, 0));

  // breathes: floor at phase 0, full at half period
  COL(led_color(LED_BOOT, 0, 0, 0), 0, 0, 255, LED_BREATHE_MIN, LED_BRIGHT);
  COL(led_color(LED_BOOT, 1500, 0, 0), 0, 0, 255, 255, LED_BRIGHT);
  COL(led_color(LED_IDLE, 0, 0, 0), WHITE, LED_BREATHE_MIN, LED_BRIGHT);
  COL(led_color(LED_IDLE, 2000, 0, 0), WHITE, 255, LED_BRIGHT);
  COL(led_color(LED_IDLE, 2000, LED_DIM_AFTER_MS, 0), WHITE, 255, LED_DIM);
  COL(led_color(LED_OTA, 500, 99999, 0), 128, 0, 255, 255, LED_BRIGHT);

  // white keeps its mix through the whole breathe (the bug: blue rounded to 0 first -> yellow/red near dark)
  for (uint32_t t = 0; t < 4000; t += 10)
    for (int dim = 0; dim < 2; dim++) {
      rgb_t c = led_color(LED_IDLE, t, dim ? LED_DIM_AFTER_MS : 0, 0);
      if (c.b == 0 || c.g == 0) { printf("FAIL idle t=%u dim=%d: %u,%u,%u lost a channel\n", t, dim, c.r, c.g, c.b); fails++; break; }
      double want = (double)LED_WHITE_B / LED_WHITE_R, got = (double)c.b / c.r;
      if (fabs(got - want) > 0.25 * want) { printf("FAIL idle t=%u dim=%d: blue/red %.2f, want %.2f\n", t, dim, got, want); fails++; break; }
    }

  // flash: full-brightness white, overrides everything
  COL(led_color(LED_NO_WIFI, 300, 0, 1), WHITE, 255, 255);
  COL(led_color(LED_PLAYING, 0, 0, 150), WHITE, 255, 255);

  if (fails) { printf("%d failed\n", fails); return 1; }
  printf("all led_logic tests passed\n");
  return 0;
}
