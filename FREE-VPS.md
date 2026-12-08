# Free VPS without a credit card — 2026 guide

Verified with Exa search on 2026-12-08. The blunt truth: **no-card + root + dedicated IPv4 is rare.** Most "free VPS" sites are ad farms or trials that ask for a card at activation. The options below are the ones that actually exist, ranked by usefulness for AegisVPN.

## 1. RackNerd × AdminBolt giveaway — best option

- **Specs:** 3 vCPU, 4 GB RAM, 60 GB SSD, 7 TB/month, 1 Gbps, **1 dedicated IPv4**, full root, free for 12 months.
- **Card:** none. No KYC, no payment method on file, no renewal obligation.
- **Catch:** it's a lottery. 100 VPS (later +50) released in surprise batches on LowEndTalk. You need a forum account (manual approval) and must reply with the current batch keyword. Winners are drawn at random.
- **Where:** https://lowendtalk.com/discussion/221872/giveaway-by-adminbolt-racknerd-100x-free-vps-for-a-year-20x-lifetime-licenses-lets-talk
- **Why it fits:** dedicated IPv4 + all ports open means the app's default port 443 works with no overrides.

## 2. freevps.it.com — claim to check

- **Claimed specs:** 2 vCPU, 4 GB RAM, 50 GB NVMe, 3 TB/month, **dedicated IPv4**, KVM root, regions US (NY/LA), DE, NL, SG. Email verification only, no card, "no expiry".
- **Risk:** ScamAdviser says "very likely safe" but flags low traffic rank and hidden WHOIS; the site is young. Treat as unverified — use a throwaway email, never reuse a password, and don't store anything important there.
- **Where:** https://freevps.it.com/
- **Why it fits:** if real, dedicated IPv4 + US/DE/NL/SG regions map directly onto the app's country list.

## 3. vpsfree.io — free NAT VPS

- **Specs:** root SSH, shared IPv4 with an assigned port range, **own IPv6 with every port open including 443**, no card, email only.
- **Catch:** free servers run 10 days and must be renewed with a short sponsor step. Shared IPv4 means port 443 is usually not yours; use the assigned port or the IPv6 address.
- **Where:** https://vpsfree.io/
- **App settings:** set **VPN port** to an assigned port and **Public address** to the shared IPv4 shown in the panel — or use the IPv6 address if your network has IPv6.

## 4. NeoHeberg — free VPS, IPv6 only

- **Specs:** 512 MB RAM, 25% vCPU, 5 GB SSD, 250 GB/month, root, no card.
- **Catch:** **IPv6 only** (dedicated IPv4 costs €1.50/month). Manual renewal required; suspended after a grace period if not renewed. One VPS per account.
- **Where:** https://neoheberg.fr
- **App settings:** paste the IPv6 address into **Public address**, leave VPN port 443.

## 5. Simafri — free VPS for a project

- **Specs:** 0.5 vCPU, 512 MB, 5 GB NVMe, root + Docker, public IPv6, no card, no end date while credit is kept.
- **Catch:** you need your own domain, must present a project, and must display "Hosted by Simafri" on its homepage. Waiting list. IPv6 only for the server.
- **Where:** https://www.simafri.com/en/free-vps/

## 6. vyce Vps-Mini — GitHub-based

- **Specs:** 1 core, 2 GB RAM, 6 GB disk, root SSH, public IPv6, $0.
- **Catch:** GitHub account at least 30 days old; renew every 30 days; servers idle 3 days get deleted; locations often full.
- **Where:** listed at https://free-vps-guide.netlify.app/

## Avoid

- **GratisVPS.net** — Trustpilot 1.8/5 (94% one-star). Multiple reports of SMS walls, ad-click loops, and no credentials ever issued. Independent audit records it as non-delivering.
- **Oracle Cloud / Google Cloud / AWS / Azure** — generous free tiers, but all require a card for identity verification. Not no-card.
- Any site promising "unlimited free VPS, no signup" — ad farm or credential harvest.

## Putting credentials into AegisVPN

1. Run `AegisVPN.exe` (or `python AegisVPN.py`). The dashboard opens automatically.
2. Go to **Servers → Add one server**.
3. Fill from the provider's panel:
   - **Country** — pick the node's country (US is first in the list).
   - **SSH host / IP** — the IP the provider gives you.
   - **SSH user** — usually `root`.
   - **SSH port** — usually `22`.
   - **Password** — the root password from the panel. Leave blank and use **SSH key path** if the provider gave you a key file.
   - **VPN port** — `443` for a dedicated IPv4; for a NAT VPS use the assigned port (e.g. `8443`).
   - **Public address** — leave blank for a dedicated IP. For NAT, paste the shared IPv4 shown by the provider. For IPv6-only, paste the IPv6 address.
4. Click **Deploy this server**. The app SSHes in, installs Xray, generates the VLESS+REALITY credentials, and saves the node. Nothing to copy or paste manually.
5. Go back to **Dashboard**, pick the country, press **CONNECT**.

Bulk format for many nodes (one per line):

```
US|1.2.3.4|root|password|443|
DE|5.6.7.8|root|password|8443|shared.example.net
JP|2001:db8::1|root|password|443|2001:db8::1
```

Fields: `country | ssh host | user | password | vpn port | public address` (last two optional).

## Reality checks

- Free nodes get reclaimed or suspended. Re-deploy when one dies; keep the bulk list saved so it takes one click.
- IPv6-only nodes are useless if your network has no IPv6 — Egypt mobile networks often don't. Prefer a dedicated IPv4 node (options 1 and 2).
- Check the provider's acceptable-use policy. vpsfree.io explicitly allows personal VPN use; others may not. Use one node per person and don't resell.
- A free node's IP may already be blocked by the network you're on. If a node connects but won't pass traffic, try another country.
- No free provider can promise uptime. This is a test setup, not a production service.
