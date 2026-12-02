#!/usr/bin/env python3
"""Validate a wf-agent-team handoff before starting a new child Thread."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED = (
    "任务目标",
    "Git 状态",
    "改动文件",
    "测试证据",
    "后台进程",
    "未解决事项",
    "禁止项",
)
PLACEHOLDER = re.compile(r"<[^>\n]{1,120}>|TODO")
SECRET_PATTERNS = (
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("sk-key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("bearer", re.compile(r"(?i)\bAuthorization\s*:\s*Bearer\s+[A-Za-z0-9._~+/=-]{20,}")),
    ("secret-assignment", re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|password|secret)"
        r"\s*[:=]\s*[\"']?[A-Za-z0-9._~+/=-]{16,}"
    )),
    ("wrapped-payload", re.compile(r"gAAAAAB[A-Za-z0-9_-]{20,}")),
)


def validate(path: Path, max_chars: int) -> dict:
    problems = []
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        return {"ok": False, "path": str(path), "problems": [f"读取失败: {exc}"]}

    chars = len(text)
    if chars > max_chars:
        problems.append(f"交接过长：{chars} 字符，上限 {max_chars}")
    if not re.search(r"(?m)^#\s*接力交接[：:]\s*\S", text):
        problems.append("缺少标题：# 接力交接：<任务>")
    bodies = {}
    for label in REQUIRED:
        match = re.search(
            rf"(?ms)^#{{1,6}}\s*{re.escape(label)}\s*\n(.*?)(?=^#{{1,6}}\s|\Z)",
            text,
        )
        if not match:
            problems.append(f"缺少小节：{label}")
            continue
        body = match.group(1).strip()
        bodies[label] = body
        if not body:
            problems.append(f"小节为空：{label}")
    git_state = bodies.get("Git 状态", "")
    for field in ("工作树", "分支", "HEAD", "工作区"):
        if git_state and field not in git_state:
            problems.append(f"Git 状态缺少：{field}")
    evidence = bodies.get("测试证据", "")
    if evidence and "退出码" not in evidence and "未验证" not in evidence:
        problems.append("测试证据缺少退出码或“未验证”说明")
    if PLACEHOLDER.search(text):
        problems.append("仍有未填写的占位符或 TODO")
    for name, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            problems.append(f"疑似包含敏感内容：{name}")
    return {
        "ok": not problems,
        "path": str(path),
        "chars": chars,
        "sections": list(REQUIRED),
        "problems": problems,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("--max-chars", type=int, default=8000)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = validate(args.handoff, max(1000, args.max_chars))
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    elif result["ok"]:
        print(f"OK handoff {result['chars']} chars")
        print(f"结论：通过（退出码 0：交接完整，{result['chars']} 字符）")
    else:
        print("FAIL " + "；".join(result["problems"]))
        print("结论：命中（退出码 1：交接缺项或超长）")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
