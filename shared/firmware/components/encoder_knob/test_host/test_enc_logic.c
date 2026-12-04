#include <assert.h>
#include <stdio.h>
#include "enc_logic.h"

static enc_state_t s;
static uint32_t t;
static int sends, max_gap;
static uint32_t last_send;

// feed `per_tick` counts every 10 ms for `ms`; return the last value sent (or -1)
static int turn(int per_tick, uint32_t ms) {
  int last = -1;
  for (uint32_t i = 0; i < ms; i += 10, t += 10) {
    int v = enc_update(&s, per_tick, t);
    if (v >= 0) {
      if (sends && (int)(t - last_send) > max_gap) max_gap = (int)(t - last_send);
      sends++;
      last_send = t;
      last = v;
    }
  }
  return last;
}

static void reset(int volume) {
  t = 1000;
  sends = max_gap = 0;
  enc_init(&s, 10);
  if (volume >= 0) enc_remote(&s, volume, t);
}

static void test_unknown_volume_ignored(void) {
  reset(-1);
  assert(turn(5, 1000) == -1);
  assert(sends == 0);
}

static void test_turn_up_sends_after_idle(void) {
  reset(40);
  assert(turn(50, 10) == -1);
  assert(turn(0, 140) == -1);  // not idle long enough yet
  assert(turn(0, 60) == 45);
  assert(sends == 1);
}

static void test_turn_sends_while_moving(void) {
  reset(40);
  turn(10, 1000);
  assert(sends >= 2);
  assert(max_gap <= ENC_REPORT_MAX_MS);
  turn(0, 200);
  assert(s.sent == 100);  // 40 + 100 clamps
}

static void test_clamp_no_overshoot(void) {
  reset(98);
  turn(100, 10);
  assert(turn(0, 200) == 100);
  turn(-10, 10);
  assert(turn(0, 200) == 99);
}

static void test_partial_counts_accumulate(void) {
  reset(50);
  turn(5, 10);
  turn(5, 10);
  assert(turn(0, 200) == 51);
  sends = 0;
  turn(3, 10);
  turn(-3, 10);
  assert(turn(0, 200) == -1);
  assert(sends == 0);
}

static void test_remote_ignored_while_pending(void) {
  reset(50);
  turn(30, 10);
  enc_remote(&s, 10, t);
  assert(turn(0, 200) == 53);
}

static void test_remote_after_send_is_base(void) {
  reset(50);
  turn(10, 10);
  assert(turn(0, 200) == 51);
  turn(0, ENC_REMOTE_HOLDOFF_MS);
  enc_remote(&s, 20, t);
  turn(10, 10);
  assert(turn(0, 200) == 21);
}

static void test_late_echo_ignored(void) {
  reset(40);
  turn(5, 1000);               // 40 -> 90, with mid-turn sends
  turn(0, 200);
  assert(s.sent == 90);
  enc_remote(&s, 50, t);       // late echo of a mid-turn send
  turn(10, 10);
  assert(turn(0, 200) == 91);  // continues from 90, no jump down to 51
  turn(0, ENC_REMOTE_HOLDOFF_MS);
  enc_remote(&s, 30, t);       // a real app change after the holdoff is the new base
  turn(10, 10);
  assert(turn(0, 200) == 31);
}

int main(void) {
  test_unknown_volume_ignored();
  test_turn_up_sends_after_idle();
  test_turn_sends_while_moving();
  test_clamp_no_overshoot();
  test_partial_counts_accumulate();
  test_remote_ignored_while_pending();
  test_remote_after_send_is_base();
  test_late_echo_ignored();
  printf("enc_logic: all tests passed\n");
  return 0;
}
