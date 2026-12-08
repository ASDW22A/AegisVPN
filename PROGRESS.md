# AegisVPN — Progress

## Latest step

**Step 0 — Repo scaffold (DONE).** Created the repository, README, license, ignore rules, and this progress file. Initial commit pushed to GitHub.

## Next action

**Step 1 — Server toolkit.** Write `server/install-xray.sh` (one-shot Xray + REALITY deploy over SSH) and `server/gen-nodes.py` (generates a 10-country manifest including USA, with UUIDs and shortIds). Add `server/nodes.example.json`. Commit and push.

## Step log

- [x] Step 0 — Repo scaffold + initial push
- [ ] Step 1 — Server toolkit (installer + node generator, USA included)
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
