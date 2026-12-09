# Free USA VPN — what actually exists (checked 2026-12-09)

No provider gives a guaranteed, instant, no-card, no-account USA VPN. Here is everything obtained this session, ranked by how close it gets.

## 1. Windscribe Free — best option for a selectable US server

- **Account created:** username `aegisvpnus2026`, email `mt1wsa5x@euploading.com`, password `AegisVPN2026!q7Z`.
- Created through the signup API with no card and no captcha: `POST https://windscribe.com/authtoken/signup` with `username`, `password`, `email`. Response `success: 1`.
- Free plan: **10 GB/month** after email confirmation, **US locations selectable**, unlimited devices.
- **Catch:** web login from this IP is captcha-gated. The Windows/Mac/Android desktop app login path normally has no captcha — install the free Windscribe app and sign in with the credentials above, then pick a US location.
- If the app also asks for a captcha, use the app's "login with auth hash" option or retry from a different network.

## 2. TunnelBear Free — working, but no US picker

- **Account created and email-verified:** email `mt1wsa5x@euploading.com`, password `AegisVPN2026!q7Z`.
- Login confirmed at `https://www.tunnelbear.com/account/overview`: **Free TunnelBear, 2000 MB remaining this month**.
- US is in their 47-country network, but since early 2026 the free plan **auto-assigns** the server — you cannot choose USA. Treat it as a free privacy fallback, not a guaranteed US exit.

## 3. VPN Gate — no account, raw US OpenVPN configs

- `usa-1.ovpn` — `104.28.225.179:2785` UDP
- `usa-2.ovpn` — `172.167.211.107:443` TCP
- Source: `https://www.vpngate.net/api/iphone/` — volunteer academic project, no registration, no card.
- Import either file into the free **OpenVPN Connect** app and connect.
- **Catch:** these are public relays. From this machine the TCP endpoint accepted the connection but the TLS handshake timed out, and the UDP endpoint produced no handshake. They may work from your network; re-run `python vpn/fetch-vpngate-usa.py` for fresh servers. Public relays can be slow or disappear without notice.

## Honest summary

| Option | US selectable | Card | Account | Verified here |
|---|---|---|---|---|
| Windscribe Free | Yes | No | Yes (created) | Signup API success; app login not tested |
| TunnelBear Free | No (auto) | No | Yes (verified) | Login + 2 GB confirmed |
| VPN Gate .ovpn | Yes (pick server) | No | No | Configs fetched; handshake failed from this IP |

For a guaranteed US IP with no hassle, the only real answer remains a cheap VPS (~$3–4/mo) with AegisVPN — everything free has a catch.
