#!/usr/bin/env python3
"""Maintain and serve one user-readable, auto-refreshing agent dashboard."""

from __future__ import annotations

import argparse
import datetime as dt
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import tempfile

ROOT = Path(__file__).resolve().parent.parent
STATUSES = {"queued", "running", "review", "waiting", "blocked", "done"}
PHASES = {"discovery", "working", "checking", "delivered", "attention"}
INTERNAL_TITLE = re.compile(r"^(走查|复核|实施|调研|规划|执行|审查|设计|探索)\s*[-－—:：·]")


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("看板内容必须是对象")
    return value


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, prefix=path.name + ".", suffix=".tmp", delete=False) as handle:
        temporary = Path(handle.name)
        try:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
    os.replace(temporary, path)


def validate_dashboard(payload: dict) -> list[str]:
    errors = []
    if payload.get("schema_version") != 1:
        errors.append("schema_version 必须为 1")
    if not isinstance(payload.get("project"), str) or not payload["project"].strip():
        errors.append("project 必须是非空、用户可读的任务名称")
    if payload.get("phase") not in PHASES:
        errors.append(f"phase 必须是：{', '.join(sorted(PHASES))}")
    agents = payload.get("agents")
    if not isinstance(agents, list):
        errors.append("agents 必须是数组")
        return errors
    identifiers = set()
    for index, agent in enumerate(agents):
        if not isinstance(agent, dict):
            errors.append(f"agents[{index}] 必须是对象")
            continue
        identifier = agent.get("id")
        task = agent.get("task")
        if not isinstance(identifier, str) or not identifier.strip():
            errors.append(f"agents[{index}] 缺少 id")
        elif identifier in identifiers:
            errors.append(f"重复任务 id：{identifier}")
        identifiers.add(identifier)
        if not isinstance(task, str) or not task.strip():
            errors.append(f"agents[{index}] 缺少用户可读 task")
        elif INTERNAL_TITLE.match(task):
            errors.append(f"任务标题不能以内部阶段词开头：{task}")
        if agent.get("status") not in STATUSES:
            errors.append(f"agents[{index}] 状态无效：{agent.get('status')}")
        for field in ("doing", "needs_user"):
            if not isinstance(agent.get(field, ""), str):
                errors.append(f"agents[{index}] 的 {field} 必须是字符串")
    for field in ("summary", "user_action"):
        if not isinstance(payload.get(field, ""), str):
            errors.append(f"{field} 必须是字符串")
    return errors


def state_path(project: Path) -> Path:
    return project.resolve() / "work" / "progress" / "dashboard.json"


def load_dashboard(project: Path) -> dict:
    payload = read_json(state_path(project))
    errors = validate_dashboard(payload)
    if errors:
        raise ValueError("；".join(errors))
    return payload


def save_dashboard(project: Path, payload: dict) -> None:
    payload["updated_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    errors = validate_dashboard(payload)
    if errors:
        raise ValueError("；".join(errors))
    write_json(state_path(project), payload)


def init_dashboard(args: argparse.Namespace) -> int:
    path = state_path(Path(args.project))
    if path.exists():
        raise ValueError(f"看板已存在，未覆盖：{path}")
    save_dashboard(Path(args.project), {
        "schema_version": 1,
        "project": args.name,
        "phase": "discovery",
        "summary": "正在弄清楚要做什么，以及怎样算做好。",
        "user_action": "",
        "agents": [],
    })
    print(path)
    return 0


def update_dashboard(args: argparse.Namespace) -> int:
    project = Path(args.project)
    payload = load_dashboard(project)
    if args.agent:
        for agent in payload["agents"]:
            if agent["id"] == args.agent:
                break
        else:
            if not args.task:
                raise ValueError("新任务必须提供 --task，用用户能看懂的话描述要办好什么事")
            agent = {"id": args.agent, "task": args.task, "status": "queued", "doing": "等待开始。", "needs_user": ""}
            payload["agents"].append(agent)
        for field in ("task", "status", "doing", "needs_user"):
            value = getattr(args, field)
            if value is not None:
                agent[field] = value
    else:
        if any(value is not None for value in (args.task, args.status, args.doing, args.needs_user)):
            raise ValueError("更新单项任务时必须提供 --agent")
    for field in ("name", "phase", "summary", "user_action"):
        value = getattr(args, field)
        if value is not None:
            payload["project" if field == "name" else field] = value
    save_dashboard(project, payload)
    print(f"已更新看板：{state_path(project)}")
    return 0


def serve_dashboard(args: argparse.Namespace) -> int:
    project = Path(args.project)
    load_dashboard(project)
    page = (ROOT / "assets" / "agent-dashboard.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/api/state":
                try:
                    body = json.dumps(load_dashboard(project), ensure_ascii=False).encode("utf-8")
                except (OSError, ValueError):
                    self.send_error(500, "Dashboard state is unavailable")
                    return
                content_type = "application/json; charset=utf-8"
            elif self.path == "/":
                body = page
                content_type = "text/html; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    host, port = server.server_address
    print(f"任务看板：http://{host}:{port}/（仅监听本机；按 Ctrl+C 停止）", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    initializer = commands.add_parser("init", help="创建一张项目看板，不覆盖已有状态")
    initializer.add_argument("--project", required=True)
    initializer.add_argument("--name", required=True, help="面向用户的项目或本批目标")
    initializer.set_defaults(func=init_dashboard)
    updater = commands.add_parser("update", help="只在真实状态变化时更新看板，不发聊天消息")
    updater.add_argument("--project", required=True)
    updater.add_argument("--name")
    updater.add_argument("--phase", choices=sorted(PHASES))
    updater.add_argument("--summary")
    updater.add_argument("--user-action")
    updater.add_argument("--agent", help="稳定任务 ID，不是显示名称")
    updater.add_argument("--task", help="用户可读任务名；不写阶段、角色或技术配置")
    updater.add_argument("--status", choices=sorted(STATUSES))
    updater.add_argument("--doing")
    updater.add_argument("--needs-user")
    updater.set_defaults(func=update_dashboard)
    server = commands.add_parser("serve", help="在本机提供固定看板；用 Codex 浏览器面板打开返回地址")
    server.add_argument("--project", required=True)
    server.add_argument("--host", default="127.0.0.1")
    server.add_argument("--port", type=int, default=0)
    server.set_defaults(func=serve_dashboard)
    args = parser.parse_args()
    try:
        return args.func(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
