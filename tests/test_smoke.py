#!/usr/bin/env python3
"""Offline smoke checks — no VPS or Xray binary required."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "client"))

import aegis  # noqa: E402
import gen_nodes  # noqa: E402


class NodeGeneration(unittest.TestCase):
    def test_builds_ten_nodes_with_usa(self) -> None:
        raw = json.loads(
            (ROOT / "server" / "nodes.example.json").read_text(encoding="utf-8")
        )
        out = gen_nodes.build(raw, dry_run=True)
        self.assertEqual(len(out["nodes"]), 10)
        self.assertEqual(out["nodes"][0]["country"], "US")
        for node in out["nodes"]:
            self.assertTrue(node["uuid"])
            self.assertTrue(node["publicKey"])
            self.assertEqual(node["security"], "reality")

    def test_usa_is_mandatory(self) -> None:
        raw = {"nodes": [{"country": "DE", "host": "de.example.com"}]}
        with self.assertRaises(SystemExit):
            gen_nodes.build(raw, dry_run=True)


class ClientBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        raw = json.loads(
            (ROOT / "server" / "nodes.example.json").read_text(encoding="utf-8")
        )
        manifest = gen_nodes.build(raw, dry_run=True)
        tmp = Path(tempfile.mkdtemp())
        path = tmp / "nodes.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        cls.original = aegis.NODES_FILE
        aegis.NODES_FILE = path
        cls.app = aegis.Aegis(None, system_proxy=False)

    @classmethod
    def tearDownClass(cls) -> None:
        aegis.NODES_FILE = cls.original

    def test_config_shape(self) -> None:
        cfg = self.app.config_for(self.app.nodes[0])
        self.assertEqual(cfg["outbounds"][0]["protocol"], "vless")
        self.assertEqual(cfg["outbounds"][0]["streamSettings"]["security"], "reality")
        self.assertEqual(
            cfg["outbounds"][0]["settings"]["vnext"][0]["users"][0]["flow"],
            "xtls-rprx-vision",
        )
        self.assertEqual([i["protocol"] for i in cfg["inbounds"]], ["socks", "http"])

    def test_api(self) -> None:
        srv = aegis.ThreadingHTTPServer(("127.0.0.1", 0), aegis.make_handler(self.app))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_port}"
        try:
            status = json.load(urllib.request.urlopen(base + "/api/status"))
            self.assertFalse(status["connected"])
            nodes = json.load(urllib.request.urlopen(base + "/api/nodes"))
            self.assertEqual(len(nodes), 10)
            self.assertEqual(urllib.request.urlopen(base + "/").status, 200)
            req = urllib.request.Request(
                base + "/api/connect",
                data=b'{"id":"nope"}',
                headers={"Content-Type": "application/json"},
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertEqual(ctx.exception.code, 400)
            req = urllib.request.Request(
                base + "/api/disconnect",
                data=b"{}",
                headers={"Content-Type": "application/json"},
            )
            self.assertFalse(json.load(urllib.request.urlopen(req))["connected"])
        finally:
            srv.shutdown()


class UiFiles(unittest.TestCase):
    def test_assets_exist(self) -> None:
        for name in ("index.html", "styles.css", "app.js"):
            self.assertTrue((ROOT / "ui" / name).is_file(), name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
