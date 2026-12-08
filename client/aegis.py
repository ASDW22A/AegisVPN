#!/usr/bin/env python3
"""AegisVPN local backend: node switching, local proxy, and REST API.

Runs Xray as a local SOCKS5/HTTP proxy (no TUN, no root) and exposes a small
HTTP API on 127.0.0.1 for the dashboard. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NODES_FILE = ROOT / "nodes.json"
RUNTIME = ROOT / ".runtime"
CONFIG_FILE = RUNTIME / "xray.json"
UI_DIR = ROOT.parent / "ui"
SOCKS_PORT = 1080
HTTP_PORT = 1081


def find_xray(explicit: str | None = None) -> str | None:
    if explicit:
        return explicit
    if os.environ.get("XRAY_BIN"):
        return os.environ["XRAY_BIN"]
    found = shutil.which("xray")
    if found:
        return found
    for name in ("xray.exe", "xray"):
        candidate = ROOT / "bin" / name
        if candidate.exists():
            return str(candidate)
    return None


def set_system_proxy(enabled: bool, port: int = SOCKS_PORT) -> bool:
    """Best-effort system proxy toggle. Returns True when a method applied."""
    host = "127.0.0.1"
    system = platform.system()
    try:
        if system == "Windows":
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
                0,
                winreg.KEY_WRITE,
            )
            winreg.SetValueEx(
                key, "ProxyEnable", 0, winreg.REG_DWORD, 1 if enabled else 0
            )
            if enabled:
                winreg.SetValueEx(
                    key, "ProxyServer", 0, winreg.REG_SZ, f"{host}:{port}"
                )
            winreg.CloseKey(key)
            try:
                import ctypes

                ctypes.windll.wininet.InternetSetOptionW(0, 39, 0, 0)
            except Exception:
                pass
            return True
        if system == "Darwin":
            service = "Wi-Fi"
            if enabled:
                subprocess.run(
                    [
                        "networksetup",
                        "-setsocksfirewallproxy",
                        service,
                        host,
                        str(port),
                    ],
                    check=False,
                )
                subprocess.run(
                    ["networksetup", "-setwebproxy", service, host, str(port)],
                    check=False,
                )
            subprocess.run(
                ["networksetup", "-setsocksfirewallproxy", service, "off"], check=False
            ) if not enabled else None
            subprocess.run(
                ["networksetup", "-setwebproxy", service, "off"], check=False
            ) if not enabled else None
            return True
        if system == "Linux":
            mode = "manual" if enabled else "none"
            subprocess.run(
                ["gsettings", "set", "org.gnome.system.proxy", "mode", mode],
                check=False,
            )
            if enabled:
                subprocess.run(
                    ["gsettings", "set", "org.gnome.system.proxy.socks", "host", host],
                    check=False,
                )
                subprocess.run(
                    [
                        "gsettings",
                        "set",
                        "org.gnome.system.proxy.socks",
                        "port",
                        str(port),
                    ],
                    check=False,
                )
            return True
    except Exception as exc:  # noqa: BLE001 - best effort by design
        print(f"system proxy toggle failed: {exc}", file=sys.stderr)
    return False


class Aegis:
    def __init__(self, xray: str | None, system_proxy: bool = True):
        self.xray = find_xray(xray)
        self.system_proxy = system_proxy
        self.nodes = self._load_nodes()
        self.proc: subprocess.Popen | None = None
        self.current: dict | None = None
        RUNTIME.mkdir(parents=True, exist_ok=True)

    def _load_nodes(self) -> list[dict]:
        if not NODES_FILE.exists():
            raise SystemExit(
                f"missing {NODES_FILE}. Run: python server/gen_nodes.py --dry-run"
            )
        data = json.loads(NODES_FILE.read_text(encoding="utf-8"))
        return data.get("nodes", [])

    def config_for(self, node: dict) -> dict:
        return {
            "log": {"loglevel": "warning"},
            "inbounds": [
                {
                    "tag": "socks-in",
                    "port": SOCKS_PORT,
                    "listen": "127.0.0.1",
                    "protocol": "socks",
                    "settings": {"auth": "noauth", "udp": True},
                },
                {
                    "tag": "http-in",
                    "port": HTTP_PORT,
                    "listen": "127.0.0.1",
                    "protocol": "http",
                    "settings": {"auth": "noauth"},
                },
            ],
            "outbounds": [
                {
                    "tag": "proxy",
                    "protocol": "vless",
                    "settings": {
                        "vnext": [
                            {
                                "address": node["address"],
                                "port": int(node["port"]),
                                "users": [
                                    {
                                        "id": node["uuid"],
                                        "encryption": "none",
                                        "flow": "xtls-rprx-vision",
                                    }
                                ],
                            }
                        ]
                    },
                    "streamSettings": {
                        "network": node.get("network", "raw"),
                        "security": "reality",
                        "realitySettings": {
                            "serverName": node["serverName"],
                            "publicKey": node["publicKey"],
                            "shortId": node.get("shortId", ""),
                        },
                    },
                },
                {"tag": "direct", "protocol": "freedom"},
                {"tag": "block", "protocol": "blackhole"},
            ],
        }

    def disconnect(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
        self.current = None
        if self.system_proxy:
            set_system_proxy(False)

    def connect(self, node_id: str) -> dict:
        node = next((n for n in self.nodes if n["id"] == node_id), None)
        if node is None:
            raise ValueError(f"unknown node: {node_id}")
        if not self.xray:
            raise RuntimeError(
                "xray binary not found; set XRAY_BIN or place it in client/bin/"
            )
        self.disconnect()
        CONFIG_FILE.write_text(
            json.dumps(self.config_for(node), indent=2) + "\n", encoding="utf-8"
        )
        flags = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            if platform.system() == "Windows"
            else 0
        )
        self.proc = subprocess.Popen(
            [self.xray, "run", "-config", str(CONFIG_FILE)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
        time.sleep(0.6)
        if self.proc.poll() is not None:
            self.proc = None
            raise RuntimeError(
                "xray exited immediately; check config and node credentials"
            )
        self.current = node
        if self.system_proxy:
            set_system_proxy(True, SOCKS_PORT)
        return self.status()

    def status(self) -> dict:
        return {
            "connected": self.proc is not None and self.proc.poll() is None,
            "node": self.current["id"] if self.current else None,
            "country": self.current["country"] if self.current else None,
            "socks": f"127.0.0.1:{SOCKS_PORT}",
            "http": f"127.0.0.1:{HTTP_PORT}",
            "pid": self.proc.pid if self.proc else None,
        }

    def public_nodes(self) -> list[dict]:
        return [
            {k: n.get(k) for k in ("id", "country", "name", "flag")} for n in self.nodes
        ]


def make_handler(app: Aegis) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args: object) -> None:
            pass

        def _json(self, payload: object, code: int = 200) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _file(self, name: str) -> None:
            path = UI_DIR / name
            if not path.is_file():
                self.send_error(404)
                return
            body = path.read_bytes()
            ctype = (
                "text/html"
                if name.endswith(".html")
                else ("text/css" if name.endswith(".css") else "application/javascript")
            )
            self.send_response(200)
            self.send_header("Content-Type", f"{ctype}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path == "/api/status":
                self._json(app.status())
            elif path == "/api/nodes":
                self._json(app.public_nodes())
            elif path in ("/", "/index.html"):
                self._file("index.html")
            elif path in ("/styles.css", "/app.js"):
                self._file(path.lstrip("/"))
            else:
                self.send_error(404)

        def do_POST(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            length = int(self.headers.get("Content-Length", 0))
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                self._json({"error": "invalid json"}, 400)
                return
            try:
                if path == "/api/connect":
                    self._json(app.connect(payload.get("id", "")))
                elif path == "/api/disconnect":
                    app.disconnect()
                    self._json(app.status())
                elif path == "/api/system-proxy":
                    ok = set_system_proxy(bool(payload.get("enabled")), SOCKS_PORT)
                    self._json({"ok": ok})
                else:
                    self.send_error(404)
            except (ValueError, RuntimeError) as exc:
                self._json({"error": str(exc)}, 400)

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8750)
    ap.add_argument("--xray", default=None, help="path to xray binary")
    ap.add_argument("--no-system-proxy", action="store_true")
    args = ap.parse_args()

    app = Aegis(args.xray, system_proxy=not args.no_system_proxy)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(app))
    print(f"AegisVPN backend at http://{args.host}:{args.port}")
    print(f"nodes: {len(app.nodes)} | xray: {app.xray or 'NOT FOUND'}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        app.disconnect()
        server.shutdown()


if __name__ == "__main__":
    main()
