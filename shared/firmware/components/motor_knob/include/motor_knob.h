// Motorized volume pot (Alps RK16812MG-style, DRV8833). Turning it by hand sets this client's snapserver
// volume; a volume change from the app drives the motor to match. No-ops unless CONFIG_MOTOR_KNOB_ENABLE.
#pragma once

void motor_knob_init(void);               // after track_keys_init()
void motor_knob_remote_volume(int volume);  // every snapserver settings message (0-100)
