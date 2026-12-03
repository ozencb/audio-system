#!/usr/bin/env python3
# Collects the snapclient nodes' (ESP32) logs into journald: journalctl -u esp-log-collector [-f]
# The firmware's udp_logger broadcasts every log line to UDP 9999 until told "bind <ip> <port>" on UDP 9998.
# Every minute this binds each connected esp32 client (from snapserver) to this host, so logs survive a
# node's power cycle (2026-11-27: snap-hs3 stalled while connected; its log died with the reboot).
import json
import re
import socket
import threading
import time
import urllib.request

LOG_PORT, CMD_PORT = 9999, 9998
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def my_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("10.255.255.255", 9))  # no packet is sent; picks the LAN-facing address
        return s.getsockname()[0]


def esp_clients():
    req = urllib.request.Request("http://127.0.0.1:1780/jsonrpc",
                                 data=b'{"id":1,"jsonrpc":"2.0","method":"Server.GetStatus"}')
    with urllib.request.urlopen(req, timeout=5) as r:
        status = json.load(r)["result"]["server"]
    for g in status["groups"]:
        for c in g["clients"]:
            if c["connected"] and c["host"].get("os") == "esp32":
                yield c["host"]["name"], c["host"]["ip"]


def rebind_loop(sock):
    while True:
        try:
            cmd = f"bind {my_ip()} {LOG_PORT}".encode()
            for _name, ip in esp_clients():
                sock.sendto(cmd, (ip, CMD_PORT))
        except Exception as e:  # snapserver restarting etc.: try again next round
            print(f"[collector] rebind failed: {e}", flush=True)
        time.sleep(60)


sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.bind(("", LOG_PORT))
names = {}
threading.Thread(target=rebind_loop, args=(sock,), daemon=True).start()
while True:
    data, (ip, _port) = sock.recvfrom(4096)
    if ip not in names:
        try:
            names.update({i: n for n, i in esp_clients()})
        except Exception:
            pass
    for line in ANSI.sub("", data.decode(errors="replace")).splitlines():
        if line.strip():
            print(f"{names.get(ip, ip)}: {line}", flush=True)
