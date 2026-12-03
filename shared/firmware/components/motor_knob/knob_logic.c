#include "knob_logic.h"

#include <math.h>
#include <stdlib.h>

#define MOVE_MIN 5  // permille; smaller changes are ADC noise

int knob_table_build(knob_table_t *t, const uint16_t *samples, int n) {
  if (n < 2 * KNOB_TABLE_N) return -1;
  int run_max = 0, next = 0;
  for (int i = 0; i < n; i++) {
    if (samples[i] > run_max) run_max = samples[i];  // the sweep only goes one way: drop noise dips
    while (next < KNOB_TABLE_N && i == (int)((long)next * (n - 1) / (KNOB_TABLE_N - 1))) t->adc[next++] = (uint16_t)run_max;
  }
  return t->adc[KNOB_TABLE_N - 1] - t->adc[0] >= KNOB_MIN_RANGE ? 0 : -1;
}

void knob_table_default(knob_table_t *t) {
  for (int i = 0; i < KNOB_TABLE_N; i++) {
    float x = (float)i / (KNOB_TABLE_N - 1);
    float r = 0.85f * (powf(10.0f, 2.0f * x) - 1.0f) / 99.0f + 0.15f * x;  // A taper: ~15 % at x = 0.5
    t->adc[i] = (uint16_t)lroundf(r * 4095.0f);
  }
}

int knob_pos_from_adc(const knob_table_t *t, int adc) {
  if (adc <= t->adc[0]) return 0;
  if (adc >= t->adc[KNOB_TABLE_N - 1]) return 1000;
  for (int i = 0; i < KNOB_TABLE_N - 1; i++) {
    int lo = t->adc[i], hi = t->adc[i + 1];
    if (adc < hi) {
      int frac = hi > lo ? (adc - lo) * 1000 / (hi - lo) : 0;
      return (i * 1000 + frac) / (KNOB_TABLE_N - 1);
    }
  }
  return 1000;
}

int knob_drive_duty(int pos, int target) {
  int err = target - pos, mag = abs(err);
  int duty = mag <= KNOB_DEADBAND ? 0 : mag <= KNOB_CRAWL_ZONE ? KNOB_DUTY_CRAWL : mag <= KNOB_SLOW_ZONE ? KNOB_DUTY_SLOW : KNOB_DUTY_FAST;
  return err < 0 ? -duty : duty;
}

void knob_reporter_init(knob_reporter_t *r, int pos) {
  r->sent = (pos + 5) / 10;
  r->last_pos = pos;
  r->moved_ms = r->sent_ms = 0;
  r->pending = false;
}

void knob_reporter_sync(knob_reporter_t *r, int pos) {
  r->sent = (pos + 5) / 10;
  r->last_pos = pos;
  r->pending = false;
}

int knob_reporter_update(knob_reporter_t *r, int pos, uint32_t now_ms) {
  if (abs(pos - r->last_pos) >= MOVE_MIN) {
    r->last_pos = pos;
    r->moved_ms = now_ms;
    if (!r->pending) r->sent_ms = now_ms;  // rate limit counts from the start of a turn
    r->pending = true;
  }
  if (!r->pending) return -1;
  bool idle = now_ms - r->moved_ms >= KNOB_REPORT_IDLE_MS;
  if (abs(pos - r->sent * 10) < 10) {  // within 1 % of what the server already has
    if (idle) r->pending = false;
    return -1;
  }
  if (!idle && now_ms - r->sent_ms < KNOB_REPORT_MAX_MS) return -1;
  r->sent = (pos + 5) / 10;
  r->sent_ms = now_ms;
  if (idle) r->pending = false;
  return r->sent;
}
