#!/usr/bin/env python3
"""Check or repair Kimi Code's direct Magpie search MCP entry.

Kimi Code 2.6.0 through 2.7.3 pin the request tool baseline before MCP
discovery finishes (MoonshotAI/kimi-code #4904, #5294).  The fix is in
2.8.0 canary and later (#5240).  A direct stdio `magpie-search` entry also
avoids the hub's nested `find_tools`/`call_tool` arguments path.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional


SEARCH_NAME = "magpie-search"
SEARCH_ARGS = ["mcp", "search"]
MIN_VERSION = (2, 8, 0)
VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def parse_version(text: str) -> Optional[tuple[int, int, int]]:
    match = VERSION_RE.search(text or "")
    if not match:
        return None
    return tuple(int(part) for part in match.groups())


def kimi_home() -> Path:
    configured = os.environ.get("KIMI_CODE_HOME")
    return Path(configured).expanduser() if configured else Path.home() / ".kimi-code"


def find_kimi_bin(home: Path, override: Optional[str]) -> Optional[Path]:
    candidates = []
    if override:
        candidates.append(Path(override).expanduser())
    candidates.append(home / "bin" / ("kimi.exe" if os.name == "nt" else "kimi"))
    which = shutil.which("kimi")
    if which:
        candidates.append(Path(which))
    for candidate in candidates:
        if candidate and candidate.exists():
            return candidate
    return None


def find_magpie(override: Optional[str]) -> Optional[Path]:
    candidates = []
    if override:
        candidates.append(Path(override).expanduser())
    configured = os.environ.get("MAGPIE_EXE")
    if configured:
        candidates.append(Path(configured).expanduser())
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        candidates.append(Path(os.environ["LOCALAPPDATA"]) / "Programs" / "magpie" / "magpie.exe")
    which = shutil.which("magpie")
    if which:
        candidates.append(Path(which))
    for candidate in candidates:
        if candidate and candidate.exists():
            return candidate
    return None


def user_env(name: str) -> Optional[str]:
    value = os.environ.get(name)
    if value:
        return value
    if os.name != "nt":
        return None
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _ = winreg.QueryValueEx(key, name)
            return str(value) if value else None
    except OSError:
        return None


def read_mcp(path: Path) -> dict:
    with path.open("r", encoding="utf-8-sig") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("mcp.json 必须是 JSON 对象")
    servers = data.get("mcpServers")
    if not isinstance(servers, dict):
        data["mcpServers"] = {}
    return data


def search_entry_status(servers: dict) -> str:
    entry = servers.get(SEARCH_NAME)
    if not isinstance(entry, dict):
        return "missing"
    command = str(entry.get("command", "")).lower()
    args = entry.get("args")
    args_ok = isinstance(args, list) and [str(arg).lower() for arg in args] == SEARCH_ARGS
    if command.endswith(("magpie.exe", "magpie")) and args_ok:
        return "present"
    return "mismatch"


def write_mcp(path: Path, data: dict) -> Path:
    backup = path.with_name(path.name + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
    if path.exists():
        shutil.copy2(path, backup)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    os.replace(temporary, path)
    return backup


def ensure_entry(path: Path, magpie: Path) -> tuple[str, Optional[Path]]:
    data = read_mcp(path) if path.exists() else {"mcpServers": {}}
    servers = data.setdefault("mcpServers", {})
    status = search_entry_status(servers)
    if status == "present":
        return status, None
    servers[SEARCH_NAME] = {
        "command": str(magpie),
        "args": list(SEARCH_ARGS),
    }
    backup = write_mcp(path, data)
    return "added" if status == "missing" else "replaced", backup


def kimi_version(binary: Optional[Path]) -> tuple[Optional[tuple[int, int, int]], str]:
    if binary is None:
        return None, ""
    try:
        completed = subprocess.run(
            [str(binary), "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    output = (completed.stdout or "") + (completed.stderr or "")
    return parse_version(output), output.strip()[-300:]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check only (the default)")
    parser.add_argument("--apply", action="store_true", help="write the direct search entry if missing")
    parser.add_argument("--json", action="store_true", help="print a machine-readable result")
    parser.add_argument("--kimi-home", type=Path, default=None, help="Kimi Code home (default: KIMI_CODE_HOME or ~/.kimi-code)")
    parser.add_argument("--kimi-bin", default=None, help="path to the kimi executable")
    parser.add_argument("--magpie-exe", default=None, help="path to magpie.exe")
    args = parser.parse_args()

    home = (args.kimi_home or kimi_home()).expanduser()
    mcp_path = home / "mcp.json"
    binary = find_kimi_bin(home, args.kimi_bin)
    version, version_text = kimi_version(binary)
    version_ok = version is not None and version >= MIN_VERSION
    channel = user_env("KIMI_CODE_UPDATE_CHANNEL")
    magpie = find_magpie(args.magpie_exe)

    result: dict[str, object] = {
        "ok": False,
        "kimi_home": str(home),
        "kimi_bin": str(binary) if binary else None,
        "kimi_version": version_text or None,
        "version_ok": version_ok,
        "update_channel": channel,
        "mcp_path": str(mcp_path),
        "entry": "missing",
    }
    problems = []

    if not version_ok:
        problems.append("Kimi Code 低于 2.8.0；先升级到含 #5240 的版本")
    if not mcp_path.exists():
        problems.append("缺少 Kimi Code mcp.json")
    else:
        try:
            data = read_mcp(mcp_path)
            servers = data.get("mcpServers", {})
            result["entry"] = search_entry_status(servers)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            problems.append(f"mcp.json 不可读: {exc}")

    if args.apply and mcp_path.exists() and result["entry"] in ("missing", "mismatch"):
        if magpie is None:
            problems.append("找不到 magpie.exe，无法修复")
        else:
            action, backup = ensure_entry(mcp_path, magpie)
            result["entry"] = "present"
            result["action"] = action
            result["backup"] = str(backup) if backup else None
    elif result["entry"] != "present":
        problems.append("缺少直连 magpie-search 条目")

    result["ok"] = version_ok and result["entry"] == "present"
    if problems:
        result["problems"] = problems

    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    elif result["ok"]:
        print(f"OK kimi-mcp: Kimi {version_text or '未知版本'}；{mcp_path} -> {SEARCH_NAME}")
    else:
        print("FAIL kimi-mcp: " + "；".join(problems or ["未知原因"]))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
