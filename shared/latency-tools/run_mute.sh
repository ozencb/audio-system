#!/bin/bash
# Lip-sync check: Music plays a click track to this Mac's own speakers (Music's AirPlay name for it, MAC=<name>) + the receiver in AirPlay 2 sync, the
# Mac mic records both; the receiver is muted halfway, so the click that disappears is the receiver's.
# Then: python3 sync.py sync_mute.wav -> "gap between the two arrivals" (first = Mac, second = the receiver).
# Needs mic + "control Music" permission. Removes the click track from the Music library afterwards.
cd "$(dirname "$0")"
RX=${RX:-Multiroom}  # AirPlay receiver under test (RX=<name> ./run_mute.sh)
MAC=${MAC:-$(scutil --get ComputerName)}  # this Mac as an AirPlay device in Music
[ -f clicks.wav ] || python3 - <<'PY'
import wave, array, math
sr = 44100; a = array.array('h')
def sil(s): a.extend([0] * (int(sr * s) * 2))
sil(1.0)
for k in range(12):
    n = int(sr * 0.003)
    for i in range(n):
        v = int(0.6 * 32767 * math.sin(math.pi * i / n) * math.sin(2 * math.pi * 3000 * i / sr)); a.extend((v, v))
    sil(1.5 - 0.003)
w = wave.open('clicks.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(a.tobytes()); w.close()
PY
swift setout.swift "MacBook Air Speakers" 2>/dev/null | tail -1
osascript -e 'set volume output volume 50 without output muted'
osascript -e 'tell application "Music"' -e 'set current AirPlay devices to {AirPlay device "'"$MAC"'", AirPlay device "'"$RX"'"}' -e 'set sound volume of AirPlay device "'"$MAC"'" to 60' -e 'set sound volume of AirPlay device "'"$RX"'" to 100' -e 'end tell'
sleep 1
osascript -e 'tell application "Music" to get {name, sound volume, selected} of every AirPlay device'
system_profiler SPAudioDataType 2>/dev/null | grep -B2 "Default Output Device: Yes" | grep -E "^ {8}[A-Za-z]" | sed 's/^ */default output: /'
ffmpeg -hide_banner -loglevel error -f avfoundation -i ":MacBook Air Microphone" -t 26 -ac 1 -ar 48000 -y sync_mute.wav &
sleep 1.5
osascript -e 'tell application "Music"' -e 'set t to add POSIX file "'"$PWD"'/clicks.wav"' -e 'play t' -e 'end tell' >/dev/null
sleep 11
osascript -e 'tell application "Music" to set sound volume of AirPlay device "'"$RX"'" to 0'
echo "$RX muted at ~$(date +%T)"
wait
osascript -e 'tell application "Music" to stop' >/dev/null
osascript -e 'tell application "Music" to set sound volume of AirPlay device "'"$RX"'" to 100'
osascript -e 'tell application "Music" to delete (every track of library playlist 1 whose name is "clicks")' >/dev/null
