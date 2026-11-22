#!/usr/bin/env python3
"""Check or restore the reasoning efforts erased by Magpie role saves."""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path

from preflight import ROLE_EFFORTS, codexhome


KEY = "model_reasoning_effort"
EXISTING_LINE = re.compile(r"(?m)^\s*" + KEY + r"\s*=\s*(['\"])(.*?)\1\s*$")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, default=codexhome() / "agents")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    failures = []
    for role, expected in ROLE_EFFORTS.items():
        path = args.dir / f"{role}.toml"
        try:
            text = path.read_text(encoding="utf-8-sig")
            data = tomllib.loads(text)
        except (OSError, tomllib.TOMLDecodeError) as exc:
            failures.append(f"{role}: {exc}")
            continue
        current = data.get(KEY)
        if current == expected:
            continue
        if not args.apply:
            failures.append(f"{role}: 思考档 {current or '缺失'}，应为 {expected}")
            continue
        replacement = f'{KEY} = "{expected}"'
        if EXISTING_LINE.search(text):
            updated = EXISTING_LINE.sub(replacement, text, count=1)
        else:
            lines = text.splitlines(keepends=True)
            model_index = next((index for index, line in enumerate(lines) if line.lstrip().startswith("model =") or line.lstrip().startswith("model=")), None)
            insert_at = model_index + 1 if model_index is not None else 1
            lines.insert(insert_at, replacement + ("\r\n" if "\r\n" in text else "\n"))
            updated = "".join(lines)
        path.write_text(updated, encoding="utf-8", newline="")
        if tomllib.loads(path.read_text(encoding="utf-8-sig")).get(KEY) != expected:
            failures.append(f"{role}: 写入后校验失败")
    if failures:
        print("FAIL " + "；".join(failures))
        return 1
    print("OK 五个 wf 角色的思考档均符合配置")
    return 0


if __name__ == "__main__":
    sys.exit(main())
