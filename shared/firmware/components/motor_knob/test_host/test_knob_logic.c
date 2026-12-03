#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "knob_logic.h"

// A-taper-like pot: ADC grows ~exponentially with angle (about 15 % of full scale at mid travel)
static int taper(double x) { return (int)lround(4095.0 * (pow(10.0, 2.0 * x) - 1.0) / 99.0 * 0.85 + 4095.0 * 0.15 * x); }

static void test_table_linearizes_log_taper(void) {
  uint16_t s[300];
  for (int i = 0; i < 300; i++) s[i] = (uint16_t)taper(i / 299.0);
  knob_table_t t;
  assert(knob_table_build(&t, s, 300) == 0);
  for (int p = 0; p <= 1000; p += 50) {
    int got = knob_pos_from_adc(&t, taper(p / 1000.0));
    assert(abs(got - p) <= 12);
  }
  assert(knob_pos_from_adc(&t, 0) == 0);
  assert(knob_pos_from_adc(&t, 4095) == 1000);
}

static void test_table_tolerates_noise(void) {
  uint16_t s[300];
  srand(1);
  for (int i = 0; i < 300; i++) {
    int v = taper(i / 299.0) + (rand() % 13) - 6;
    s[i] = (uint16_t)(v < 0 ? 0 : v > 4095 ? 4095 : v);
  }
  knob_table_t t;
  assert(knob_table_build(&t, s, 300) == 0);
  for (int i = 1; i < KNOB_TABLE_N; i++) assert(t.adc[i] >= t.adc[i - 1]);
  assert(abs(knob_pos_from_adc(&t, taper(0.7)) - 700) <= 20);
}

static void test_table_rejects_bad_sweeps(void) {
  uint16_t s[300];
  knob_table_t t;
  for (int i = 0; i < 300; i++) s[i] = (uint16_t)(2000 + i);  // barely moved
  assert(knob_table_build(&t, s, 300) == -1);
  for (int i = 0; i < 10; i++) s[i] = (uint16_t)(i * 400);  // too few samples
  assert(knob_table_build(&t, s, 10) == -1);
}

static void test_drive_duty(void) {
  assert(knob_drive_duty(200, 800) == KNOB_DUTY_FAST);
  assert(knob_drive_duty(800, 200) == -KNOB_DUTY_FAST);
  assert(knob_drive_duty(750, 800) == KNOB_DUTY_SLOW);
  assert(knob_drive_duty(780, 800) == KNOB_DUTY_CRAWL);
  assert(knob_drive_duty(820, 800) == -KNOB_DUTY_CRAWL);
  assert(knob_drive_duty(795, 800) == 0);
  assert(knob_drive_duty(810, 800) == 0);
}

static void test_reporter_ignores_noise(void) {
  knob_reporter_t r;
  knob_reporter_init(&r, 500);
  for (uint32_t t = 0; t < 2000; t += 10) assert(knob_reporter_update(&r, 500 + (t / 10) % 5, t) == -1);
}

static void test_reporter_sends_after_rest(void) {
  knob_reporter_t r;
  knob_reporter_init(&r, 500);
  uint32_t t = 0;
  int sent = -1;
  for (int p = 500; p <= 600; p += 10, t += 30) assert(knob_reporter_update(&r, p, t) == -1);  // 300 ms turn
  for (; t < 1000; t += 10) {
    int v = knob_reporter_update(&r, 600, t);
    if (v >= 0) {
      assert(sent == -1);
      sent = v;
      assert(t >= 270 + KNOB_REPORT_IDLE_MS);
    }
  }
  assert(sent == 60);
}

static void test_reporter_sends_while_turning(void) {
  knob_reporter_t r;
  knob_reporter_init(&r, 0);
  int sends = 0, last = -1;
  for (uint32_t t = 0; t <= 2000; t += 10) {  // slow continuous turn, 0 -> 400 over 2 s
    int v = knob_reporter_update(&r, (int)(t / 5), t);
    if (v >= 0) {
      sends++;
      assert(v > last);
      last = v;
    }
  }
  assert(sends >= 4 && sends <= 6);
}

static void test_reporter_sync_after_motor_move(void) {
  knob_reporter_t r;
  knob_reporter_init(&r, 200);
  knob_reporter_sync(&r, 700);  // motor moved it
  for (uint32_t t = 0; t < 1000; t += 10) assert(knob_reporter_update(&r, 700, t) == -1);
}

static void test_default_table_is_a_taper(void) {
  knob_table_t t;
  knob_table_default(&t);
  for (int i = 1; i < KNOB_TABLE_N; i++) assert(t.adc[i] >= t.adc[i - 1]);
  assert(t.adc[0] == 0 && t.adc[KNOB_TABLE_N - 1] == 4095);
  int mid = t.adc[KNOB_TABLE_N / 2];
  assert(mid > 4095 * 12 / 100 && mid < 4095 * 18 / 100);  // A taper: ~15 % at half travel
  for (int p = 0; p <= 1000; p += 100) assert(abs(knob_pos_from_adc(&t, taper(p / 1000.0)) - p) <= 15);
}

int main(void) {
  test_default_table_is_a_taper();
  test_table_linearizes_log_taper();
  test_table_tolerates_noise();
  test_table_rejects_bad_sweeps();
  test_drive_duty();
  test_reporter_ignores_noise();
  test_reporter_sends_after_rest();
  test_reporter_sends_while_turning();
  test_reporter_sync_after_motor_move();
  puts("knob_logic: all tests passed");
  return 0;
}
