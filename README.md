# AegisVPN

Free, open-source, multi-country VPN toolkit with a ProtonVPN-inspired UI. No WireGuard — built around Xray (VLESS over TLS + REALITY on port 443) for networks that block WG/OpenVPN fingerprints.

## Status

| Step | State |
|---|---|
| 0. Repo scaffold | done |
| 1. Server toolkit (Xray installer + 10-node generator, USA included) | done |
| 2. Client backend (local proxy, node switch, REST API) | done |
| 3. ProtonVPN-style dashboard | pending |
| 4. Smoke tests + docs | pending |
| 5. Optional launcher/packaging | pending |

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
3. Run `python server/gen-nodes.py` to produce `client/nodes.json` (gitignored). Use `--dry-run` to test without servers.

## Client usage

```bash
python client/aegis.py                 # backend at http://127.0.0.1:8750
python client/aegis.py --no-system-proxy
set XRAY_BIN=C:\path\to\xray.exe       # or place xray in client/bin/
```

The backend exposes `/api/status`, `/api/nodes`, `/api/connect`, `/api/disconnect`, and `/api/system-proxy`. Local proxy ports: SOCKS5 `1080`, HTTP `1081`.

## Cost note

The software is free. Running nodes requires VPS instances; free/low-cost provider options are documented in the server step. No servers are bundled with this repo.

## License

MIT — see [LICENSE](LICENSE).
