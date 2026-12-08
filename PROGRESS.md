# AegisVPN — Progress

## Latest step

**Step 2 — Client backend (DONE).** Added `client/aegis.py`: loads `client/nodes.json`, builds a VLESS+REALITY outbound with local SOCKS5 (1080) and HTTP (1081) inbounds, launches/stops Xray on node switch, toggles the system proxy, and serves a REST API (`/api/status`, `/api/nodes`, `/api/connect`, `/api/disconnect`, `/api/system-proxy`). Verified: 10 nodes loaded, config protocol/security correct, API GETs return expected data. Pushed to GitHub.

## Next action

**Step 3 — ProtonVPN-style dashboard.** Build `ui/index.html`, `ui/styles.css`, `ui/app.js`: dark navy/purple layout, country list with flags, big Connect button, live status, server list. Wire every control to the Step 2 REST API. Commit and push.

## Step log

- [x] Step 0 — Repo scaffold + initial push
- [x] Step 1 — Server toolkit (installer + node generator, USA included)
- [x] Step 2 — Client backend (local proxy, node switching, REST API)
- [ ] Step 3 — ProtonVPN-style dashboard
- [ ] Step 4 — Smoke tests + README + progress update
- [ ] Step 5 — Optional launcher/packaging

## Decisions locked

- No WireGuard anywhere. Primary protocol: VLESS + TLS + REALITY on TCP/443.
- Client uses a local SOCKS5/HTTP proxy, not a TUN device.
- 10 nodes: US, CA, GB, DE, NL, FR, SE, JP, SG, AU. USA is required.
- UI mimics ProtonVPN's look with original assets only.
- GitHub pushes happen after every step.
