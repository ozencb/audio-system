#!/usr/bin/env bash
# Run inside a fresh Debian 13 LXC as root. Idempotent.
set -euo pipefail
SPS_TAG=5.6.3
NQPTP_TAG=1.2.9
HERE=$(cd "$(dirname "$0")" && pwd)
export DEBIAN_FRONTEND=noninteractive

apt-get update -qq
apt-get install -y -qq --no-install-recommends \
  build-essential git autoconf automake libtool pkg-config systemd-dev xxd \
  libpopt-dev libconfig-dev libasound2-dev avahi-daemon avahi-utils libavahi-client-dev \
  libssl-dev libsoxr-dev libplist-dev libplist-utils libsodium-dev uuid-dev libgcrypt-dev \
  libavutil-dev libavcodec-dev libavformat-dev libswresample-dev libglib2.0-dev \
  snapserver curl ca-certificates locales

sed -i 's/^# *en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen && locale-gen >/dev/null

mkdir -p /usr/local/src && cd /usr/local/src
fetch() { [ -d "$1" ] || git clone -q --depth 1 -b "$2" "https://github.com/mikebrady/$1"; }
fetch nqptp "$NQPTP_TAG"
fetch shairport-sync "$SPS_TAG"

if ! command -v nqptp >/dev/null; then
  (cd nqptp && autoreconf -fi && ./configure --with-systemd-startup && make -j"$(nproc)" && make install)
fi
if ! shairport-sync -V 2>/dev/null | grep -q AirPlay2; then
  (cd shairport-sync && autoreconf -fi && ./configure --sysconfdir=/etc \
    --with-pipe --with-soxr --with-avahi --with-ssl=openssl --with-systemd-startup \
    --with-airplay-2 --with-metadata --with-dbus-interface \
    && make -j"$(nproc)" && make install)
fi

# Snapweb UI (the Debian snapserver package only ships a placeholder page in doc_root)
SNAPWEB_TAG=v0.9.3
if ! grep -q '<title>Snapweb</title>' /usr/share/snapserver/snapweb/index.html 2>/dev/null; then
  tmp=$(mktemp -d)
  curl -sSfL -o "$tmp/snapweb.zip" "https://github.com/badaix/snapweb/releases/download/$SNAPWEB_TAG/snapweb.zip"
  python3 -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$tmp/snapweb.zip" "$tmp/web"
  rm -rf /usr/share/snapserver/snapweb && mv "$tmp/web" /usr/share/snapserver/snapweb
  chmod -R a+rX /usr/share/snapserver/snapweb && rm -rf "$tmp"
fi

install -m 644 "$HERE/shairport-sync.conf" /etc/shairport-sync.conf
install -m 644 "$HERE/snapserver.conf" /etc/snapserver.conf

install -m 644 "$HERE/snapfifo-holder.service" /etc/systemd/system/snapfifo-holder.service
install -m 755 "$HERE/snapfifo-relay.py" /usr/local/bin/snapfifo-relay.py
install -m 644 "$HERE/snapfifo-relay.service" /etc/systemd/system/snapfifo-relay.service
install -m 755 "$HERE/esp-log-collector.py" /usr/local/bin/esp-log-collector.py
install -m 644 "$HERE/esp-log-collector.service" /etc/systemd/system/esp-log-collector.service
install -m 755 "$HERE/airplay-watchdog.sh" /usr/local/bin/airplay-watchdog.sh
install -m 755 "$HERE/airplay-control.py" /usr/local/bin/airplay-control.py   # track keys / Snapweb -> AirPlay remote control
install -m 644 "$HERE/airplay-watchdog.service" /etc/systemd/system/airplay-watchdog.service

systemctl daemon-reload
systemctl enable --now avahi-daemon nqptp
systemctl enable --now snapfifo-holder
systemctl enable --now snapfifo-relay
systemctl enable snapserver shairport-sync
systemctl enable --now airplay-watchdog
systemctl enable --now esp-log-collector
systemctl restart snapserver
sleep 2
systemctl restart shairport-sync
