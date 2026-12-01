#!/usr/bin/env python3
"""Antigravity lifecycle hook for automatic README validation.

Subcommands:
  track  PostToolUse handler: records README paths touched in tool arguments.
  stop   Stop handler: validates recorded READMEs and requests continuation on errors.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

README_NAME_RE = re.compile(r"^README.*\.md$", re.IGNORECASE)
MAX_REPORTED_ERRORS = 20


def _state_file(conversation_id: str) -> Path:
    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", conversation_id) or "default"
    plugin_data = os.environ.get("PLUGIN_DATA")
    base = Path(plugin_data) / "state" if plugin_data else Path(tempfile.gettempdir()) / "readme-craft"
    return base / f"{safe_id}.json"


def _extract_readme_paths(obj: object) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()

    def _walk(node: object) -> None:
        if isinstance(node, str):
            p = Path(node)
            if p.is_absolute() and README_NAME_RE.match(p.name) and node not in seen:
                seen.add(node)
                found.append(node)
        elif isinstance(node, dict):
            for val in node.values():
                _walk(val)
        elif isinstance(node, list):
            for item in node:
                _walk(item)

    _walk(obj)
    return found


def _load_state(path: Path) -> list[str]:
    if not path.is_file():
        return []
    data: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        return []
    return [item for item in data if isinstance(item, str)]


def _save_state(path: Path, paths: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(paths), encoding="utf-8")


def _purge_state(path: Path) -> None:
    if path.is_file():
        path.unlink()


def handle_track(payload: dict[str, Any]) -> dict[str, Any]:
    """Record any README paths referenced in toolCall.args for this conversation."""
    if payload.get("error"):
        return {}
    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return {}
    paths = _extract_readme_paths(tool_call.get("args"))
    if not paths:
        return {}
    conversation_id = str(payload.get("conversationId") or "default")
    state_path = _state_file(conversation_id)
    existing = _load_state(state_path)
    merged = list(dict.fromkeys([*existing, *paths]))
    _save_state(state_path, merged)
    return {}


def _import_validator() -> Any:
    scripts_dir = Path(__file__).resolve().parent.parent / "skills" / "readme-writer" / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import validate_readme

    return validate_readme


def handle_stop(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate tracked READMEs when a turn finishes normally."""
    conversation_id = str(payload.get("conversationId") or "default")
    state_path = _state_file(conversation_id)
    if payload.get("continuationActive"):
        _purge_state(state_path)
        return {}
    if payload.get("terminationReason") != "NO_TOOL_CALL":
        return {}
    tracked = _load_state(state_path)
    _purge_state(state_path)
    if not tracked:
        return {}

    vr = _import_validator()
    raw_workspaces = payload.get("workspacePaths", [])
    workspaces = [Path(w).resolve() for w in raw_workspaces if isinstance(w, str)]
    error_lines: list[str] = []
    for raw_path in tracked:
        readme_path = Path(raw_path)
        if not readme_path.is_file():
            continue
        root = readme_path.resolve().parent
        link_root = next((ws for ws in workspaces if root.is_relative_to(ws)), root)
        findings = vr.validate(readme_path, root, link_root=link_root)
        for finding in findings:
            if finding.severity == "error":
                error_lines.append(f"- {readme_path.name}:{finding.line}: [{finding.code}] {finding.message}")

    if not error_lines:
        return {}
    displayed = error_lines[:MAX_REPORTED_ERRORS]
    if len(error_lines) > MAX_REPORTED_ERRORS:
        displayed.append(f"... and {len(error_lines) - MAX_REPORTED_ERRORS} more error(s).")
    reason = "README validation failed:\n" + "\n".join(displayed) + "\nFix these errors before finishing."
    return {"decision": "continue", "reason": reason}


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    mode = args[0] if args else ""
    raw_input = sys.stdin.read().strip()
    payload: dict[str, Any] = json.loads(raw_input) if raw_input else {}
    if mode == "track":
        try:
            result = handle_track(payload)
        except Exception as exc:
            print(f"readme_guard track error: {exc}", file=sys.stderr)
            result = {}
        print(json.dumps(result))
        return 0
    if mode == "stop":
        try:
            result = handle_stop(payload)
        except Exception as exc:
            result = {"decision": "continue", "reason": f"readme-craft hook failed: {exc}"}
        print(json.dumps(result))
        return 0
    print(f"Usage: {Path(__file__).name} [track|stop]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
