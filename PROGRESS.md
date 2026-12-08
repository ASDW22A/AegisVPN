# AegisVPN — Progress

## Latest step

**Step 6 — All-in-one app (DONE).** Replaced the multi-script workflow with a single file, `AegisVPN.py`. It embeds the ProtonVPN-style dashboard, auto-downloads Xray, auto-installs paramiko, deploys VPS nodes over SSH from the UI (single + bulk), manages node state in `~/.aegisvpn/state.json`, and runs the local proxy. Launchers now start this one file. Verified: compile OK, all API endpoints respond, connect/disconnect cycle works with a stub Xray. Pushed to GitHub.

## Next action

**None — app complete.** Run `start.cmd` (Windows) or `python AegisVPN.py`, open the Servers tab, add VPS nodes, then connect from the Dashboard.

## Step log

- [x] Step 0 — Repo scaffold + initial push
- [x] Step 1 — Server toolkit (installer + node generator, USA included)
- [x] Step 2 — Client backend (local proxy, node switching, REST API)
- [x] Step 3 — ProtonVPN-style dashboard
- [x] Step 4 — Smoke tests + README + progress update
- [x] Step 5 — One-click launcher/packaging
- [x] Step 6 — All-in-one single-file app

## Decisions locked

- No WireGuard anywhere. Primary protocol: VLESS + TLS + REALITY on TCP/443.
- Client uses a local SOCKS5/HTTP proxy, not a TUN device.
- USA is always available in the country list.
- UI mimics ProtonVPN's look with original assets only.
- One file, one command — no manual setup steps for the user.
- GitHub pushes happen after every step.
