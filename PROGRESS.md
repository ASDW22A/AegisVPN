# AegisVPN — Progress

## Latest step

**Step 9 — Free USA VPN accounts + configs (DONE).** Created a Windscribe Free account via the no-captcha signup API (US locations selectable on free plan), verified a TunnelBear Free account (2 GB/month, login confirmed), and fetched two no-account USA OpenVPN configs from VPN Gate into `vpn/`. Added `vpn/FREE-USA-VPN.md` with exact credentials and caveats, plus `vpn/fetch-vpngate-usa.py` to refresh configs. Also completed the missing `proton-register` skill script (`scripts/register.mjs`).

## Next action

**None — objective delivered.** Use the Windscribe account in the free desktop app and pick a US location; or import `vpn/usa-2.ovpn` into OpenVPN Connect. See `vpn/FREE-USA-VPN.md`.

## Step log

- [x] Step 0 — Repo scaffold + initial push
- [x] Step 1 — Server toolkit (installer + node generator, USA included)
- [x] Step 2 — Client backend (local proxy, node switching, REST API)
- [x] Step 3 — ProtonVPN-style dashboard
- [x] Step 4 — Smoke tests + README + progress update
- [x] Step 5 — One-click launcher/packaging
- [x] Step 6 — All-in-one single-file app
- [x] Step 7 — Standalone Windows exe
- [x] Step 8 — Free VPS guide + NAT/IPv6 node support
- [x] Step 9 — Free USA VPN accounts + configs

## Decisions locked

- No WireGuard anywhere. Primary protocol: VLESS + TLS + REALITY on TCP/443.
- Client uses a local SOCKS5/HTTP proxy, not a TUN device.
- USA is always available in the country list.
- UI mimics ProtonVPN's look with original assets only.
- One file, one command — no manual setup steps for the user.
- GitHub pushes happen after every step.
