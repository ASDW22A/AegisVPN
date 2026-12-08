# AegisVPN — Progress

## Latest step

**Step 7 — Standalone exe (DONE).** Built `AegisVPN.exe` (14.6 MB, PyInstaller onefile, no console) from the single-file app and committed it at the repo root. Verified the exe boots, serves `/api/bootstrap` with `xray: true, paramiko: true`, and downloads Xray into `~/.aegisvpn/bin/` on first run. `start.cmd` prefers the exe automatically.

## Next action

**None — app complete.** Double-click `AegisVPN.exe` (Windows) or run `python AegisVPN.py`, open the Servers tab, add VPS nodes, then connect from the Dashboard.

## Step log

- [x] Step 0 — Repo scaffold + initial push
- [x] Step 1 — Server toolkit (installer + node generator, USA included)
- [x] Step 2 — Client backend (local proxy, node switching, REST API)
- [x] Step 3 — ProtonVPN-style dashboard
- [x] Step 4 — Smoke tests + README + progress update
- [x] Step 5 — One-click launcher/packaging
- [x] Step 6 — All-in-one single-file app
- [x] Step 7 — Standalone Windows exe

## Decisions locked

- No WireGuard anywhere. Primary protocol: VLESS + TLS + REALITY on TCP/443.
- Client uses a local SOCKS5/HTTP proxy, not a TUN device.
- USA is always available in the country list.
- UI mimics ProtonVPN's look with original assets only.
- One file, one command — no manual setup steps for the user.
- GitHub pushes happen after every step.
