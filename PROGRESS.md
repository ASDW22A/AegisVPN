# AegisVPN — Progress

## Latest step

**Step 4 — Smoke tests + docs (DONE).** Added `tests/test_smoke.py` (5 offline tests: 10 nodes with USA mandatory, client config shape, REST API, UI assets). Renamed `gen-nodes.py` → `gen_nodes.py` so it imports cleanly. README now has a full quick start and verification command. `python -m unittest discover -s tests -v` → 5 tests OK. Pushed to GitHub.

## Next action

**Step 5 — One-click launcher.** Add `start.cmd` (Windows) and `start.sh` (Linux/macOS) that generate the manifest if missing, start `client/aegis.py`, and open the dashboard in a browser. Commit and push.

## Step log

- [x] Step 0 — Repo scaffold + initial push
- [x] Step 1 — Server toolkit (installer + node generator, USA included)
- [x] Step 2 — Client backend (local proxy, node switching, REST API)
- [x] Step 3 — ProtonVPN-style dashboard
- [x] Step 4 — Smoke tests + README + progress update
- [ ] Step 5 — Optional launcher/packaging

## Decisions locked

- No WireGuard anywhere. Primary protocol: VLESS + TLS + REALITY on TCP/443.
- Client uses a local SOCKS5/HTTP proxy, not a TUN device.
- 10 nodes: US, CA, GB, DE, NL, FR, SE, JP, SG, AU. USA is required.
- UI mimics ProtonVPN's look with original assets only.
- GitHub pushes happen after every step.
