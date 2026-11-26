import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import team_tools
import agent_dashboard


class TeamToolsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, payload):
        path = self.root / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def config(self):
        return {
            "schema_version": 1,
            "models": [
                {"id": "fast", "harness": "dsh", "cost_tier": "low"},
                {"id": "design", "harness": "kimi", "cost_tier": "unknown"},
                {"id": "review", "harness": "zcode", "cost_tier": "unknown"},
            ],
            "teams": [
                {"id": "balanced", "budget": "balanced", "roles": {
                    "executor": {"model": "fast", "thinking": "high"},
                    "designer": {"model": "design", "thinking": "high"},
                    "reviewer": {"model": "review", "thinking": "high"},
                }},
            ],
            "task_roles": {"website": {"required": ["executor", "designer"]}},
        }

    def test_missing_required_model_does_not_drop_role(self):
        config = self.write("config.json", self.config())
        args = type("Args", (), {"config": str(config), "snapshots": str(self.root / "none"), "task": "website", "models": ["fast"], "budget": None, "prefer": None})
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(team_tools.recommend(args), 1)

    def test_snapshot_round_trip_preserves_manual_provenance(self):
        source = self.write("input.json", {"entries": [{"model_id": "fast", "rank": 1, "harness": "dsh", "reasoning_effort": "high"}]})
        args = type("Args", (), {"input": str(source), "source_id": "official", "source_url": "https://example.com", "category": "website", "published_at": None, "benchmark_version": "v1", "directory": str(self.root / "rankings")})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(team_tools.import_snapshot(args), 0)
        snapshots = team_tools.load_snapshots(self.root / "rankings", "website")
        self.assertEqual(snapshots[0]["collection_method"], "manual_import")
        self.assertEqual(snapshots[0]["entries"][0]["reasoning_effort"], "high")

    def test_recommend_uses_same_category_evidence(self):
        config = self.write("config.json", self.config())
        source = self.write("input.json", {"entries": [{"model_id": "fast", "rank": 1}]})
        args = type("Args", (), {"input": str(source), "source_id": "official", "source_url": "https://example.com", "category": "website", "published_at": None, "benchmark_version": None, "directory": str(self.root / "rankings")})
        with contextlib.redirect_stdout(io.StringIO()):
            team_tools.import_snapshot(args)
        args = type("Args", (), {"config": str(config), "snapshots": str(self.root / "rankings"), "task": "website", "models": None, "budget": None, "prefer": ["design"]})
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(team_tools.recommend(args), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["evidence_status"], "same_category_snapshots")
        self.assertEqual(result["recommendation"]["preference_score"], 10)

    def test_invalid_snapshot_and_config_are_rejected(self):
        self.assertTrue(team_tools.validate_snapshot({"schema_version": 1, "entries": []}))
        config = self.config()
        config["teams"][0]["roles"]["designer"]["model"] = "unknown"
        self.assertTrue(team_tools.validate_config(config))

    def test_project_scaffold_does_not_overwrite(self):
        args = type("Args", (), {"project": str(self.root / "project")})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(team_tools.init_project(args), 0)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(team_tools.init_project(args), 2)
        self.assertTrue((self.root / "project" / "work" / "progress" / "reviews.md").exists())

    def test_dashboard_uses_plain_task_names_and_distinct_review_state(self):
        args = type("Args", (), {"project": str(self.root), "name": "修好核心操作"})
        self.assertEqual(agent_dashboard.init_dashboard(args), 0)
        update = type("Args", (), {
            "project": str(self.root), "agent": "core", "task": "修复核心操作闭环",
            "status": "review", "doing": "执行者已交回结果，等待主 Agent 检查。", "needs_user": None,
            "name": None, "phase": "checking", "summary": "实现已返回，正在检查结果。", "user_action": "",
        })
        self.assertEqual(agent_dashboard.update_dashboard(update), 0)
        result = agent_dashboard.load_dashboard(self.root)
        self.assertEqual(result["agents"][0]["task"], "修复核心操作闭环")
        self.assertEqual(result["agents"][0]["status"], "review")
        self.assertEqual(result["phase"], "checking")

    def test_dashboard_rejects_internal_stage_title_and_does_not_overwrite(self):
        args = type("Args", (), {"project": str(self.root), "name": "修好核心操作"})
        self.assertEqual(agent_dashboard.init_dashboard(args), 0)
        with self.assertRaises(ValueError):
            agent_dashboard.init_dashboard(args)
        update = type("Args", (), {
            "project": str(self.root), "agent": "core", "task": "实施-核心交互闭环",
            "status": "running", "doing": None, "needs_user": None,
            "name": None, "phase": None, "summary": None, "user_action": None,
        })
        with self.assertRaisesRegex(ValueError, "内部阶段词"):
            agent_dashboard.update_dashboard(update)

    def test_design_arena_documented_response(self):
        raw = {
            "success": True,
            "data": [{
                "displayName": "Example Model", "provider": "example",
                "openRouterId": "example/model", "winRate": 63.0,
                "elo": 1390, "avgGenerationTimeMs": 1000,
            }],
            "meta": {"arena": "models", "category": "website", "lastUpdated": "2026-01-01T00:00:00Z"},
            "timestamp": "2026-01-01T01:00:00Z",
        }
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps(raw).encode("utf-8")
        args = type("Args", (), {"arena": "models", "category": "website", "directory": str(self.root / "rankings")})
        with mock.patch.dict(team_tools.os.environ, {"DESIGN_ARENA_API_KEY": "test-only"}), mock.patch.object(team_tools.urllib.request, "urlopen", return_value=response), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(team_tools.collect_design_arena(args), 0)
        snapshot = team_tools.load_snapshots(self.root / "rankings", "website")[0]
        self.assertEqual(snapshot["source_published_at"], "2026-01-01T00:00:00Z")
        self.assertEqual(snapshot["entries"][0]["rank"], 1)
        self.assertEqual(snapshot["entries"][0]["metric_value"], 1390)
        self.assertNotIn("test-only", str(snapshot))

    def test_design_arena_requires_key_and_valid_metadata(self):
        args = type("Args", (), {"arena": "models", "category": "website", "directory": str(self.root / "rankings")})
        with mock.patch.dict(team_tools.os.environ, {}, clear=True), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(team_tools.collect_design_arena(args), 2)

    def test_design_arena_keeps_null_open_router_id(self):
        raw = {"success": True, "data": [{"displayName": "Builder", "openRouterId": None, "elo": 1200}], "meta": {"arena": "builders", "category": "website"}, "timestamp": "2026-01-01T00:00:00Z"}
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps(raw).encode()
        args = type("Args", (), {"arena": "builders", "category": "website", "directory": str(self.root / "rankings")})
        with mock.patch.dict(team_tools.os.environ, {"DESIGN_ARENA_API_KEY": "test-only"}), mock.patch.object(team_tools.urllib.request, "urlopen", return_value=response), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(team_tools.collect_design_arena(args), 0)
        entry = team_tools.load_snapshots(self.root / "rankings", "website")[0]["entries"][0]
        self.assertEqual(entry["model_id"], "Builder")
        self.assertIsNone(entry["openRouterId"])

    def test_multiple_sources_are_not_added_and_latest_wins(self):
        config = self.write("config.json", self.config())
        for source_id, date in (("one", "2026-01-01"), ("two", "2026-01-02")):
            source = self.write(f"{source_id}.json", {"entries": [{"model_id": "fast", "rank": 1}]})
            args = type("Args", (), {"input": str(source), "source_id": source_id, "source_url": "https://example.com", "category": "website", "published_at": None, "benchmark_version": None, "directory": str(self.root / "rankings")})
            with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(team_tools.dt, "datetime") as now:
                now.now.return_value.isoformat.return_value = date
                team_tools.import_snapshot(args)
        args = type("Args", (), {"config": str(config), "snapshots": str(self.root / "rankings"), "task": "website", "models": None, "budget": None, "prefer": ["unregistered"]})
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(team_tools.recommend(args), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(len(result["evidence"]), 2)
        self.assertEqual(result["recommendation"]["evidence_score"], 100)
        self.assertIn("未登记偏好", result["warning"])

    def test_no_evidence_warning_is_explicit(self):
        config = self.write("config.json", self.config())
        args = type("Args", (), {"config": str(config), "snapshots": str(self.root / "none"), "task": "website", "models": None, "budget": None, "prefer": None})
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(team_tools.recommend(args), 0)
        self.assertIn("无同分类榜单证据", json.loads(output.getvalue())["warning"])

    def test_default_team_and_distinct_harness_model_keys(self):
        config = self.config()
        config["models"].append({"key": "other/fast", "id": "fast", "harness": "other", "cost_tier": "unknown"})
        config["teams"][0]["roles"]["executor"]["model"] = "fast"
        config["teams"].append({
            "id": "方案二", "status": "default", "budget": "balanced",
            "roles": {
                "designer": {"model": "design", "thinking": "high"},
                "design_executor": {"model": "other/fast", "thinking": "enabled"},
            },
        })
        config["task_roles"]["website"]["required"] = ["designer", "design_executor"]
        path = self.write("config.json", config)
        args = type("Args", (), {"config": str(path), "snapshots": str(self.root / "none"), "task": "website", "models": None, "budget": None, "prefer": None})
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(team_tools.recommend(args), 0)
        result = json.loads(output.getvalue())["recommendation"]
        self.assertEqual(result["team_id"], "方案二")
        self.assertEqual(result["roles"]["design_executor"]["harness"], "other")
        self.assertEqual(result["roles"]["design_executor"]["model_id"], "fast")


if __name__ == "__main__":
    unittest.main()
