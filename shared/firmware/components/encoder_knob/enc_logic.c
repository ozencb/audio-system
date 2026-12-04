#include "enc_logic.h"

void enc_init(enc_state_t *s, int counts_per_pct) {
  *s = (enc_state_t){.counts_per_pct = counts_per_pct > 0 ? counts_per_pct : 1, .volume = -1, .sent = -1};
}

void enc_remote(enc_state_t *s, int volume, uint32_t now_ms) {
  if (s->pending) return;  // the hand wins until its value is sent
  if (s->ever_sent && now_ms - s->last_send_ms < ENC_REMOTE_HOLDOFF_MS) return;
  s->volume = volume < 0 ? 0 : volume > 100 ? 100 : volume;
  s->sent = s->volume;
  s->acc = 0;
}

int enc_update(enc_state_t *s, int delta, uint32_t now_ms) {
  if (s->volume < 0) return -1;
  if (delta) {
    s->acc += delta;
    int step = s->acc / s->counts_per_pct;
    s->acc -= step * s->counts_per_pct;
    int v = s->volume + step;
    if (v <= 0 || v >= 100) {  // at a limit: drop the excess so reversing responds at once
      v = v < 0 ? 0 : v > 100 ? 100 : v;
      if ((v == 0 && s->acc < 0) || (v == 100 && s->acc > 0)) s->acc = 0;
    }
    if (v != s->volume) {
      if (!s->pending) s->sent_ms = now_ms;  // pace the first send of a turn from its start
      s->volume = v;
      s->pending = true;
      s->moved_ms = now_ms;
    }
  }
  if (!s->pending) return -1;
  if (now_ms - s->moved_ms < ENC_REPORT_IDLE_MS && now_ms - s->sent_ms < ENC_REPORT_MAX_MS) return -1;
  s->sent_ms = now_ms;
  if (now_ms - s->moved_ms >= ENC_REPORT_IDLE_MS) s->pending = false;
  if (s->volume == s->sent) return -1;
  s->sent = s->volume;
  s->last_send_ms = now_ms;
  s->ever_sent = true;
  return s->volume;
}
