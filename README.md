# AegisVPN — all-in-one app

One file, one command. `AegisVPN.py` contains the dashboard, the VPN backend, the Xray bootstrap, and the SSH server deployer. No WireGuard, no TUN device, no root, no separate scripts.

## Run it

- **Windows:** double-click `AegisVPN.exe` (included in the repo) or `start.cmd`
- **Any OS:** `python AegisVPN.py` or `bash start.sh`

The dashboard opens at `http://127.0.0.1:8750` automatically.

## What happens automatically

1. **Xray** is downloaded once into `~/.aegisvpn/bin/` on first launch.
2. **SSH support** (paramiko) is installed silently if missing.
3. **Servers tab** → enter a VPS host, user, and password → the app installs Xray on the VPS, generates the VLESS+REALITY credentials, and saves the node. No manual script running, no copying JSON blobs.
4. **Deploy many at once** → one line per VPS: `US|1.2.3.4|root|password`. USA is included by default in the country list.
5. **Dashboard** → pick a country, press CONNECT. Traffic goes through local SOCKS5 `127.0.0.1:1080` / HTTP `1081`; the system proxy is set automatically (toggleable in Settings).

State lives in `~/.aegisvpn/state.json`. Nothing is written into the repo.

## Design

- **Protocol:** VLESS + TLS + REALITY on TCP/443. REALITY reuses a real site's TLS handshake, so the connection has no VPN signature. No WireGuard anywhere.
- **Client:** local proxy only — works with ordinary hosting configs, no admin rights.
- **Countries:** US, CA, GB, DE, NL, FR, SE, JP, SG, AU, CH, FI, NO, DK, ES, IT, PL, BR, IN, KR.
- **UI:** ProtonVPN-inspired dark layout with original assets (no Proton trademarks).

## Verification

```bash
python -m unittest discover -s tests -v
```

The `server/`, `client/`, `ui/`, and `tests/` folders are the earlier modular build, kept as source and test coverage. You do not need them to run the app — everything is in `AegisVPN.py`.

## Free USA VPN

See [vpn/FREE-USA-VPN.md](vpn/FREE-USA-VPN.md) for the free accounts and no-account OpenVPN configs obtained this session, with exact caveats. Windscribe Free gives a selectable US server; TunnelBear Free is verified but auto-assigns; VPN Gate provides raw US `.ovpn` files with no signup.

## Free VPS, no credit card

See [FREE-VPS.md](FREE-VPS.md) for the current no-card options, which ones actually deliver a root shell with a usable IPv4, and the exact values to paste into the Servers tab. The app supports NAT ports and IPv6-only nodes via the **VPN port** and **Public address** fields.

## Cost note

The software is free. Running nodes requires VPS instances. No servers are bundled.

## License

MIT — see [LICENSE](LICENSE).
