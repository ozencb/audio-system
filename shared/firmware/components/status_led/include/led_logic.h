// Pure status-LED logic (no ESP-IDF): device state + time -> RGB. Host-tested in test_host/.
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef enum {
  LED_BOOT,        // booting / connecting WiFi: blue slow breathe
  LED_NO_WIFI,     // WiFi down > LED_WIFI_GIVEUP_MS: red 2 Hz blink
  LED_NO_SERVER,   // WiFi OK, no snapserver: amber 1 Hz blink
  LED_PLAYING,     // audio arriving: white solid
  LED_IDLE,        // connected, no audio: white slow breathe
  LED_MUTED,       // muted from the app: red solid
  LED_OTA,         // OTA update: purple fast breathe
  LED_FAULT,       // fault: magenta fast blink
} led_state_t;

typedef struct {
  bool wifi_up;
  uint32_t wifi_down_ms;  // how long WiFi has been down (ignored when up)
  bool server_up;
  bool audio_active;      // a wire chunk arrived recently
  bool muted;
  bool ota;
  bool fault;
} led_inputs_t;

typedef struct {
  uint16_t r, g, b;  // PWM duty, 0..LED_PWM_MAX
} rgb_t;

#define LED_PWM_MAX 1023  // 10-bit: fine enough that the colour mix holds near dark

#define LED_WIFI_GIVEUP_MS 30000
#define LED_DIM_AFTER_MS 10000
// white mix (0-255 per channel): blue/green LEDs look brighter than red, which also has the larger resistor
#define LED_WHITE_R 255
#define LED_WHITE_G 200
#define LED_WHITE_B 120
#define LED_BRIGHT 128  // global brightness, 0-255
#define LED_DIM 38      // after LED_DIM_AFTER_MS without a change (steady states only)
#define LED_BREATHE_MIN 20  // breathe floor (0-255): below ~8% the channels stop holding the colour mix

led_state_t led_state(const led_inputs_t *in);
// t_ms: free-running clock; since_change_ms: time since the state changed or the last flash;
// flash_left_ms: >0 while a white "volume/key" flash is showing.
rgb_t led_color(led_state_t s, uint32_t t_ms, uint32_t since_change_ms, uint32_t flash_left_ms);
