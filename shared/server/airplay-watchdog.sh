#!/bin/bash
# Restarts nqptp + shairport-sync when AirPlay says it started playing but no audio reaches snapserver
# (seen 2026-11-26: iPhone sessions logged "NQPTP clock information is not valid", Multiroom stream stayed idle).
# snapfifo-relay touches the stamp file whenever real audio passes (Multiroom itself stays "playing"
# because the relay fills pauses with silence)
stamp=/tmp/snapfifo-relay.last-real
audio_since() { [[ -e $stamp ]] && (( $(stat -c %Y "$stamp") >= $1 )); }
journalctl -u shairport-sync -f -n 0 -o cat | while read -r line; do
  [[ $line == *"Play begin"* ]] || continue
  began=$(( $(date +%s) - 1 ))
  sleep 15; audio_since "$began" && continue
  echo "AirPlay session started but no audio reached snapserver in 15 s, restarting nqptp + shairport-sync"
  systemctl restart nqptp shairport-sync
  sleep 300   # at most one restart per 5 min, so a different fault can't turn into a disconnect loop
done
