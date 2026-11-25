import json
import sys
import tempfile
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ensure_kimi_mcp as kimi


class EnsureKimiMcpTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name) / ".kimi-code"
        self.home.mkdir()
        self.mcp = self.home / "mcp.json"

    def tearDown(self):
        self.temp.cleanup()

    def test_parse_version_accepts_canary(self):
        self.assertEqual(kimi.parse_version("kimi 2.8.0-canary.20261125"), (2, 8, 0))
        self.assertEqual(kimi.parse_version("2.7.3"), (2, 7, 3))
        self.assertIsNone(kimi.parse_version("unknown"))

    def test_apply_adds_entry_and_keeps_existing_servers(self):
        self.mcp.write_text(
            json.dumps({"mcpServers": {"magpie": {"url": "http://127.0.0.1:3425/mcp/magpie/hub/kimi"}}}),
            encoding="utf-8",
        )
        status, backup = kimi.ensure_entry(self.mcp, Path("C:/magpie/magpie.exe"))
        self.assertEqual(status, "added")
        self.assertTrue(backup.exists())
        data = json.loads(self.mcp.read_text(encoding="utf-8"))
        self.assertIn("magpie", data["mcpServers"])
        self.assertEqual(data["mcpServers"]["magpie-search"]["args"], ["mcp", "search"])
        self.assertTrue(data["mcpServers"]["magpie-search"]["command"].endswith("magpie.exe"))

    def test_apply_is_idempotent(self):
        self.mcp.write_text(json.dumps({"mcpServers": {}}), encoding="utf-8")
        first, _ = kimi.ensure_entry(self.mcp, Path("C:/magpie/magpie.exe"))
        second, backup = kimi.ensure_entry(self.mcp, Path("C:/magpie/magpie.exe"))
        self.assertEqual(first, "added")
        self.assertEqual(second, "present")
        self.assertIsNone(backup)

    def test_replaces_wrong_search_entry(self):
        self.mcp.write_text(
            json.dumps({"mcpServers": {"magpie-search": {"command": "other.exe", "args": []}}}),
            encoding="utf-8",
        )
        status, backup = kimi.ensure_entry(self.mcp, Path("C:/magpie/magpie.exe"))
        self.assertEqual(status, "replaced")
        self.assertTrue(backup.exists())
        data = json.loads(self.mcp.read_text(encoding="utf-8"))
        self.assertEqual(data["mcpServers"]["magpie-search"]["args"], ["mcp", "search"])


if __name__ == "__main__":
    unittest.main()
