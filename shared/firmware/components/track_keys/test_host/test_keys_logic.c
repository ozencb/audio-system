#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "keys_logic.h"

static keys_state_t s;
static bool p[KEY_COUNT];

// feed the same raw state every 10 ms for `ms`, return the first action seen
static key_action_t run(uint32_t *t, uint32_t ms) {
  key_action_t first = ACT_NONE;
  for (uint32_t i = 0; i < ms; i += 10, *t += 10) {
    key_action_t a = keys_update(&s, p, *t);
    if (a != ACT_NONE && first == ACT_NONE) first = a;
  }
  return first;
}

static void test_prev_next_on_press(void) {
  uint32_t t = 0;
  keys_init(&s, 3000);
  memset(p, 0, sizeof p);
  assert(run(&t, 100) == ACT_NONE);
  p[KEY_NEXT] = true;
  assert(run(&t, 100) == ACT_NEXT);
  assert(run(&t, 1000) == ACT_NONE);  // holding does not repeat
  p[KEY_NEXT] = false;
  assert(run(&t, 100) == ACT_NONE);   // release does nothing
  p[KEY_PREV] = true;
  assert(run(&t, 100) == ACT_PREV);
  p[KEY_PREV] = false;
  run(&t, 100);
}

static void test_bounce_ignored(void) {
  uint32_t t = 0;
  keys_init(&s, 3000);
  memset(p, 0, sizeof p);
  run(&t, 100);
  p[KEY_NEXT] = true;
  assert(run(&t, 10) == ACT_NONE);  // 10 ms blip < debounce
  p[KEY_NEXT] = false;
  assert(run(&t, 100) == ACT_NONE);
}

static void test_play_tap_on_release(void) {
  uint32_t t = 0;
  keys_init(&s, 3000);
  memset(p, 0, sizeof p);
  run(&t, 100);
  p[KEY_PLAY] = true;
  assert(run(&t, 500) == ACT_NONE);  // nothing while held
  p[KEY_PLAY] = false;
  assert(run(&t, 100) == ACT_PLAYPAUSE);
}

static void test_play_hold_mutes_once(void) {
  uint32_t t = 0;
  keys_init(&s, 3000);
  memset(p, 0, sizeof p);
  run(&t, 100);
  p[KEY_PLAY] = true;
  assert(run(&t, 2900) == ACT_NONE);
  assert(run(&t, 200) == ACT_MUTE);
  assert(run(&t, 2000) == ACT_NONE);  // keeps holding: no second mute
  p[KEY_PLAY] = false;
  assert(run(&t, 100) == ACT_NONE);   // release after a hold: no play/pause
  p[KEY_PLAY] = true;                 // next tap works normally again
  run(&t, 100);
  p[KEY_PLAY] = false;
  assert(run(&t, 100) == ACT_PLAYPAUSE);
}

static void test_wraparound(void) {
  uint32_t t = 0xFFFFFF00u;  // millis counter wraps during the hold
  keys_init(&s, 3000);
  memset(p, 0, sizeof p);
  keys_update(&s, p, t - 100);
  p[KEY_PLAY] = true;
  assert(run(&t, 3100) == ACT_MUTE);
}

static void test_builders(void) {
  char b[256];
  int n = keys_build_stream_control(b, sizeof b, 3, "Multiroom", "next");
  assert(n > 0 && strcmp(b, "{\"id\":3,\"jsonrpc\":\"2.0\",\"method\":\"Stream.Control\",\"params\":{\"id\":\"Multiroom\",\"command\":\"next\"}}\r\n") == 0);
  n = keys_build_set_volume(b, sizeof b, 4, "7C:E8:B1:B0:B4:5C", 63, true);
  assert(n > 0 && strcmp(b, "{\"id\":4,\"jsonrpc\":\"2.0\",\"method\":\"Client.SetVolume\",\"params\":{\"id\":\"7C:E8:B1:B0:B4:5C\",\"volume\":{\"muted\":true,\"percent\":63}}}\r\n") == 0);
  assert(keys_build_stream_control(b, 20, 3, "Multiroom", "next") == -1);
  assert(keys_build_set_volume(b, 20, 4, "x", 1, false) == -1);
}

static void test_prev_next_hold_recalibrates(void) {
  uint32_t t = 0;
  keys_init(&s, 3000);
  memset(p, 0, sizeof p);
  run(&t, 100);
  p[KEY_PREV] = true;
  assert(run(&t, 50) == ACT_PREV);
  p[KEY_NEXT] = true;
  assert(run(&t, 50) == ACT_NEXT);
  assert(run(&t, 4800) == ACT_NONE);
  assert(run(&t, 300) == ACT_RECAL);
  assert(run(&t, 3000) == ACT_NONE);  // once per hold
  p[KEY_PREV] = p[KEY_NEXT] = false;
  assert(run(&t, 100) == ACT_NONE);
}

static keys_single_t ss;
static bool sp;

// feed `sp` every 10 ms for `ms`; count actions into acts[], return the first one
static int acts[ACT_VOLUME + 1];
static key_action_t srun(uint32_t *t, uint32_t ms) {
  key_action_t first = ACT_NONE;
  for (uint32_t i = 0; i < ms; i += 10, *t += 10) {
    key_action_t a = keys_single_update(&ss, sp, *t);
    if (a != ACT_NONE) {
      acts[a]++;
      if (first == ACT_NONE) first = a;
    }
  }
  return first;
}

static void taps(uint32_t *t, int n) {
  for (int i = 0; i < n; i++) {
    sp = true;
    srun(t, 80);
    sp = false;
    if (i < n - 1) srun(t, 150);
  }
}

static void sreset(uint32_t *t) {
  *t = 1000;
  keys_single_init(&ss, 3000);
  sp = false;
  memset(acts, 0, sizeof acts);
  srun(t, 100);
}

static void test_single_one_tap(void) {
  uint32_t t;
  sreset(&t);
  taps(&t, 1);
  assert(srun(&t, 300) == ACT_NONE);
  assert(srun(&t, 100) == ACT_PLAYPAUSE);
  srun(&t, 500);
  assert(acts[ACT_PLAYPAUSE] == 1);
}

static void test_single_two_taps(void) {
  uint32_t t;
  sreset(&t);
  taps(&t, 2);
  srun(&t, 1000);
  assert(acts[ACT_NEXT] == 1 && acts[ACT_PLAYPAUSE] == 0 && acts[ACT_PREV] == 0);
}

static void test_single_three_taps(void) {
  uint32_t t;
  sreset(&t);
  taps(&t, 3);
  srun(&t, 1000);
  assert(acts[ACT_PREV] == 1 && acts[ACT_NEXT] == 0 && acts[ACT_PLAYPAUSE] == 0);
}

static void test_single_four_taps(void) {
  uint32_t t;
  sreset(&t);
  taps(&t, 4);
  srun(&t, 1000);
  for (int a = 0; a <= ACT_VOLUME; a++) assert(acts[a] == 0);
}

static void test_single_hold_mute(void) {
  uint32_t t;
  sreset(&t);
  sp = true;
  srun(&t, 3100);
  assert(acts[ACT_MUTE] == 1);
  sp = false;
  srun(&t, 500);
  assert(acts[ACT_MUTE] == 1 && acts[ACT_PLAYPAUSE] == 0);
}

static void test_single_bounce(void) {
  uint32_t t;
  sreset(&t);
  for (int i = 0; i < 5; i++) {
    sp = true;
    srun(&t, 10);
    sp = false;
    srun(&t, 40);
  }
  srun(&t, 1000);
  for (int a = 0; a <= ACT_VOLUME; a++) assert(acts[a] == 0);
}

int main(void) {
  test_prev_next_on_press();
  test_bounce_ignored();
  test_play_tap_on_release();
  test_play_hold_mutes_once();
  test_wraparound();
  test_builders();
  test_prev_next_hold_recalibrates();
  test_single_one_tap();
  test_single_two_taps();
  test_single_three_taps();
  test_single_four_taps();
  test_single_hold_mute();
  test_single_bounce();
  puts("keys_logic: all tests passed");
  return 0;
}
