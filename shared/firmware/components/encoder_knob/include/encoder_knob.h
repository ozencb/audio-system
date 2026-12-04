// Volume encoder (EC11, A/B to GND with internal pull-ups, counted by PCNT). Turning it sets this
// client's snapserver volume; app changes just become the base for the next turn. No-ops unless
// CONFIG_ENCODER_KNOB_ENABLE.
#pragma once

void encoder_knob_init(void);                 // after track_keys_init()
void encoder_knob_remote_volume(int volume);  // every snapserver settings message (0-100)
