#!/usr/bin/env bash
# AegisVPN node installer — VLESS + TLS + REALITY on TCP/443.
# Run as root on the VPS:  bash install-xray.sh [dest_host] [port]
# Prints a client JSON blob on stdout and writes /root/aegis-client.json.
set -euo pipefail

DEST_HOST="${1:-www.microsoft.com}"
PORT="${2:-443}"
SNI="$DEST_HOST"
BIN=/usr/local/bin/xray
CONF=/etc/xray/config.json

command -v curl >/dev/null || { echo "curl required" >&2; exit 1; }

if ! command -v xray >/dev/null; then
  bash -c "$(curl -fsSL https://github.com/XTLS/Xray-core/install.sh)"
fi

UUID="$(cat /proc/sys/kernel/random/uuid)"
SHORT_ID="$(openssl rand -hex 8 2>/dev/null || head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')"
KEYPAIR="$($BIN x25519)"
PRIVATE_KEY="$(printf '%s\n' "$KEYPAIR" | awk '/PrivateKey/{print $2}')"
PUBLIC_KEY="$(printf '%s\n' "$KEYPAIR" | awk '/Password/{print $2}')"

mkdir -p "$(dirname "$CONF")"
cat > "$CONF" <<EOF
{
  "log": { "loglevel": "warning" },
  "inbounds": [{
    "port": $PORT,
    "protocol": "vless",
    "settings": {
      "clients": [{ "id": "$UUID", "level": 0, "email": "aegis@local" }],
      "decryption": "none"
    },
    "streamSettings": {
      "network": "raw",
      "security": "reality",
      "realitySettings": {
        "show": false,
        "dest": "$DEST_HOST:443",
        "xver": 0,
        "serverNames": ["$SNI"],
        "privateKey": "$PRIVATE_KEY",
        "shortIds": ["$SHORT_ID"]
      }
    }
  }],
  "outbounds": [{ "protocol": "freedom", "tag": "direct" }]
}
EOF

cat > /etc/systemd/system/xray.service <<EOF
[Unit]
Description=AegisVPN Xray node
After=network.target
[Service]
ExecStart=$BIN run -config $CONF
Restart=on-failure
RestartSec=3
User=root
[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now xray

if command -v ufw >/dev/null; then ufw allow "$PORT"/tcp >/dev/null 2>&1 || true; fi
if command -v firewall-cmd >/dev/null; then
  firewall-cmd --permanent --add-port="$PORT"/tcp >/dev/null 2>&1 || true
  firewall-cmd --reload >/dev/null 2>&1 || true
fi

ADDR="$(curl -fsS --max-time 5 https://api.ipify.org 2>/dev/null || hostname -I | awk '{print $1}')"
CLIENT_JSON="$(printf '{"address":"%s","port":%s,"uuid":"%s","shortId":"%s","publicKey":"%s","serverName":"%s","network":"raw","security":"reality"}' \
  "$ADDR" "$PORT" "$UUID" "$SHORT_ID" "$PUBLIC_KEY" "$SNI")"
printf '%s\n' "$CLIENT_JSON" | tee /root/aegis-client.json
