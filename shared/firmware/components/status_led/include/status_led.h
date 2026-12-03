// Status RGB LED (5 mm, common anode -> 3V3; cathodes on GPIO via resistors). Colours: see table in shared/firmware/README.md.
#pragma once
#include <stdbool.h>
#include <stdint.h>

void status_led_init(void);              // after network_if_init(): needs the default event loop
void status_led_server(bool connected);  // snapserver TCP connection up/down
void status_led_audio(void);             // call for every wire chunk received
void status_led_settings(bool muted, int volume);  // server settings; flashes white on a volume change
void status_led_ota(bool active);
void status_led_fault(bool on);
void status_led_flash(void);             // short white flash (key press etc.)
void status_led_audio_peak(uint16_t peak); // decoded sample peak (0-32768); logged every 10 s as dBFS
void status_led_out_peak(uint16_t peak);   // peak of samples written to I2S (what the DAC gets)
void status_led_resync(void);              // player hard resync; a sustained storm reconnects WiFi, then reboots
