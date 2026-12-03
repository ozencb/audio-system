// Motorized volume pot: log-taper linearization, motor drive and local-turn reporting. Pure C, host-tested.
// Positions are in permille of the pot's travel (0 = CCW stop, 1000 = CW stop); volume % = pos / 10.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define KNOB_TABLE_N 21          // table points, evenly spaced in travel
#define KNOB_MIN_RANGE 1500      // calibration must span at least this many ADC counts (of 4095)
#define KNOB_DEADBAND 10         // motor stops within ±1 % of the target
#define KNOB_SLOW_ZONE 80        // slow down inside ±8 %
#define KNOB_CRAWL_ZONE 30       // crawl inside ±3 %
#define KNOB_DUTY_FAST 1000      // permille PWM
#define KNOB_DUTY_SLOW 650
#define KNOB_DUTY_CRAWL 450
#define KNOB_REPORT_IDLE_MS 150  // send a local turn once the knob has rested this long
#define KNOB_REPORT_MAX_MS 400   // ...or at least this often while it keeps turning

typedef struct {
  uint16_t adc[KNOB_TABLE_N];  // ADC reading at pos = i * 1000 / (KNOB_TABLE_N - 1), non-decreasing
} knob_table_t;

// samples: ADC readings taken at a constant interval while the motor swept CCW stop -> CW stop at
// constant speed (stall tail already dropped). Equal time = equal angle, which undoes the log taper.
// Returns 0, or -1 if there are too few samples or the range is too small (pot not wired / not moving).
int knob_table_build(knob_table_t *t, const uint16_t *samples, int n);
// Fallback without a motor to calibrate with: a standard A (log) taper, ~15 % of full scale at mid travel.
void knob_table_default(knob_table_t *t);
int knob_pos_from_adc(const knob_table_t *t, int adc);  // 0..1000

// Signed motor duty in permille, > 0 = toward CW. 0 = arrived (inside the deadband).
int knob_drive_duty(int pos, int target);

typedef struct {
  int sent;        // last volume % sent (or set by a remote move), -1 = none yet
  int last_pos;    // position at the last movement
  uint32_t moved_ms, sent_ms;
  bool pending;
} knob_reporter_t;

void knob_reporter_init(knob_reporter_t *r, int pos);
void knob_reporter_sync(knob_reporter_t *r, int pos);  // after a motor move: current spot is not a local turn
// Feed the filtered position; returns a volume % to send, or -1.
int knob_reporter_update(knob_reporter_t *r, int pos, uint32_t now_ms);
