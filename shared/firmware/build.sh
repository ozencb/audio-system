#!/usr/bin/env bash
# Usage: ./build.sh speaker|speaker-drum|hs3 [flash [PORT] | ota [HOST]]
#   flash: over USB (+ serial monitor); ota: over WiFi to the node's update server (port 8032),
#   HOST defaults to the IP snapserver (snapcast.local) reports for client snap-<variant>
set -euo pipefail
cd "$(dirname "$0")"
variant=${1:?usage: build.sh speaker|speaker-drum|hs3 [flash [PORT] | ota [HOST]]}
[[ -f config/sdkconfig.$variant ]] || { echo "unknown variant: $variant" >&2; exit 1; }

ref=$(cat SNAPCLIENT_REF)
if [[ ! -d snapclient/.git ]]; then
  git clone https://github.com/CarlosDerSeher/snapclient.git snapclient
fi
if [[ $(git -C snapclient rev-parse HEAD) != "$ref" ]]; then
  git -C snapclient checkout -- .   # drop our patches before moving to another ref
  git -C snapclient fetch origin && git -C snapclient checkout "$ref"
fi
git -C snapclient submodule update --init --recursive
# our hooks into snapclient (status LED, ...); skip ones already applied
for p in patches/*.patch; do
  git -C snapclient apply --reverse --check "../$p" 2>/dev/null || git -C snapclient apply "../$p"
done

if ! command -v idf.py >/dev/null; then
  # IDF venv was built with Python 3.12 (3.15 unsupported by IDF 5.5)
  export PATH="/opt/homebrew/opt/python@3.12/libexec/bin:$PATH"
  # shellcheck disable=SC1091
  . "${IDF_PATH:-$HOME/esp/esp-idf}/export.sh" >/dev/null
fi

cfg=$PWD/config
build=$PWD/build/$variant
wifi=""
[[ -f $cfg/sdkconfig.wifi ]] && wifi=$cfg/sdkconfig.wifi
defaults="sdkconfig.defaults;$cfg/sdkconfig.common;$cfg/sdkconfig.$variant${wifi:+;$wifi}"
idf=(idf.py -C snapclient -B "$build"
     -D IDF_TARGET=esp32s3
     -D "EXTRA_COMPONENT_DIRS=$PWD/components"
     -D SDKCONFIG="$build/sdkconfig"
     -D "SDKCONFIG_DEFAULTS=$defaults")
mkdir -p "$build"
[[ $(cat "$build/.defaults" 2>/dev/null) == "$defaults" ]] || rm -f "$build/sdkconfig"
echo "$defaults" > "$build/.defaults"
# fragments are the source of truth: regenerate sdkconfig when any changed
for f in snapclient/sdkconfig.defaults snapclient/sdkconfig.defaults.esp32s3 "$cfg/sdkconfig.common" "$cfg/sdkconfig.$variant" $wifi; do
  [[ $f -nt $build/sdkconfig ]] && rm -f "$build/sdkconfig"
done

"${idf[@]}" build
if [[ ${2:-} == flash ]]; then
  "${idf[@]}" ${3:+-p "$3"} flash monitor
elif [[ ${2:-} == ota ]]; then
  host=${3:-$(curl -s -m 5 -d '{"id":1,"jsonrpc":"2.0","method":"Server.GetStatus"}' http://snapcast.local:1780/jsonrpc |
    python3 -c 'import json,sys; n=sys.argv[1]; print(next((c["host"]["ip"] for g in json.load(sys.stdin)["result"]["server"]["groups"] for c in g["clients"] if c["host"]["name"]==n and c["connected"]), ""))' "snap-$variant")}
  [[ -n $host ]] || { echo "snap-$variant not connected to snapserver; pass its IP: ./build.sh $variant ota <ip>" >&2; exit 1; }
  echo "OTA -> $host:8032 (node reboots into the new firmware when done)"
  curl -sS --fail -m 120 --data-binary @"$build/snapclient.bin" -H "Expect:" "http://$host:8032" -o /dev/null
  echo "OTA upload complete"
fi
