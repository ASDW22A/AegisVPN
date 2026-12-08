# AegisVPN — Progress

## Latest step

**Step 8 — Free VPS guide + NAT/IPv6 support (DONE).** Added `FREE-VPS.md` with researched no-credit-card options (RackNerd giveaway, freevps.it.com, vpsfree.io, NeoHeberg, Simafri, vyce) and the exact field values to paste into the app. Added **VPN port** and **Public address** fields to the Servers tab so NAT and IPv6-only free VPS nodes work; bulk format extended to `country|host|user|password|port|public_address`. Rebuilt the exe.

## Next action

**None — app complete.** Double-click `AegisVPN.exe` (Windows) or run `python AegisVPN.py`, open the Servers tab, add a free VPS from `FREE-VPS.md`, then connect from the Dashboard.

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

## Decisions locked

- No WireGuard anywhere. Primary protocol: VLESS + TLS + REALITY on TCP/443.
- Client uses a local SOCKS5/HTTP proxy, not a TUN device.
- USA is always available in the country list.
- UI mimics ProtonVPN's look with original assets only.
- One file, one command — no manual setup steps for the user.
- GitHub pushes happen after every step.
