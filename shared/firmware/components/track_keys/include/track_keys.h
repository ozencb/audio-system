// Prev / Play-Pause / Next keys (MX switches to GND). Sends snapserver JSON-RPC (TCP 1705):
// Stream.Control on the stream this client plays; hold Play/Pause = toggle this client's mute.
// No-ops unless CONFIG_TRACK_KEYS_ENABLE.
#pragma once

void track_keys_init(void);
void track_keys_set_server(const char *ip, const char *client_id);  // after each snapserver connect
void track_keys_send_volume(int percent);    // knob turned by hand: Client.SetVolume for this client
void track_keys_on_recal(void (*cb)(void));  // called when Prev + Next are held for KEYS_RECAL_MS
