# AegisVPN — Progress

## Latest step

**Step 5 — One-click launcher (DONE).** Added `start.cmd` (Windows) and `start.sh` (Linux/macOS): generate the manifest if missing, open the dashboard, start the backend. All planned steps are complete and pushed.

## Next action

**None — build complete.** To go live: provision 10 VPS nodes, run `server/install-xray.sh` on each, paste the printed client blobs into `server/nodes.json`, run `python server/gen_nodes.py`, install Xray on the client, then run `start.cmd` / `start.sh`.

## Step log

- [x] Step 0 — Repo scaffold + initial push
- [x] Step 1 — Server toolkit (installer + node generator, USA included)
- [x] Step 2 — Client backend (local proxy, node switching, REST API)
- [x] Step 3 — ProtonVPN-style dashboard
- [x] Step 4 — Smoke tests + README + progress update
- [x] Step 5 — One-click launcher/packaging

## Decisions locked

- No WireGuard anywhere. Primary protocol: VLESS + TLS + REALITY on TCP/443.
- Client uses a local SOCKS5/HTTP proxy, not a TUN device.
- 10 nodes: US, CA, GB, DE, NL, FR, SE, JP, SG, AU. USA is required.
- UI mimics ProtonVPN's look with original assets only.
- GitHub pushes happen after every step.
