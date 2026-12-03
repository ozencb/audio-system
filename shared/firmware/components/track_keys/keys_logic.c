#include "keys_logic.h"

#include <stdio.h>
#include <string.h>

void keys_init(keys_state_t *s, uint32_t hold_ms) {
  memset(s, 0, sizeof *s);
  s->hold_ms = hold_ms;
}

key_action_t keys_update(keys_state_t *s, const bool pressed[KEY_COUNT], uint32_t now_ms) {
  key_action_t act = ACT_NONE;
  for (int k = 0; k < KEY_COUNT; k++) {
    if (pressed[k] != s->raw[k]) {
      s->raw[k] = pressed[k];
      s->raw_since[k] = now_ms;
      continue;
    }
    if (s->stable[k] != s->raw[k] && now_ms - s->raw_since[k] >= KEYS_DEBOUNCE_MS) {
      s->stable[k] = s->raw[k];
      if (s->stable[k]) {
        s->down_since[k] = now_ms;
        if (k == KEY_PLAY) s->hold_fired = false;
        if (k == KEY_PREV && act == ACT_NONE) act = ACT_PREV;
        if (k == KEY_NEXT && act == ACT_NONE) act = ACT_NEXT;
      } else if (k == KEY_PLAY && !s->hold_fired && act == ACT_NONE) {
        act = ACT_PLAYPAUSE;
      }
    }
    if (k == KEY_PLAY && s->stable[k] && !s->hold_fired && now_ms - s->down_since[k] >= s->hold_ms) {
      s->hold_fired = true;
      if (act == ACT_NONE) act = ACT_MUTE;
    }
  }
  bool both = s->stable[KEY_PREV] && s->stable[KEY_NEXT];
  if (both && !s->both_down) {
    s->both_since = now_ms;
    s->recal_fired = false;
  }
  s->both_down = both;
  if (both && !s->recal_fired && now_ms - s->both_since >= KEYS_RECAL_MS) {
    s->recal_fired = true;
    if (act == ACT_NONE) act = ACT_RECAL;
  }
  return act;
}

static int fit(int n, size_t len) { return (n < 0 || (size_t)n >= len) ? -1 : n; }

int keys_build_stream_control(char *buf, size_t len, int id, const char *stream, const char *command) {
  return fit(snprintf(buf, len,
                      "{\"id\":%d,\"jsonrpc\":\"2.0\",\"method\":\"Stream.Control\",\"params\":{\"id\":\"%s\",\"command\":\"%s\"}}\r\n",
                      id, stream, command),
             len);
}

int keys_build_set_volume(char *buf, size_t len, int id, const char *client, int percent, bool muted) {
  return fit(snprintf(buf, len,
                      "{\"id\":%d,\"jsonrpc\":\"2.0\",\"method\":\"Client.SetVolume\",\"params\":{\"id\":\"%s\",\"volume\":{\"muted\":%s,\"percent\":%d}}}\r\n",
                      id, client, muted ? "true" : "false", percent),
             len);
}
