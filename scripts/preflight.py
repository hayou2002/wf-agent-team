#!/usr/bin/env python3
"""Return compact readiness checks for wf-agent-team backends."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path


ROLE_MODELS = {
    "wf-explorer": "deepseek-v4.1-flash",
    "wf-executor": "deepseek-v4.1-flash",
    "wf-designer": "kimi-k3",
    "wf-reviewer": "glm-5.3",
    "wf-advisor": "glm-5.3",
}
ROLE_EFFORTS = {
    "wf-explorer": "low",
    "wf-executor": "high",
    "wf-designer": "high",
    "wf-reviewer": "high",
    "wf-advisor": "high",
}
ROLE_EXACT_MODELS = {
    ("workbuddy", "wf-designer"): "custom-local:Kimi K3",
    ("workbuddy", "wf-advisor"): "custom-local:Kimi K3",
}


def model_matches(actual: object, keyword: str) -> bool:
    if not isinstance(actual, str):
        return False
    return actual.rstrip("/").rsplit("/", 1)[-1] == keyword


def compact_text(payload: object) -> str:
    if isinstance(payload, dict):
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return str(payload)


def codexhome() -> Path:
    return Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))


def magpie_home() -> Path:
    return Path(os.environ.get("MAGPIE_HOME", Path.home() / ".config" / "magpie"))


def run_codexhost(arguments: list[str], timeout: int) -> tuple[int, object]:
    command = os.environ.get("CODEXHOST_CLI_PATH") or "codexhost"
    try:
        completed = subprocess.run(
            [command, *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)
    output = completed.stdout.strip() or completed.stderr.strip()
    if completed.returncode:
        return completed.returncode, output[-500:]
    try:
        return 0, json.loads(output)
    except json.JSONDecodeError:
        return 0, output


def check_codexhost(timeout: int, roles: list[str]) -> dict[str, object]:
    code, host = run_codexhost(["host", "info", "--format", "compact"], timeout)
    if code:
        return {"ok": False, "backend": "codexhost", "reason": "Host 未运行或无法连接", "detail": host}

    result: dict[str, object] = {"ok": True, "backend": "codexhost", "host": "connected"}
    harness_by_role = {
        "wf-explorer": "pi",
        "wf-executor": "pi",
        "wf-designer": "workbuddy",
        "wf-reviewer": "pi",
        "wf-advisor": "workbuddy",
    }
    inspections = {}
    for harness in sorted(set(harness_by_role.values())):
        code, payload = run_codexhost(["harness", "inspect", harness, "--format", "json"], timeout)
        inspections[harness] = (code, payload)
    selections = []
    for role in roles:
        harness = harness_by_role[role]
        code, payload = inspections[harness]
        inspection = payload.get("inspection", {}) if isinstance(payload, dict) else {}
        catalog = inspection.get("catalog", {}) if isinstance(inspection, dict) else {}
        models = catalog.get("models", []) if isinstance(catalog, dict) else []
        keyword = ROLE_MODELS[role]
        effort = ROLE_EFFORTS[role]
        matches = []
        if code == 0 and inspection.get("status") == "ready":
            for model in models:
                model_id = model.get("ref", {}).get("id")
                exact_model = ROLE_EXACT_MODELS.get((harness, role))
                model_ok = model_id == exact_model if exact_model else model_matches(model_id, keyword)
                thinking_options = model.get("supportedThinkingOptionIds", [])
                thinking_ok = not thinking_options or effort in thinking_options
                if model_ok and thinking_ok:
                    matches.append(model_id)
        selected = sorted(set(matches), key=lambda value: (value.count("/"), len(value), value))
        choice = selected[0] if selected else None
        selections.append({"role": role, "harness": harness, "model": choice, "thinking": effort})
        if not choice:
            result["ok"] = False
    result["roles"] = selections
    if not result["ok"]:
        result["reason"] = "目标 Harness、模型或思考档未就绪"
    return result


def read_toml(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def check_magpie(roles: list[str]) -> dict[str, object]:
    settings_path = magpie_home() / "settings.json"
    config_path = codexhome() / "config.toml"
    problems = []
    try:
        settings = json.loads(settings_path.read_text(encoding="utf-8-sig"))
        if settings.get("codexAgentsV1") is not True:
            problems.append("Magpie codexAgentsV1 未开启")
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"Magpie 设置不可读: {exc}")
    try:
        config = tomllib.loads(read_toml(config_path))
        if config.get("features", {}).get("multi_agent_v2") is not False:
            problems.append("Codex multi_agent_v2 未关闭")
    except (OSError, tomllib.TOMLDecodeError) as exc:
        problems.append(f"Codex 配置不可读: {exc}")

    selections = []
    for role in roles:
        path = codexhome() / "agents" / f"{role}.toml"
        try:
            role_data = tomllib.loads(read_toml(path))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            problems.append(f"{role} 角色不可读: {exc}")
            continue
        keyword = ROLE_MODELS[role]
        effort = ROLE_EFFORTS[role]
        model = role_data.get("model")
        actual_effort = role_data.get("model_reasoning_effort")
        model_ok = model_matches(model, keyword)
        effort_ok = actual_effort == effort
        if not model_ok:
            problems.append(f"{role} 模型应包含完整末段 {keyword}")
        if not effort_ok:
            problems.append(f"{role} 思考档应为 {effort}")
        instructions = str(role_data.get("developer_instructions", ""))
        if not re.search(r"不.{0,4}(派|创建|使用).{0,5}子\s*Agent|Do not spawn subagents", instructions, re.I):
            problems.append(f"{role} 缺少禁止继续派人的约束")
        selections.append({
            "role": role,
            "model": model if model_ok else None,
            "thinking": actual_effort if effort_ok else None,
        })

    result: dict[str, object] = {
        "ok": not problems,
        "backend": "magpie",
        "v1": not any("V1" in problem or "multi_agent_v2" in problem for problem in problems),
        "roles": selections,
    }
    if problems:
        result["reason"] = "；".join(problems)
    else:
        result["note"] = "静态配置通过；新会话与实际运行参数仍需派遣后验证"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", choices=["codexhost", "magpie"])
    parser.add_argument("--role", action="append", choices=list(ROLE_MODELS), dest="roles")
    parser.add_argument("--timeout", type=int, default=15)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    roles = args.roles or list(ROLE_MODELS)
    if args.backend == "codexhost":
        result = check_codexhost(max(1, args.timeout), roles)
    else:
        result = check_magpie(roles)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    elif result["ok"]:
        role_text = "；".join(
            f"{item['role']}={item.get('model')}/{item.get('thinking')}"
            for item in result.get("roles", [])
        )
        print(f"OK {args.backend} {role_text}".rstrip())
        print(f"结论：通过（退出码 0：{args.backend} 角色与模型就绪）")
    else:
        print(f"FAIL {args.backend}: {result.get('reason', '未知原因')}")
        print(f"结论：命中（退出码 1：{args.backend} 未就绪）")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
