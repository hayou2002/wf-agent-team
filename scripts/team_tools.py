#!/usr/bin/env python3
"""Model evidence snapshots, team recommendations, and project scaffolding.

Exit codes: 0 success; 1 invalid data or no usable recommendation; 2 environment/input error.
Network collection is optional and requires an explicitly supplied API credential.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
VALID_ROLES = {"planner", "explorer", "executor", "designer", "design_executor", "reviewer", "advisor"}
VALID_EFFORTS = {"none", "low", "medium", "high", "max", "enabled"}


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取 {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path}: 顶层必须是对象")
    return value


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def validate_snapshot(payload: dict) -> list[str]:
    errors = []
    if payload.get("schema_version") != 1:
        errors.append("schema_version 必须为 1")
    for field in ("source_id", "source_url", "category", "collected_at", "collection_method", "entries"):
        if field not in payload:
            errors.append(f"缺少 {field}")
    if payload.get("collection_method") not in {"official_api", "manual_import"}:
        errors.append("collection_method 必须为 official_api 或 manual_import")
    if payload.get("benchmark_version") is not None and not isinstance(payload["benchmark_version"], str):
        errors.append("benchmark_version 必须是字符串或 null")
    if not isinstance(payload.get("entries"), list) or not payload["entries"]:
        errors.append("entries 必须是非空数组")
        return errors
    seen = set()
    for index, entry in enumerate(payload["entries"]):
        if not isinstance(entry, dict):
            errors.append(f"entries[{index}] 必须是对象")
            continue
        for field in ("model_id", "rank"):
            if field not in entry:
                errors.append(f"entries[{index}] 缺少 {field}")
        model_id = str(entry.get("model_id", ""))
        if model_id in seen:
            errors.append(f"重复模型 {model_id}")
        seen.add(model_id)
        if not isinstance(entry.get("rank"), int) or entry["rank"] < 1:
            errors.append(f"{model_id or index}: rank 必须是正整数")
        for field in ("agent", "harness", "reasoning_effort", "metric_name", "metric_value"):
            if field in entry and entry[field] is not None and not isinstance(entry[field], (str, int, float)):
                errors.append(f"{model_id or index}: {field} 类型无效")
    return errors


def snapshot_path(directory: Path, source_id: str, category: str, collected_at: str) -> Path:
    safe = lambda text: "".join(char if char.isalnum() or char in "-_" else "-" for char in text)
    stamp = collected_at.replace(":", "").replace("-", "").replace("Z", "")
    return directory / safe(source_id) / safe(category) / f"{stamp}.json"


def import_snapshot(args: argparse.Namespace) -> int:
    source = read_json(Path(args.input))
    entries = source.get("entries", [])
    payload = {
        "schema_version": 1,
        "source_id": args.source_id,
        "source_url": args.source_url,
        "category": args.category,
        "source_published_at": args.published_at,
        "collected_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "collection_method": "manual_import",
        "benchmark_version": args.benchmark_version,
        "entries": entries,
    }
    errors = validate_snapshot(payload)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    target = snapshot_path(Path(args.directory), args.source_id, args.category, payload["collected_at"])
    write_json(target, payload)
    print(f"已保存手工快照：{target}（{len(entries)} 个模型；不是实时接口结果）")
    return 0


def collect_design_arena(args: argparse.Namespace) -> int:
    token = os.environ.get("DESIGN_ARENA_API_KEY")
    if not token:
        print("未配置 DESIGN_ARENA_API_KEY；请从环境变量提供，或改用 import 手工快照。", file=sys.stderr)
        return 2
    request = urllib.request.Request(
        f"https://www.designarena.ai/api/v1/leaderboard/{args.arena}/{args.category}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = json.load(response)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"官方接口读取失败：{exc}", file=sys.stderr)
        return 2
    if not isinstance(raw, dict) or raw.get("success") is not True:
        print("官方响应未明确返回 success=true；未保存。", file=sys.stderr)
        return 1
    candidates = raw.get("data")
    if not isinstance(candidates, list) or not candidates:
        print("官方响应中没有可识别的榜单条目；未保存。", file=sys.stderr)
        return 1
    entries = []
    for index, item in enumerate(candidates):
        if not isinstance(item, dict):
            continue
        model_id = item.get("openRouterId") or item.get("displayName")
        if not model_id:
            continue
        entries.append({
            "model_id": str(model_id), "display_name": item.get("displayName"),
            "openRouterId": item.get("openRouterId"), "provider": item.get("provider"),
            "rank": index + 1, "rank_basis": "official_elo_descending",
            "metric_name": "elo", "metric_value": item.get("elo"),
            "win_rate": item.get("winRate"), "avg_generation_time_ms": item.get("avgGenerationTimeMs"),
        })
    meta = raw.get("meta") if isinstance(raw.get("meta"), dict) else {}
    if meta.get("arena") != args.arena or meta.get("category") != args.category:
        print("官方响应的 arena/category 与请求不一致；未保存。", file=sys.stderr)
        return 1
    payload = {
        "schema_version": 1, "source_id": "design-arena",
        "source_url": "https://docs.designarena.ai/api-reference/overview",
        "arena": args.arena, "category": args.category,
        "source_published_at": meta.get("lastUpdated"),
        "collected_at": raw.get("timestamp") or dt.datetime.now(dt.timezone.utc).isoformat(),
        "collection_method": "official_api", "entries": entries,
    }
    errors = validate_snapshot(payload)
    if errors or not entries:
        print("\n".join(errors + (["没有带模型标识的条目"] if not entries else [])), file=sys.stderr)
        return 1
    target = snapshot_path(Path(args.directory), "design-arena", args.category, payload["collected_at"])
    write_json(target, payload)
    print(f"已保存官方 API 快照：{target}（{len(entries)} 个模型）")
    return 0


def load_snapshots(directory: Path, task: str | None = None) -> list[dict]:
    snapshots = []
    if not directory.exists():
        return snapshots
    for path in directory.glob("*/*/*.json"):
        try:
            payload = read_json(path)
        except ValueError:
            continue
        if validate_snapshot(payload):
            continue
        if task and payload["category"] != task:
            continue
        snapshots.append(payload)
    latest = {}
    for payload in snapshots:
        key = (payload["source_id"], payload["category"])
        if key not in latest or payload["collected_at"] > latest[key]["collected_at"]:
            latest[key] = payload
    return sorted(latest.values(), key=lambda item: (item["source_id"], item["category"]))


def validate_config(payload: dict) -> list[str]:
    errors = []
    if payload.get("schema_version") != 1:
        errors.append("schema_version 必须为 1")
    models = payload.get("models")
    teams = payload.get("teams")
    if not isinstance(models, list) or not models:
        errors.append("models 必须是非空数组")
    if not isinstance(teams, list) or not teams:
        errors.append("teams 必须是非空数组")
    known = {model.get("key", model.get("id")) for model in models or [] if isinstance(model, dict)}
    if len(known) != len(models or []):
        errors.append("模型 key/id 必须唯一；同名模型跨 Harness 时使用独立 key")
    for model in models or []:
        for field in ("id", "harness", "cost_tier"):
            if not model.get(field):
                errors.append(f"模型缺少 {field}: {model}")
        if model.get("cost_tier") not in {"low", "medium", "high", "unknown"}:
            errors.append(f"{model.get('id')}: cost_tier 无效")
    for team in teams or []:
        if not team.get("id") or not isinstance(team.get("roles"), dict):
            errors.append("每个队伍需要 id 和 roles 对象")
            continue
        for role, assignment in team["roles"].items():
            if role not in VALID_ROLES:
                errors.append(f"{team['id']}: 未知角色 {role}")
            if not isinstance(assignment, dict) or assignment.get("model") not in known:
                errors.append(f"{team['id']}/{role}: 模型未在 models 登记")
            elif assignment.get("thinking", "high") not in VALID_EFFORTS:
                errors.append(f"{team['id']}/{role}: thinking 无效")
    return errors


def resolve_team_config(path: Path | None = None) -> tuple[Path, bool]:
    local = ROOT / "references" / "habits" / "teams.local.json"
    if path is not None:
        return path, path != local
    if local.exists():
        return local, False
    return ROOT / "references" / "teams.example.json", True


def recommend(args: argparse.Namespace) -> int:
    config_path, example = resolve_team_config(Path(args.config) if args.config else None)
    config = read_json(config_path)
    errors = validate_config(config)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    models = {model.get("key", model["id"]): model for model in config["models"]}
    allowed = set(args.models or models)
    unknown = allowed - set(models)
    if unknown:
        print(f"可用模型未登记：{', '.join(sorted(unknown))}", file=sys.stderr)
        return 1
    snapshots = load_snapshots(Path(args.snapshots), args.task)
    scores: dict[str, int] = {}
    per_source = []
    for snapshot in snapshots:
        source_scores = {}
        for entry in snapshot["entries"]:
            matching_keys = [key for key, model in models.items() if entry["model_id"] == model["id"]]
            alias = entry.get("openRouterId")
            matching_keys.extend(key for key, model in models.items() if alias == model["id"])
            for key in matching_keys:
                if key in allowed:
                    source_scores[key] = max(0, 101 - entry["rank"])
        per_source.append({
            "source_id": snapshot["source_id"], "category": snapshot["category"],
            "collected_at": snapshot["collected_at"], "collection_method": snapshot["collection_method"],
            "scores": source_scores,
        })
        for model_id, value in source_scores.items():
            scores[model_id] = max(scores.get(model_id, 0), value)
    preferences = config.get("task_roles", {}).get(args.task, {})
    candidates = []
    for team in config["teams"]:
        if args.budget and team.get("budget") != args.budget:
            continue
        roles = {}
        required = preferences.get("required", ["executor"])
        selected_roles = required + [role for role in team["roles"] if role not in required and role in preferences.get("optional", [])]
        for role in selected_roles:
            assignment = dict(team["roles"].get(role, {}))
            if assignment.get("model") not in allowed:
                if role in required:
                    roles = {}
                    break
                continue
            assignment["harness"] = models[assignment["model"]]["harness"]
            assignment["model_id"] = models[assignment["model"]]["id"]
            roles[role] = assignment
        if not roles:
            continue
        evidence_score = sum(scores.get(item["model"], 0) for item in roles.values())
        preference_score = sum(10 for item in roles.values() if item["model"] in (args.prefer or []))
        candidates.append({
            "team_id": team["id"], "status": team.get("status", "standby"), "roles": roles,
            "evidence_score": evidence_score,
            "evidence_score_note": "每个独立来源独立计分；此处仅取各来源的最高值，不跨榜相加或平均",
            "preference_score": preference_score,
            "combined_score": evidence_score + preference_score,
        })
    if not candidates:
        print("没有满足任务、预算和可用模型约束的队伍；请调整条件，不自动换成未提供模型。", file=sys.stderr)
        return 1
    default_teams = [team for team in candidates if team.get("status") == "default"]
    if default_teams:
        candidates = default_teams
    candidates.sort(key=lambda item: (-item["combined_score"], item["team_id"]))
    unknown_preferences = sorted(set(args.prefer or []) - set(models))
    warning = "榜单只覆盖对应任务，不等于代码质量、实际费用或本机可用性的证明；派遣前仍需确认。"
    if not snapshots:
        warning = "当前无同分类榜单证据；推荐只基于队伍配置、用户偏好与约束，排序不代表实测优劣。" + warning
    if unknown_preferences:
        warning += " 未登记偏好未加分：" + ", ".join(unknown_preferences)
    if example:
        warning = "当前使用示例队伍，不是用户已确认的搭配；请先构建 teams.local.json。" + warning
    result = {
        "task": args.task, "budget": args.budget or "any",
        "config_path": str(config_path), "example_config": example,
        "recommendation": candidates[0], "alternatives": candidates[1:3],
        "evidence": per_source,
        "warning": warning,
        "evidence_status": "same_category_snapshots" if snapshots else "no_same_category_snapshots",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def init_project(args: argparse.Namespace) -> int:
    root = Path(args.project).resolve() / "work" / "progress"
    if root.exists() and any(root.iterdir()):
        print(f"项目进度目录已有内容，未覆盖：{root}", file=sys.stderr)
        return 2
    root.mkdir(parents=True, exist_ok=True)
    files = {
        "plan.md": "# 项目计划\n\n## 目标与验收\n\n## 范围与非目标\n\n## 阶段与风险\n",
        "tasks.md": "# 实施任务\n\n| 任务 | 角色 | 模型 / Harness | 状态 | 写入归属 | 验证 |\n| --- | --- | --- | --- | --- | --- |\n",
        "progress.md": "# 当前进度\n\n## 当前阶段\n\n## 各 Agent 状态\n\n## 阻塞与下一步\n",
        "decisions.md": "# 决策记录\n\n| 日期 | 用户补充或决策 | 原因 | 影响 |\n| --- | --- | --- | --- |\n",
        "reviews.md": "# 切片与集成审查\n\n| 切片 | 审查范围 | 证据 | 问题 | 结果 |\n| --- | --- | --- | --- | --- |\n",
    }
    for name, content in files.items():
        (root / name).write_text(content, encoding="utf-8")
    print(f"已创建项目进度档案：{root}（{len(files)} 个模板）")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    collect = commands.add_parser("collect-design-arena", help="通过官方 API 采集，需要环境变量中的密钥")
    collect.add_argument("--arena", default="models")
    collect.add_argument("--category", required=True)
    collect.add_argument("--directory", default=str(ROOT / "data" / "rankings"))
    collect.set_defaults(func=collect_design_arena)
    importer = commands.add_parser("import", help="导入带 entries 数组的手工 JSON 快照")
    for name in ("input", "source-id", "source-url", "category"):
        importer.add_argument(f"--{name}", required=True)
    importer.add_argument("--published-at")
    importer.add_argument("--benchmark-version")
    importer.add_argument("--directory", default=str(ROOT / "data" / "rankings"))
    importer.set_defaults(func=import_snapshot)
    recommender = commands.add_parser("recommend", help="按任务、可用模型和预算推荐")
    recommender.add_argument("--config", help="显式配置路径；默认优先 references/habits/teams.local.json，缺失才用示例")
    recommender.add_argument("--snapshots", default=str(ROOT / "data" / "rankings"))
    recommender.add_argument("--task", required=True)
    recommender.add_argument("--models", nargs="*")
    recommender.add_argument("--budget", choices=("low", "balanced", "high"))
    recommender.add_argument("--prefer", nargs="*", help="用户偏好模型，仅在可用模型内加分")
    recommender.set_defaults(func=recommend)
    project = commands.add_parser("init-project", help="在项目 work/progress 创建不覆盖的档案模板")
    project.add_argument("project")
    project.set_defaults(func=init_project)
    args = parser.parse_args()
    try:
        return args.func(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
