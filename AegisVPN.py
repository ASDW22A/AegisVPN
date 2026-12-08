#!/usr/bin/env python3
"""AegisVPN — all-in-one app. One file, one command, no manual setup.

Starts a local dashboard, downloads Xray on first run, deploys VPS nodes over
SSH from inside the UI, and runs the VPN as a local SOCKS5/HTTP proxy.
No WireGuard, no TUN device, no root, no separate scripts.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP = Path(__file__).resolve().parent
DATA = Path.home() / ".aegisvpn"
BIN = DATA / "bin"
RUNTIME = DATA / "runtime"
STATE_FILE = DATA / "state.json"
CONFIG_FILE = RUNTIME / "xray.json"
API_PORT = 8750
SOCKS_PORT = 1080
HTTP_PORT = 1081

COUNTRIES = {
    "US": "United States",
    "CA": "Canada",
    "GB": "United Kingdom",
    "DE": "Germany",
    "NL": "Netherlands",
    "FR": "France",
    "SE": "Sweden",
    "JP": "Japan",
    "SG": "Singapore",
    "AU": "Australia",
    "CH": "Switzerland",
    "FI": "Finland",
    "NO": "Norway",
    "DK": "Denmark",
    "ES": "Spain",
    "IT": "Italy",
    "PL": "Poland",
    "BR": "Brazil",
    "IN": "India",
    "KR": "South Korea",
}
FLAGS = {
    "US": "🇺🇸",
    "CA": "🇨🇦",
    "GB": "🇬🇧",
    "DE": "🇩🇪",
    "NL": "🇳🇱",
    "FR": "🇫🇷",
    "SE": "🇸🇪",
    "JP": "🇯🇵",
    "SG": "🇸🇬",
    "AU": "🇦🇺",
    "CH": "🇨🇭",
    "FI": "🇫🇮",
    "NO": "🇳🇴",
    "DK": "🇩🇰",
    "ES": "🇪🇸",
    "IT": "🇮🇹",
    "PL": "🇵🇱",
    "BR": "🇧🇷",
    "IN": "🇮🇳",
    "KR": "🇰🇷",
}

INSTALLER = r"""#!/usr/bin/env bash
# AegisVPN node installer — VLESS + TLS + REALITY on TCP/443.
set -euo pipefail
DEST_HOST="${1:-www.microsoft.com}"
PORT="${2:-443}"
SNI="$DEST_HOST"
BIN=/usr/local/bin/xray
CONF=/etc/xray/config.json
command -v curl >/dev/null || { echo "curl required" >&2; exit 1; }
if ! command -v xray >/dev/null; then
  bash -c "$(curl -fsSL https://github.com/XTLS/Xray-core/install.sh)"
fi
UUID="$(cat /proc/sys/kernel/random/uuid)"
SHORT_ID="$(openssl rand -hex 8 2>/dev/null || head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')"
KEYPAIR="$($BIN x25519)"
PRIVATE_KEY="$(printf '%s\n' "$KEYPAIR" | awk '/PrivateKey/{print $2}')"
PUBLIC_KEY="$(printf '%s\n' "$KEYPAIR" | awk '/Password/{print $2}')"
mkdir -p "$(dirname "$CONF")"
cat > "$CONF" <<EOF
{
  "log": { "loglevel": "warning" },
  "inbounds": [{
    "port": $PORT,
    "protocol": "vless",
    "settings": {
      "clients": [{ "id": "$UUID", "level": 0, "email": "aegis@local" }],
      "decryption": "none"
    },
    "streamSettings": {
      "network": "raw",
      "security": "reality",
      "realitySettings": {
        "show": false,
        "dest": "$DEST_HOST:443",
        "xver": 0,
        "serverNames": ["$SNI"],
        "privateKey": "$PRIVATE_KEY",
        "shortIds": ["$SHORT_ID"]
      }
    }
  }],
  "outbounds": [{ "protocol": "freedom", "tag": "direct" }]
}
EOF
cat > /etc/systemd/system/xray.service <<EOF
[Unit]
Description=AegisVPN Xray node
After=network.target
[Service]
ExecStart=$BIN run -config $CONF
Restart=on-failure
RestartSec=3
User=root
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now xray
if command -v ufw >/dev/null; then ufw allow "$PORT"/tcp >/dev/null 2>&1 || true; fi
if command -v firewall-cmd >/dev/null; then
  firewall-cmd --permanent --add-port="$PORT"/tcp >/dev/null 2>&1 || true
  firewall-cmd --reload >/dev/null 2>&1 || true
fi
ADDR="$(curl -fsS --max-time 5 https://api.ipify.org 2>/dev/null || hostname -I | awk '{print $1}')"
printf '{"address":"%s","port":%s,"uuid":"%s","shortId":"%s","publicKey":"%s","serverName":"%s","network":"raw","security":"reality"}\n' \
  "$ADDR" "$PORT" "$UUID" "$SHORT_ID" "$PUBLIC_KEY" "$SNI"
"""


def ensure_paramiko():
    """Import paramiko, installing it silently on first run if needed."""
    try:
        import paramiko

        return paramiko
    except ImportError:
        pass
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--quiet", "paramiko"],
            check=True,
            timeout=240,
        )
        import paramiko

        return paramiko
    except Exception as exc:  # noqa: BLE001 - bootstrap is best effort
        print(f"paramiko bootstrap failed: {exc}", file=sys.stderr)
        return None


def xray_asset() -> str:
    system = platform.system()
    machine = platform.machine().lower()
    arm = machine in ("arm64", "aarch64")
    if system == "Windows":
        return "Xray-windows-arm64-v8.zip" if arm else "Xray-windows-64.zip"
    if system == "Darwin":
        return "Xray-macos-arm64-v8.zip" if arm else "Xray-macos-64.zip"
    return "Xray-linux-arm64-v8.zip" if arm else "Xray-linux-64.zip"


def ensure_xray() -> str | None:
    """Download the Xray binary once into ~/.aegisvpn/bin and return its path."""
    found = shutil.which("xray")
    if found:
        return found
    name = "xray.exe" if platform.system() == "Windows" else "xray"
    local = BIN / name
    if local.exists():
        return str(local)
    asset = xray_asset()
    url = f"https://github.com/XTLS/Xray-core/releases/latest/download/{asset}"
    BIN.mkdir(parents=True, exist_ok=True)
    archive = DATA / asset
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "AegisVPN/1.0"})
        with (
            urllib.request.urlopen(req, timeout=180) as response,
            open(archive, "wb") as out,
        ):
            shutil.copyfileobj(response, out)
        if asset.endswith(".zip"):
            with zipfile.ZipFile(archive) as zf:
                member = next((n for n in zf.namelist() if Path(n).name == name), None)
                if member is None:
                    raise RuntimeError("xray binary missing from archive")
                payload = zf.read(member)
        else:
            with tarfile.open(archive) as tf:
                member = next(
                    (m for m in tf.getmembers() if Path(m.name).name == name), None
                )
                if member is None:
                    raise RuntimeError("xray binary missing from archive")
                stream = tf.extractfile(member)
                payload = stream.read() if stream else b""
        local.write_bytes(payload)
        if platform.system() != "Windows":
            local.chmod(0o755)
        archive.unlink(missing_ok=True)
        return str(local)
    except Exception as exc:  # noqa: BLE001 - reported in the UI
        print(f"xray download failed: {exc}", file=sys.stderr)
        return None


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - corrupt state falls back to empty
            pass
    return {"nodes": [], "selected": None, "system_proxy": True}


def save_state(state: dict) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(
        json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def set_system_proxy(enabled: bool, port: int = SOCKS_PORT) -> bool:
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
            for kind in ("setsocksfirewallproxy", "setwebproxy"):
                if enabled:
                    subprocess.run(
                        ["networksetup", "-" + kind, service, host, str(port)],
                        check=False,
                    )
                else:
                    subprocess.run(
                        ["networksetup", "-" + kind, service, "off"], check=False
                    )
            return True
        if system == "Linux":
            subprocess.run(
                [
                    "gsettings",
                    "set",
                    "org.gnome.system.proxy",
                    "mode",
                    "manual" if enabled else "none",
                ],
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


def deploy_node(paramiko, spec: dict) -> dict:
    """SSH into a VPS, install Xray, and return the finished node entry."""
    host = str(spec.get("host", "")).strip()
    if not host:
        raise ValueError("host is required")
    country = str(spec.get("country", "")).strip().upper()
    if country not in COUNTRIES:
        raise ValueError(f"unsupported country: {country}")
    user = str(spec.get("user") or "root").strip()
    ssh_port = int(spec.get("ssh_port") or 22)
    vpn_port = int(spec.get("port") or 443)
    public_address = str(spec.get("public_address") or "").strip()
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    kwargs = {"hostname": host, "port": ssh_port, "username": user, "timeout": 25}
    if spec.get("password"):
        kwargs["password"] = spec["password"]
    if spec.get("key_path"):
        kwargs["key_filename"] = spec["key_path"]
    client.connect(**kwargs)
    try:
        sftp = client.open_sftp()
        with sftp.open("/tmp/aegis-install.sh", "w") as remote:
            remote.write(INSTALLER)
        sftp.close()
        _stdin, stdout, stderr = client.exec_command(
            f"bash /tmp/aegis-install.sh www.microsoft.com {vpn_port}", timeout=240
        )
        out = stdout.read().decode(errors="replace")
        err = stderr.read().decode(errors="replace")
    finally:
        client.close()
    blob = None
    for line in reversed(out.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                blob = json.loads(line)
                break
            except json.JSONDecodeError:
                continue
    if blob is None:
        raise RuntimeError(f"deploy failed: {(err or out)[-600:]}")
    blob["port"] = vpn_port
    if public_address:
        blob["address"] = public_address
    return {
        "id": country.lower(),
        "country": country,
        "name": COUNTRIES[country],
        "flag": FLAGS[country],
        "host": host,
        **blob,
    }


class App:
    def __init__(self, xray: str | None, system_proxy: bool = True):
        self.xray = xray
        self.system_proxy = system_proxy
        self.state = load_state()
        self.proc: subprocess.Popen | None = None
        self.current: dict | None = None
        self.paramiko = ensure_paramiko()
        RUNTIME.mkdir(parents=True, exist_ok=True)

    @property
    def nodes(self) -> list[dict]:
        return self.state.setdefault("nodes", [])

    def save(self) -> None:
        save_state(self.state)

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
                "Xray binary unavailable — check your internet connection"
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
            raise RuntimeError("Xray exited immediately — check the node credentials")
        self.current = node
        self.state["selected"] = node_id
        self.save()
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

    def bootstrap_status(self) -> dict:
        return {
            "xray": bool(self.xray),
            "paramiko": bool(self.paramiko),
            "nodes": len(self.nodes),
            "data_dir": str(DATA),
        }

    def add_node(self, spec: dict) -> dict:
        if not self.paramiko:
            raise RuntimeError(
                "SSH support unavailable — install paramiko or check internet"
            )
        node = deploy_node(self.paramiko, spec)
        self.nodes[:] = [n for n in self.nodes if n["id"] != node["id"]]
        self.nodes.append(node)
        if not self.state.get("selected"):
            self.state["selected"] = node["id"]
        self.save()
        return {k: node.get(k) for k in ("id", "country", "name", "flag", "host")}

    def deploy_bulk(self, lines: list[str]) -> list[dict]:
        results = []
        for line in lines:
            text = str(line).strip()
            if not text or text.startswith("#"):
                continue
            parts = [p.strip() for p in text.replace("|", ",").split(",")]
            if len(parts) < 2:
                results.append(
                    {"line": text, "error": "expected country,host[,user,password]"}
                )
                continue
            spec = {
                "country": parts[0],
                "host": parts[1],
                "user": parts[2] if len(parts) > 2 else "root",
                "password": parts[3] if len(parts) > 3 else "",
                "port": parts[4] if len(parts) > 4 else 443,
                "public_address": parts[5] if len(parts) > 5 else "",
            }
            try:
                results.append({"line": text, "node": self.add_node(spec)})
            except Exception as exc:  # noqa: BLE001 - report per line
                results.append({"line": text, "error": str(exc)})
        return results

    def remove_node(self, node_id: str) -> dict:
        if self.current and self.current["id"] == node_id:
            self.disconnect()
        before = len(self.nodes)
        self.nodes[:] = [n for n in self.nodes if n["id"] != node_id]
        if self.state.get("selected") == node_id:
            self.state["selected"] = self.nodes[0]["id"] if self.nodes else None
        self.save()
        return {"removed": before - len(self.nodes)}


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AegisVPN</title><style>
:root{--bg:#0f1020;--panel:#191a30;--panel2:#20213c;--line:#2c2d4a;--text:#f4f4ff;--muted:#9a9bb8;--accent:#7b5cff;--accent2:#a78bfa;--good:#35d0a5;--bad:#ff6b81}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:"Segoe UI",system-ui,sans-serif;height:100vh;overflow:hidden}
.app{display:grid;grid-template-columns:210px 1fr 300px;height:100vh}
.sidebar{background:#14152a;border-right:1px solid var(--line);padding:22px 16px;display:flex;flex-direction:column}
.brand{display:flex;align-items:center;gap:9px;font-weight:800;letter-spacing:1.5px;font-size:17px;margin-bottom:32px}.brand b{color:var(--accent2)}
.nav-item{display:flex;align-items:center;gap:11px;width:100%;padding:11px 12px;border:0;border-radius:9px;background:transparent;color:var(--muted);font-size:14px;cursor:pointer;text-align:left;margin-bottom:5px}
.nav-item:hover{background:var(--panel2);color:var(--text)}.nav-item.active{background:linear-gradient(90deg,rgba(123,92,255,.25),rgba(123,92,255,.05));color:#fff}
.sidebar-foot{margin-top:auto;display:flex;flex-direction:column;gap:7px}.tag{font-size:10px;letter-spacing:1px;color:var(--muted);border:1px solid var(--line);border-radius:20px;padding:5px 9px;text-align:center}
.main{padding:26px 32px;display:flex;flex-direction:column;min-width:0;overflow:auto}
.topbar{display:flex;justify-content:space-between;align-items:flex-start}h1{margin:0;font-size:24px}.sub{margin:5px 0 0;color:var(--muted);font-size:13px}
.pill{display:flex;align-items:center;gap:8px;background:var(--panel);border:1px solid var(--line);border-radius:30px;padding:8px 14px;font-size:12px}
.dot{width:8px;height:8px;border-radius:50%;background:var(--bad);box-shadow:0 0 10px var(--bad)}.pill.on .dot{background:var(--good);box-shadow:0 0 10px var(--good)}
.stage{position:relative;flex:1;display:grid;place-items:center;min-height:280px}.globe{position:absolute;width:min(48vh,430px);opacity:.55}.globe svg{width:100%}
.g-fill{fill:rgba(123,92,255,.07)}.g-line{fill:none;stroke:#4b4c7a;stroke-width:1}.g-node{fill:var(--accent2)}
.connect-wrap{position:relative;display:flex;flex-direction:column;align-items:center;gap:18px}
.connect-btn{width:168px;height:168px;border-radius:50%;border:2px solid rgba(167,139,250,.5);background:radial-gradient(circle at 35% 30%,#8f74ff,#5b3fd6 70%);color:#fff;font-size:15px;font-weight:800;letter-spacing:2px;cursor:pointer;box-shadow:0 0 45px rgba(123,92,255,.35)}
.connect-btn:hover{transform:scale(1.03)}.connect-btn.on{background:radial-gradient(circle at 35% 30%,#3fe0b4,#1a9c7a 70%);border-color:rgba(53,208,165,.6);box-shadow:0 0 45px rgba(53,208,165,.3)}
.connect-btn:disabled{opacity:.6;cursor:wait}.connect-meta{color:var(--muted);font-size:13px}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:13px 15px}
.card span{display:block;color:var(--muted);font-size:11px}.card strong{font-size:13px}
.servers{background:#14152a;border-left:1px solid var(--line);display:flex;flex-direction:column;min-height:0}
.servers-head{display:flex;justify-content:space-between;align-items:center;padding:24px 18px 12px}.servers-head h2{margin:0;font-size:16px}.servers-head span{color:var(--muted);font-size:11px}
.search{padding:0 18px 12px}.search input{width:100%;background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:9px 11px;color:var(--text);font-size:13px;outline:none}
.server-list{overflow-y:auto;padding:0 10px 10px;flex:1}.server{width:100%;display:flex;align-items:center;gap:11px;background:transparent;border:1px solid transparent;border-radius:10px;padding:10px;color:var(--text);cursor:pointer;text-align:left;margin-bottom:4px}
.server:hover{background:var(--panel2)}.server.selected{background:rgba(123,92,255,.16);border-color:rgba(123,92,255,.5)}
.flag{font-size:22px}.server-name{flex:1;font-size:13px}.server-code{color:var(--muted);font-size:11px}.server.active .server-code{color:var(--good)}
.servers-foot{border-top:1px solid var(--line);padding:14px 18px}.switch-row{display:flex;align-items:center;gap:9px;font-size:12px;color:var(--muted);cursor:pointer}.switch-row input{accent-color:var(--accent)}
.view{display:none}.view.active{display:flex;flex-direction:column;flex:1;min-height:0}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px;margin-bottom:16px}
.panel h3{margin:0 0 14px;font-size:15px}.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
label{display:block;color:var(--muted);font-size:11px;margin-bottom:5px}
input,select,textarea{width:100%;background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:9px 10px;color:var(--text);font-size:13px;outline:none;font-family:inherit}
input:focus,select:focus,textarea:focus{border-color:var(--accent)}textarea{min-height:110px;resize:vertical;font-family:ui-monospace,Consolas,monospace;font-size:12px}
.btn{background:linear-gradient(90deg,#7b5cff,#5b3fd6);color:#fff;border:0;border-radius:9px;padding:10px 16px;font-size:13px;font-weight:600;cursor:pointer}
.btn:hover{filter:brightness(1.12)}.btn:disabled{opacity:.5;cursor:wait}.btn.secondary{background:var(--panel2);border:1px solid var(--line)}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.hint{color:var(--muted);font-size:11px;line-height:1.6}
.node-row{display:flex;align-items:center;gap:10px;padding:9px 0;border-bottom:1px solid var(--line);font-size:13px}.node-row .x{margin-left:auto;background:transparent;border:0;color:var(--bad);cursor:pointer}
.result{font-size:11px;font-family:ui-monospace,Consolas,monospace;white-space:pre-wrap;color:var(--muted);max-height:150px;overflow:auto}
.toast{position:fixed;bottom:22px;left:50%;transform:translateX(-50%) translateY(20px);background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:11px 18px;font-size:13px;opacity:0;pointer-events:none;transition:.25s;z-index:9}
.toast.show{opacity:1;transform:translateX(-50%) translateY(0)}.toast.error{border-color:var(--bad)}
@media(max-width:900px){.app{grid-template-columns:1fr}.sidebar,.servers{display:none}.main{padding:18px}}
</style></head><body><div class="app">
<aside class="sidebar"><div class="brand">🛡 AEGIS<b>VPN</b></div>
<button class="nav-item active" data-view="dashboard">▦ Dashboard</button>
<button class="nav-item" data-view="servers">🖥 Servers</button>
<button class="nav-item" data-view="settings">⚙ Settings</button>
<div class="sidebar-foot"><div class="tag">VLESS · REALITY</div><div class="tag">443 · NO WIREGUARD</div><div class="tag" id="bootTag">checking…</div></div></aside>
<main class="main">
<section class="view active" id="view-dashboard"><div class="topbar"><div><h1>Dashboard</h1><p class="sub">Private, fast, borderless.</p></div><div class="pill" id="statusPill"><span class="dot"></span><span id="statusText">Disconnected</span></div></div>
<div class="stage"><div class="globe"><svg viewBox="0 0 400 400"><circle cx="200" cy="200" r="150" class="g-fill"/><circle cx="200" cy="200" r="150" class="g-line"/><ellipse cx="200" cy="200" rx="150" ry="52" class="g-line"/><ellipse cx="200" cy="200" rx="150" ry="105" class="g-line"/><ellipse cx="200" cy="200" rx="52" ry="150" class="g-line"/><ellipse cx="200" cy="200" rx="105" ry="150" class="g-line"/><path d="M50 200h300" class="g-line"/><circle cx="132" cy="150" r="5" class="g-node"/><circle cx="255" cy="128" r="5" class="g-node"/><circle cx="300" cy="205" r="5" class="g-node"/><circle cx="170" cy="265" r="5" class="g-node"/></svg></div>
<div class="connect-wrap"><button id="connectBtn" class="connect-btn">CONNECT</button><div class="connect-meta" id="connectMeta">Add a server, then connect</div></div></div>
<div class="cards"><div class="card"><span>Protocol</span><strong>VLESS / REALITY</strong></div><div class="card"><span>Local SOCKS5</span><strong id="socksAddr">127.0.0.1:1080</strong></div><div class="card"><span>Local HTTP</span><strong id="httpAddr">127.0.0.1:1081</strong></div></div></section>
<section class="view" id="view-servers"><div class="topbar"><div><h1>Servers</h1><p class="sub">Add VPS nodes — the app installs Xray for you.</p></div></div>
<div class="panel"><h3>Add one server</h3><div class="grid"><div><label>Country</label><select id="fCountry"></select></div><div><label>SSH host / IP</label><input id="fHost" placeholder="1.2.3.4"></div><div><label>SSH user</label><input id="fUser" value="root"></div><div><label>SSH port</label><input id="fPort" value="22"></div><div><label>Password (or blank for key)</label><input id="fPass" type="password"></div><div><label>SSH key path (optional)</label><input id="fKey" placeholder="C:\keys\id_rsa"></div><div><label>VPN port</label><input id="fVpnPort" value="443"></div><div><label>Public address (NAT/IPv6 override)</label><input id="fPublic" placeholder="blank = auto-detect"></div></div><div style="margin-top:14px"><button class="btn" id="addBtn">Deploy this server</button></div></div>
<div class="panel"><h3>Deploy many at once</h3><textarea id="bulk" placeholder="US|1.2.3.4|root|password|443|&#10;DE|5.6.7.8|root|password|443|&#10;JP|9.10.11.12|root|password|8443|shared.example.net"></textarea><div class="row" style="margin-top:12px"><button class="btn" id="bulkBtn">Deploy all</button><span class="hint">country | ssh host | user | password | vpn port | public address (last two optional)</span></div><div class="result" id="bulkResult"></div></div>
<div class="panel"><h3>Your nodes</h3><div id="nodeRows"></div></div></section>
<section class="view" id="view-settings"><div class="topbar"><div><h1>Settings</h1><p class="sub">App components and local proxy.</p></div></div>
<div class="panel"><h3>Bootstrap</h3><div class="result" id="bootInfo"></div></div>
<div class="panel"><h3>Proxy</h3><label class="switch-row"><input type="checkbox" id="sysProxy" checked><span>Set system proxy on connect</span></label><p class="hint">Traffic goes through 127.0.0.1:1080 (SOCKS5) and 127.0.0.1:1081 (HTTP). No TUN device or admin rights needed.</p></div></section>
</main>
<aside class="servers"><div class="servers-head"><h2>Countries</h2><span id="nodeCount">—</span></div><div class="search"><input id="search" placeholder="Search countries"></div><div class="server-list" id="serverList"></div><div class="servers-foot"><label class="switch-row"><input type="checkbox" id="sysProxySide" checked><span>Set system proxy</span></label></div></aside>
</div><div class="toast" id="toast"></div><script>
const state={nodes:[],selected:null,status:null,busy:false};const $=id=>document.getElementById(id);
async function api(path,options={}){const res=await fetch(path,{headers:{"Content-Type":"application/json"},...options});const data=await res.json().catch(()=>({}));if(!res.ok)throw new Error(data.error||`HTTP ${res.status}`);return data}
let tt;function toast(msg,error=false){const el=$("toast");el.textContent=msg;el.className=`toast show${error?" error":""}`;clearTimeout(tt);tt=setTimeout(()=>el.className="toast",3500)}
function renderNodes(){const q=$("search").value.trim().toLowerCase();const list=$("serverList");list.innerHTML="";for(const n of state.nodes.filter(n=>!q||n.name.toLowerCase().includes(q)||n.country.toLowerCase().includes(q))){const b=document.createElement("button");b.className="server";if(n.id===state.selected)b.classList.add("selected");if(state.status?.connected&&state.status.node===n.id)b.classList.add("active");b.innerHTML=`<span class="flag">${n.flag||"🌐"}</span><span class="server-name">${n.name}</span><span class="server-code">${state.status?.connected&&state.status.node===n.id?"● ACTIVE":n.country}</span>`;b.onclick=()=>{state.selected=n.id;renderNodes();updateMeta()};list.appendChild(b)}$("nodeCount").textContent=`${state.nodes.length} locations`}
function renderNodeRows(){const box=$("nodeRows");box.innerHTML="";if(!state.nodes.length){box.innerHTML='<p class="hint">No nodes yet. Add one above.</p>';return}for(const n of state.nodes){const d=document.createElement("div");d.className="node-row";d.innerHTML=`<span class="flag">${n.flag||"🌐"}</span><span>${n.name}</span><span class="hint">${n.host||""}</span><button class="x" title="Remove">✕</button>`;d.querySelector(".x").onclick=async()=>{try{await api("/api/remove-node",{method:"POST",body:JSON.stringify({id:n.id})});toast("Node removed");await loadAll()}catch(e){toast(e.message,true)}};box.appendChild(d)}}
function updateMeta(){const n=state.nodes.find(n=>n.id===state.selected);const b=$("connectBtn");if(state.status?.connected){b.classList.add("on");b.textContent="DISCONNECT";$("connectMeta").textContent=`Connected to ${n?.name||state.status.country}`}else{b.classList.remove("on");b.textContent="CONNECT";$("connectMeta").textContent=n?`${n.name} selected`:"Add a server, then connect"}}
function updateStatus(){const s=state.status||{};$("statusPill").classList.toggle("on",!!s.connected);$("statusText").textContent=s.connected?`Connected · ${s.country}`:"Disconnected";$("socksAddr").textContent=s.socks||"127.0.0.1:1080";$("httpAddr").textContent=s.http||"127.0.0.1:1081";renderNodes();updateMeta()}
async function refresh(){try{state.status=await api("/api/status");updateStatus()}catch(e){toast(e.message,true)}}
$("connectBtn").onclick=async()=>{if(state.busy)return;state.busy=true;$("connectBtn").disabled=true;try{if(state.status?.connected){await api("/api/disconnect",{method:"POST",body:"{}"});toast("Disconnected")}else{if(!state.selected)throw new Error("Add a server first");await api("/api/connect",{method:"POST",body:JSON.stringify({id:state.selected})});toast("Connected")}await refresh()}catch(e){toast(e.message,true)}finally{state.busy=false;$("connectBtn").disabled=false}};
async function setProxy(on){try{const r=await api("/api/system-proxy",{method:"POST",body:JSON.stringify({enabled:on})});toast(r.ok?"System proxy updated":"Not supported on this system",!r.ok)}catch(e){toast(e.message,true)}}
$("sysProxy").onchange=e=>setProxy(e.target.checked);$("sysProxySide").onchange=e=>{$("sysProxy").checked=e.target.checked;setProxy(e.target.checked)};
$("addBtn").onclick=async()=>{const b=$("addBtn");b.disabled=true;try{const spec={country:$("fCountry").value,host:$("fHost").value,user:$("fUser").value,ssh_port:$("fPort").value,password:$("fPass").value,key_path:$("fKey").value,port:$("fVpnPort").value,public_address:$("fPublic").value};const n=await api("/api/add-node",{method:"POST",body:JSON.stringify(spec)});toast(`${n.name} deployed`);$("fHost").value="";$("fPass").value="";await loadAll()}catch(e){toast(e.message,true)}finally{b.disabled=false}};
$("bulkBtn").onclick=async()=>{const b=$("bulkBtn");b.disabled=true;try{const lines=$("bulk").value.split(/\r?\n/);const r=await api("/api/deploy-bulk",{method:"POST",body:JSON.stringify({lines})});$("bulkResult").textContent=r.map(x=>x.error?`✕ ${x.line} → ${x.error}`:`✓ ${x.node.name} (${x.node.host})`).join("\n");toast(`Deployed ${r.filter(x=>x.node).length}/${r.length}`);await loadAll()}catch(e){toast(e.message,true)}finally{b.disabled=false}};
$("search").oninput=renderNodes;
document.querySelectorAll(".nav-item").forEach(item=>item.onclick=()=>{document.querySelectorAll(".nav-item").forEach(n=>n.classList.remove("active"));item.classList.add("active");document.querySelectorAll(".view").forEach(v=>v.classList.remove("active"));$("view-"+item.dataset.view).classList.add("active")});
async function loadAll(){state.nodes=await api("/api/nodes");if(!state.nodes.some(n=>n.id===state.selected))state.selected=state.nodes[0]?.id||null;renderNodes();renderNodeRows();await refresh()}
(async()=>{try{const boot=await api("/api/bootstrap");$("bootTag").textContent=`xray ${boot.xray?"ok":"missing"} · ssh ${boot.paramiko?"ok":"missing"}`;$("bootInfo").textContent=JSON.stringify(boot,null,2);const codes=Object.keys({"US":1,"CA":1,"GB":1,"DE":1,"NL":1,"FR":1,"SE":1,"JP":1,"SG":1,"AU":1,"CH":1,"FI":1,"NO":1,"DK":1,"ES":1,"IT":1,"PL":1,"BR":1,"IN":1,"KR":1});$("fCountry").innerHTML=codes.map(c=>`<option value="${c}">${c}</option>`).join("");await loadAll()}catch(e){toast(e.message,true)}setInterval(refresh,3000)})();
</script></body></html>"""


def make_handler(app: App) -> type[BaseHTTPRequestHandler]:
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

        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path in ("/", "/index.html"):
                body = HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif path == "/api/status":
                self._json(app.status())
            elif path == "/api/nodes":
                self._json(app.public_nodes())
            elif path == "/api/bootstrap":
                self._json(app.bootstrap_status())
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
                    self._json(
                        {
                            "ok": set_system_proxy(
                                bool(payload.get("enabled")), SOCKS_PORT
                            )
                        }
                    )
                elif path == "/api/add-node":
                    self._json(app.add_node(payload))
                elif path == "/api/deploy-bulk":
                    self._json(app.deploy_bulk(payload.get("lines", [])))
                elif path == "/api/remove-node":
                    self._json(app.remove_node(payload.get("id", "")))
                else:
                    self.send_error(404)
            except (ValueError, RuntimeError, KeyError) as exc:
                self._json({"error": str(exc)}, 400)
            except Exception as exc:  # noqa: BLE001 - surface SSH errors in the UI
                self._json({"error": str(exc)}, 400)

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser(description="AegisVPN — all-in-one app")
    ap.add_argument("--port", type=int, default=API_PORT)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--no-system-proxy", action="store_true")
    args = ap.parse_args()

    xray = ensure_xray()
    app = App(xray, system_proxy=not args.no_system_proxy)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(app))
    url = f"http://127.0.0.1:{args.port}"
    print(f"AegisVPN running at {url}")
    print(
        f"xray: {xray or 'unavailable'} | ssh: {'ready' if app.paramiko else 'unavailable'}"
    )
    print(f"data: {DATA}")
    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        app.disconnect()
        server.shutdown()


if __name__ == "__main__":
    main()
