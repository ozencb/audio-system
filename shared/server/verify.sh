#!/usr/bin/env bash
# Run inside the snapcast LXC. Exit 0 = all PASS.
export PATH=/usr/local/bin:$PATH
fail=0
check() { if eval "$2" >/dev/null 2>&1; then echo "PASS  $1"; else echo "FAIL  $1"; fail=1; fi; }

for s in avahi-daemon nqptp shairport-sync snapserver snapfifo-holder snapfifo-relay airplay-watchdog esp-log-collector; do
  check "service $s active" "systemctl is-active --quiet $s"
done
for s in snapfifo-holder snapfifo-relay airplay-watchdog esp-log-collector; do
  check "service $s enabled at boot" "systemctl is-enabled --quiet $s"
done
check "shairport-sync has AirPlay2" "shairport-sync -V | grep -q AirPlay2"
browse=$(timeout 5 avahi-browse -atrpk 2>/dev/null)
for t in _snapcast._tcp _raop._tcp _airplay._tcp; do
  check "mDNS $t" "grep -q '$t' <<<\"\$browse\""
done
for p in 1704 1705 1780; do
  check "tcp $p listening" "ss -Hltn 'sport = :$p' | grep -q ."
done
for p in 319 320; do
  check "udp $p (nqptp)" "ss -Hlun 'sport = :$p' | grep -q ."
done
check "FIFO /tmp/snapfifo" "test -p /tmp/snapfifo"
check "FIFO /tmp/shairport-out" "test -p /tmp/shairport-out"
check "shairport-sync writes to the relay (/tmp/shairport-out)" \
  "grep -Eq '^[[:space:]]*name = \"/tmp/shairport-out\"' /etc/shairport-sync.conf"
# snapserver stops reading the pipe for good after one EOF (see shared/server/README.md, "Pipe EOF trap")
check "snapserver has /tmp/snapfifo open" "ls -l /proc/\$(pgrep -x snapserver)/fd | grep -q snapfifo"
check "no pipe EOF since snapserver started" \
  "! journalctl -u snapserver --since \"\$(systemctl show -p ActiveEnterTimestamp --value snapserver)\" -o cat | grep -q 'AsioStream.*End of file'"
# the shairport offset must cancel the snapserver buffer plus the relay's fixed pipe cushion (measured trim,
# shared/server/README.md), or Multiroom plays late against the AirPlay timeline (lip-sync)
buf=$(sed -nE 's/^buffer *= *([0-9]+).*/\1/p' /etc/snapserver.conf)
off=$(sed -nE 's/^[[:space:]]*audio_backend_latency_offset_in_seconds *= *(-?[0-9.]+);.*/\1/p' /etc/shairport-sync.conf)
check "shairport offset ($off s) = -(snapserver buffer $buf ms + 0..150 ms pipe trim)" \
  "awk -v b='$buf' -v o='$off' 'BEGIN { t = -o * 1000 - b; exit !(b != \"\" && o != \"\" && t >= 0 && t <= 150) }'"
check "JSON-RPC Server.GetRPCVersion" \
  "curl -sf -d '{\"id\":1,\"jsonrpc\":\"2.0\",\"method\":\"Server.GetRPCVersion\"}' http://127.0.0.1:1780/jsonrpc | grep -q major"
exit $fail
