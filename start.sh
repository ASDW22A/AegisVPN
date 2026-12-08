#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ -x ./AegisVPN ]; then exec ./AegisVPN; fi
exec python3 AegisVPN.py
