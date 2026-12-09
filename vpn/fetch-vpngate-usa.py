#!/usr/bin/env python3
"""Refresh free USA OpenVPN configs from VPN Gate (no account, no card)."""

import base64
import re
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://www.vpngate.net/api/iphone/"


def main() -> None:
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as response:
        lines = response.read().decode("utf-8", "replace").splitlines()
    count = 0
    for line in lines:
        if line.startswith("*") or line.startswith("#") or not line.strip():
            continue
        parts = line.split(",")
        if len(parts) < 15 or parts[6] != "US":
            continue
        config = base64.b64decode(parts[-1]).decode("utf-8", "replace")
        remote = re.search(r"^remote\s+(\S+)\s+(\d+)", config, re.M)
        proto = re.search(r"^proto\s+(\S+)", config, re.M)
        print(
            f"{parts[0]} {parts[1]} remote={remote.groups() if remote else None} proto={proto.group(1) if proto else None}"
        )
        (HERE / f"usa-{count + 1}.ovpn").write_text(config, encoding="utf-8")
        count += 1
    print(f"wrote {count} USA config(s)")


if __name__ == "__main__":
    main()
