# AegisVPN

Free, open-source, multi-country VPN toolkit with a ProtonVPN-inspired UI. No WireGuard — built around Xray (VLESS over TLS + REALITY on port 443) for networks that block WG/OpenVPN fingerprints.

## Status

| Step | State |
|---|---|
| 0. Repo scaffold | done |
| 1. Server toolkit (Xray installer + 10-node generator, USA included) | done |
| 2. Client backend (local proxy, node switch, REST API) | done |
| 3. ProtonVPN-style dashboard | done |
| 4. Smoke tests + docs | done |
| 5. One-click launcher | done |

See [PROGRESS.md](PROGRESS.md) for the exact current step and next action.

## Design

- **Protocol:** VLESS + TLS + REALITY on TCP/443. REALITY reuses a real website's TLS handshake, so the connection does not present a VPN signature. Fallbacks: Trojan-over-TLS, Shadowsocks-2022 + obfs.
- **Client:** Xray runs as a local SOCKS5/HTTP proxy (`127.0.0.1`). No TUN device and no root required — works with ordinary hosting configs.
- **Nodes:** 10 countries — US, CA, GB, DE, NL, FR, SE, JP, SG, AU. USA is mandatory in the generated manifest.
- **UI:** local web dashboard served by the Python backend. Dark navy/purple ProtonVPN-like layout with original assets (no Proton trademarks).

## Layout

```
server/   node deploy scripts and config generator
client/   Python backend and REST API
ui/       dashboard (HTML/CSS/JS)
tests/    smoke checks
```

## Server setup

1. On each VPS, run `bash install-xray.sh www.microsoft.com 443` as root. It prints a client JSON blob and saves it to `/root/aegis-client.json`.
2. Copy `server/nodes.example.json` to `server/nodes.json` and paste each server's blob into that node's `client` field.
3. Run `python server/gen_nodes.py` to produce `client/nodes.json` (gitignored). Use `--dry-run` to test without servers.

## Quick start

```bash
# 1. generate a node manifest (offline demo with placeholder keys)
python server/gen_nodes.py --dry-run

# 2. install Xray on the client machine
#    Windows: download xray.exe into client/bin/
#    Linux/macOS: bash -c "$(curl -fsSL https://github.com/XTLS/Xray-core/install.sh)"

# 3. start the backend
python client/aegis.py                 # http://127.0.0.1:8750
# or: python client/aegis.py --no-system-proxy
# or: set XRAY_BIN=C:\path\to\xray.exe

# 4. open http://127.0.0.1:8750, pick a country, press CONNECT
```

Or just run `start.cmd` (Windows) / `bash start.sh` (Linux/macOS) — it does steps 1, 3, and 4 for you.

The backend exposes `/api/status`, `/api/nodes`, `/api/connect`, `/api/disconnect`, and `/api/system-proxy`. Local proxy ports: SOCKS5 `1080`, HTTP `1081`. No TUN device and no admin rights are needed.

## Verification

```bash
python -m unittest discover -s tests -v
```

Five offline checks: 10 nodes with USA mandatory, client config shape, REST API responses, and UI assets. No VPS or Xray binary required.

## Cost note

The software is free. Running nodes requires VPS instances. Low-cost options: Oracle Cloud Always Free, Google Cloud free tier, AWS Lightsail trial, Hetzner, OVH. No servers are bundled with this repo.

## License

MIT — see [LICENSE](LICENSE).
