// Track keys: debounce + press/hold decoding and JSON-RPC request builders. Pure C, host-tested.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define KEYS_DEBOUNCE_MS 20

typedef enum { KEY_PREV, KEY_PLAY, KEY_NEXT, KEY_COUNT } key_id_t;
#define KEYS_RECAL_MS 5000  // hold Prev + Next together this long = recalibrate the motorized knob

// ACT_VOLUME is never returned by keys_update: track_keys uses it to queue a knob volume change
typedef enum { ACT_NONE, ACT_PREV, ACT_NEXT, ACT_PLAYPAUSE, ACT_MUTE, ACT_RECAL, ACT_VOLUME } key_action_t;

typedef struct {
  bool raw[KEY_COUNT], stable[KEY_COUNT];
  uint32_t raw_since[KEY_COUNT], down_since[KEY_COUNT];
  bool hold_fired, recal_fired, both_down;
  uint32_t both_since;
  uint32_t hold_ms;
} keys_state_t;

void keys_init(keys_state_t *s, uint32_t hold_ms);
// pressed[] = raw level (true = pressed). Prev/Next act on press, Play/Pause on release,
// Play held >= hold_ms = mute toggle (once; the release then does nothing).
// Prev + Next both held >= KEYS_RECAL_MS = ACT_RECAL (once per hold).
key_action_t keys_update(keys_state_t *s, const bool pressed[KEY_COUNT], uint32_t now_ms);

#define KEYS_TAP_GAP_MS 350  // a release followed by this much quiet ends the press count

typedef struct {
  bool raw, stable;
  uint32_t raw_since, down_since, up_since;
  int taps;
  bool hold_fired;
  uint32_t hold_ms;
} keys_single_t;

void keys_single_init(keys_single_t *s, uint32_t hold_ms);
// One key (light pipe). 1 tap = ACT_PLAYPAUSE, 2 = ACT_NEXT, 3 = ACT_PREV, 4+ = ACT_NONE, emitted
// KEYS_TAP_GAP_MS after the last release. Held >= hold_ms = ACT_MUTE once; that press is not a tap.
key_action_t keys_single_update(keys_single_t *s, bool pressed, uint32_t now_ms);

// Return the request length, or -1 if it does not fit.
int keys_build_stream_control(char *buf, size_t len, int id, const char *stream, const char *command);
int keys_build_set_volume(char *buf, size_t len, int id, const char *client, int percent, bool muted);
