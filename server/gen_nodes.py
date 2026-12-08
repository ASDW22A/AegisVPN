#!/usr/bin/env python3
"""Build the client node manifest from a server list.

Usage:
    python gen-nodes.py                       # reads nodes.json (or nodes.example.json)
    python gen-nodes.py --dry-run             # synthesize placeholder client keys
    python gen-nodes.py --input my.json --output ../client/nodes.json

Each node's `client` block is the JSON printed by install-xray.sh on that VPS.
Without it, a placeholder is generated so the pipeline stays testable offline.
"""

from __future__ import annotations

import argparse
import json
import secrets
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COUNTRIES = {
    "US": "United States",
    "CA": "Canada",
    "GB": "United Kingdom",
    "DE": "Germany",
    "NL": "Netherlands",
    "FR": "France",
    "SE": "Sweden",
    "JP": "Japan",
    "SG": "Singapore",
    "AU": "Australia",
}
FLAGS = {
    "US": "🇺🇸",
    "CA": "🇨🇦",
    "GB": "🇬🇧",
    "DE": "🇩🇪",
    "NL": "🇳🇱",
    "FR": "🇫🇷",
    "SE": "🇸🇪",
    "JP": "🇯🇵",
    "SG": "🇸🇬",
    "AU": "🇦🇺",
}


def placeholder(node: dict) -> dict:
    return {
        "address": node.get("host", "example.com"),
        "port": int(node.get("port", 443)),
        "uuid": str(uuid.uuid4()),
        "shortId": secrets.token_hex(8),
        "publicKey": secrets.token_hex(32),
        "serverName": node.get("sni", "www.microsoft.com"),
        "network": "raw",
        "security": "reality",
    }


def build(raw: dict, dry_run: bool) -> dict:
    nodes = []
    seen = set()
    for entry in raw.get("nodes", []):
        code = entry.get("country", "").upper()
        if code not in COUNTRIES:
            print(f"skip unknown country: {code}", file=sys.stderr)
            continue
        if code in seen:
            print(f"skip duplicate country: {code}", file=sys.stderr)
            continue
        seen.add(code)
        client = entry.get("client")
        if not client and dry_run:
            client = placeholder(entry)
        if not client:
            print(
                f"warning: {code} has no client block; using placeholder",
                file=sys.stderr,
            )
            client = placeholder(entry)
        nodes.append(
            {
                "id": code.lower(),
                "country": code,
                "name": entry.get("name", COUNTRIES[code]),
                "flag": FLAGS[code],
                "host": entry.get("host", ""),
                **client,
            }
        )
    if not any(n["country"] == "US" for n in nodes):
        raise SystemExit("error: a USA node is mandatory")
    return {"nodes": nodes}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=None)
    ap.add_argument("--output", default=str(ROOT / "client" / "nodes.json"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    src = Path(args.input) if args.input else (HERE / "nodes.json")
    if not src.exists():
        src = HERE / "nodes.example.json"
    raw = json.loads(src.read_text(encoding="utf-8"))
    out = build(raw, args.dry_run)

    dest = Path(args.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(out['nodes'])} nodes -> {dest}")
    print("countries: " + ", ".join(n["country"] for n in out["nodes"]))


if __name__ == "__main__":
    main()
