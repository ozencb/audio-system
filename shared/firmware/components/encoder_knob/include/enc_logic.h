// Grille encoder: quadrature counts -> volume %, with paced reporting. Pure C, host-tested.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define ENC_REPORT_IDLE_MS 150  // send once the knob has rested this long
#define ENC_REPORT_MAX_MS 400   // ...or at least this often while it keeps turning
#define ENC_REMOTE_HOLDOFF_MS 1000  // ignore server volume this long after a send (late echoes of our own sends)

typedef struct {
  int counts_per_pct;
  int volume;  // current volume %, -1 = unknown (no server settings yet)
  int acc;     // counts not yet turned into a whole %
  int sent;    // last % sent, -1 = none
  bool pending;  // local turn not yet sent
  uint32_t moved_ms, sent_ms;
  uint32_t last_send_ms;
  bool ever_sent;
} enc_state_t;

void enc_init(enc_state_t *s, int counts_per_pct);
// server volume; ignored while a local turn is pending and for ENC_REMOTE_HOLDOFF_MS after a send
void enc_remote(enc_state_t *s, int volume, uint32_t now_ms);
// delta = counts since the last call (signed). Returns a volume % to send, or -1.
int enc_update(enc_state_t *s, int delta, uint32_t now_ms);
