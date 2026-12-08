#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
[ -f client/nodes.json ] || python3 server/gen_nodes.py --dry-run
python3 -m webbrowser -t http://127.0.0.1:8750 >/dev/null 2>&1 || true
exec python3 client/aegis.py
