# AegisVPN — Progress

## Latest step

**Step 1 — Server toolkit (DONE).** Added `server/install-xray.sh` (VLESS + TLS + REALITY on 443, systemd, firewall, prints client JSON), `server/gen-nodes.py` (10-country manifest, USA enforced), and `server/nodes.example.json`. Verified with `python server/gen-nodes.py --dry-run` → 10 nodes, US first. Pushed to GitHub.

## Next action

**Step 2 — Client backend.** Write `client/aegis.py`: load `client/nodes.json`, generate a per-node Xray client config, launch Xray as a local SOCKS5/HTTP proxy, switch nodes, expose a small REST API for the UI, and add a system-proxy helper. Commit and push.

## Step log

- [x] Step 0 — Repo scaffold + initial push
- [x] Step 1 — Server toolkit (installer + node generator, USA included)
- [ ] Step 2 — Client backend (local proxy, node switching, REST API)
- [ ] Step 3 — ProtonVPN-style dashboard
- [ ] Step 4 — Smoke tests + README + progress update
- [ ] Step 5 — Optional launcher/packaging

## Decisions locked

- No WireGuard anywhere. Primary protocol: VLESS + TLS + REALITY on TCP/443.
- Client uses a local SOCKS5/HTTP proxy, not a TUN device.
- 10 nodes: US, CA, GB, DE, NL, FR, SE, JP, SG, AU. USA is required.
- UI mimics ProtonVPN's look with original assets only.
- GitHub pushes happen after every step.
