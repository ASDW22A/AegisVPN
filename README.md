# AegisVPN

Free, open-source, multi-country VPN toolkit with a ProtonVPN-inspired UI. No WireGuard — built around Xray (VLESS over TLS + REALITY on port 443) for networks that block WG/OpenVPN fingerprints.

## Status

| Step | State |
|---|---|
| 0. Repo scaffold | done |
| 1. Server toolkit (Xray installer + 10-node generator, USA included) | pending |
| 2. Client backend (local proxy, node switch, REST API) | pending |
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

## Cost note

The software is free. Running nodes requires VPS instances; free/low-cost provider options are documented in the server step. No servers are bundled with this repo.

## License

MIT — see [LICENSE](LICENSE).
