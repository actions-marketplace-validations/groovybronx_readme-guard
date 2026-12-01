#!/usr/bin/env python3
"""Validate a README against the repository it documents.

Checks relative links/images, anchors, cited commands (compared with real
manifests, never executed), leftover placeholders and minimal sections.
External URLs are listed but never fetched.

Exit codes: 0 no errors, 1 errors found, 2 usage or I/O error.
"""

from __future__ import annotations

import argparse
import dataclasses
import importlib
import json
import re
import shlex
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal
from urllib.parse import unquote

tomllib: Any
try:
    tomllib = importlib.import_module("tomllib")
except ModuleNotFoundError:  # Python < 3.11
    tomllib = None

Severity = Literal["error", "warning", "info"]

SHELL_LANGS: frozenset[str] = frozenset({"bash", "sh", "shell", "zsh", "console"})
TREE_LANGS: frozenset[str] = frozenset({"", "text", "plaintext", "tree"})
NODE_RUNNERS: frozenset[str] = frozenset({"npm", "pnpm", "yarn", "bun"})
PYTHON_RUNNERS: frozenset[str] = frozenset({"uv", "poetry"})
INLINE_RUNNERS: frozenset[str] = frozenset({"npm", "pnpm", "yarn", "bun", "make", "cargo", "just", "task", "deno"})
# These runners fall back to executables in node_modules/.bin when no script matches.
BIN_FALLBACK_RUNNERS: frozenset[str] = frozenset({"bun", "yarn"})
# Python 3.9 fallback list of top-level stdlib module names (3.10+ uses sys.stdlib_module_names).
_PY39_STDLIB_MODULES: frozenset[str] = frozenset(
    {
        "abc",
        "argparse",
        "array",
        "ast",
        "asyncio",
        "atexit",
        "base64",
        "binascii",
        "bisect",
        "builtins",
        "bz2",
        "calendar",
        "cgi",
        "cmath",
        "cmd",
        "code",
        "codecs",
        "collections",
        "compileall",
        "concurrent",
        "configparser",
        "contextlib",
        "copy",
        "copyreg",
        "cProfile",
        "csv",
        "ctypes",
        "curses",
        "dataclasses",
        "datetime",
        "dbm",
        "decimal",
        "difflib",
        "dis",
        "doctest",
        "email",
        "encodings",
        "ensurepip",
        "enum",
        "errno",
        "faulthandler",
        "fcntl",
        "filecmp",
        "fileinput",
        "fnmatch",
        "fractions",
        "ftplib",
        "functools",
        "gc",
        "getopt",
        "getpass",
        "gettext",
        "glob",
        "gzip",
        "hashlib",
        "heapq",
        "hmac",
        "html",
        "http",
        "imaplib",
        "importlib",
        "inspect",
        "io",
        "ipaddress",
        "itertools",
        "json",
        "keyword",
        "linecache",
        "locale",
        "logging",
        "lzma",
        "mailbox",
        "marshal",
        "math",
        "mimetypes",
        "mmap",
        "multiprocessing",
        "netrc",
        "numbers",
        "operator",
        "os",
        "pathlib",
        "pdb",
        "pickle",
        "pip",
        "pkgutil",
        "platform",
        "plistlib",
        "poplib",
        "posixpath",
        "pprint",
        "profile",
        "py_compile",
        "pydoc",
        "queue",
        "quopri",
        "random",
        "re",
        "readline",
        "reprlib",
        "rlcompleter",
        "runpy",
        "sched",
        "secrets",
        "select",
        "selectors",
        "shelve",
        "shlex",
        "shutil",
        "signal",
        "site",
        "smtplib",
        "socket",
        "socketserver",
        "sqlite3",
        "ssl",
        "stat",
        "statistics",
        "string",
        "stringprep",
        "struct",
        "subprocess",
        "sys",
        "sysconfig",
        "tarfile",
        "tempfile",
        "textwrap",
        "threading",
        "time",
        "timeit",
        "tkinter",
        "trace",
        "traceback",
        "types",
        "typing",
        "unicodedata",
        "unittest",
        "urllib",
        "uuid",
        "venv",
        "warnings",
        "wave",
        "weakref",
        "webbrowser",
        "wsgiref",
        "xml",
        "xmlrpc",
        "zipapp",
        "zipfile",
        "zlib",
    }
)
# Heading keywords accepted for the minimal-structure checks (English and French).
USAGE_WORDS: tuple[str, ...] = ("install", "usage", "getting started", "utilisation", "démarrage", "quick start")
LICENSE_WORDS: tuple[str, ...] = ("license", "licence")
LINK_RE = re.compile(r"!?\[[^\]]*\]\((?:<([^>]+)>|([^)\s]+))(?:\s+\"[^\"]*\")?\)")
REF_DEF_RE = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*(?:<([^>]+)>|(\S+))(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*$")
REF_USE_RE = re.compile(r"!?\[([^\]]+)\]\[([^\]]*)\]")
HTML_ATTR_RE = re.compile(r"<(?:img\b[^>]*\bsrc|a\b[^>]*\bhref)\s*=\s*(?:\"([^\"]+)\"|'([^']+)')", re.IGNORECASE)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
MAKE_TARGET_RE = re.compile(r"^([A-Za-z0-9_.-]+)\s*:(?!=)", re.MULTILINE)
# Built-in subcommands for pnpm/yarn that are not package.json script names.
NODE_BUILTIN_SUBCOMMANDS: frozenset[str] = frozenset(
    {
        "add",
        "audit",
        "bin",
        "cache",
        "ci",
        "config",
        "create",
        "dedupe",
        "dlx",
        "env",
        "exec",
        "fetch",
        "global",
        "i",
        "import",
        "info",
        "init",
        "install",
        "licenses",
        "link",
        "list",
        "login",
        "logout",
        "ls",
        "npm",
        "outdated",
        "pack",
        "patch",
        "patch-commit",
        "plugin",
        "prune",
        "publish",
        "rebuild",
        "remove",
        "rm",
        "root",
        "run",
        "run-script",
        "set",
        "store",
        "un",
        "uninstall",
        "unlink",
        "up",
        "update",
        "upgrade",
        "whoami",
        "why",
        "workspace",
        "workspaces",
    }
)
VALUE_FLAGS: dict[str, frozenset[str]] = {
    "npm": frozenset({"--workspace", "-w", "--prefix"}),
    "pnpm": frozenset({"--filter", "-F", "--dir", "-C"}),
    "yarn": frozenset({"--cwd"}),
    "bun": frozenset({"--cwd", "--filter"}),
    "make": frozenset({"-C", "--directory", "-f", "--file", "--makefile", "-I", "-o", "-W", "-j"}),
    "cargo": frozenset({"--bin", "--example", "--package", "-p", "--manifest-path"}),
    "python": frozenset({"-m"}),
    "python3": frozenset({"-m"}),
}
IGNORED_WALK_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        ".venv",
        "__pycache__",
        "build",
        "coverage",
        "dist",
        "node_modules",
        "out",
        "target",
        "vendor",
        "venv",
    }
)
INLINE_CODE_RE = re.compile(r"`[^`]*`")
PLACEHOLDER_RE = re.compile(
    r"\bTODO\b|\bFIXME\b|OWNER/REPO|your[-_]username|<project[-_ ]name>|lorem ipsum"
    r"|(?<![A-Za-z0-9_])<(?:[A-Z][A-Za-z0-9_-]*(?:\s+[A-Za-z0-9_-]+)*|[a-z]+(?:-[a-z]+)+|default|params|functionName|language)>",
    re.IGNORECASE,
)
SHELL_SEPARATORS: frozenset[str] = frozenset({"&&", "||", ";", "|", "&"})
BADGE_IMAGE_RE = re.compile(
    r"!\[[^\]]*\]\(([^)\s]*(?:img\.shields\.io|badge\.svg|codecov\.io|api\.scorecard\.dev)[^)\s]*)(?:\s+\"[^\"]*\")?\)"
)
CLICKABLE_BADGE_RE = re.compile(
    r"\[!\[[^\]]*\]\(([^)\s]*(?:img\.shields\.io|badge\.svg|codecov\.io|api\.scorecard\.dev)[^)\s]*)(?:\s+\"[^\"]*\")?\)\]\([^)\s]+\)"
)


class ValidationError(Exception):
    """Raised for usage or I/O problems (exit code 2)."""


@dataclass(frozen=True)
class Finding:
    severity: Severity
    code: str
    message: str
    line: int


@dataclass(frozen=True)
class Heading:
    level: int
    text: str
    line: int


@dataclass(frozen=True)
class CodeBlock:
    lang: str
    start_line: int
    lines: tuple[str, ...]


@dataclass
class RepoContext:
    """Per-validation cache for repository manifests, linked anchors, and context notes."""

    package_json: dict[Path, dict[str, object] | None] = field(default_factory=dict)
    pyproject_toml: dict[Path, dict[str, object] | None] = field(default_factory=dict)
    cargo_toml: dict[Path, dict[str, object] | None] = field(default_factory=dict)
    make_targets: dict[Path, set[str] | None] = field(default_factory=dict)
    just_recipes: dict[Path, set[str] | None] = field(default_factory=dict)
    task_targets: dict[Path, set[str] | None] = field(default_factory=dict)
    deno_tasks: dict[Path, set[str] | None] = field(default_factory=dict)
    file_anchors: dict[Path, set[str]] = field(default_factory=dict)
    notes: list[Finding] = field(default_factory=list)
    _seen_notes: set[tuple[str, str, str, int]] = field(default_factory=set)

    def note(self, finding: Finding) -> None:
        key = (finding.severity, finding.code, finding.message, finding.line)
        if key not in self._seen_notes:
            self._seen_notes.add(key)
            self.notes.append(finding)


def github_slug(text: str) -> str:
    """Approximate GitHub's heading anchor slug."""
    plain = re.sub(r"`([^`]*)`", r"\1", text)
    plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", plain)
    plain = re.sub(r"[*_~]", "", plain).strip().lower()
    plain = re.sub(r"[^\w\- ]", "", plain)
    return plain.replace(" ", "-")


def parse_markdown(text: str) -> tuple[list[Heading], list[CodeBlock], list[tuple[int, str]]]:
    """Return headings, fenced code blocks and non-code lines (number, text)."""
    headings: list[Heading] = []
    blocks: list[CodeBlock] = []
    prose: list[tuple[int, str]] = []
    fence: str | None = None
    lang = ""
    start = 0
    buffer: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = FENCE_RE.match(line)
        if fence is None:
            if match:
                fence = match.group(1)
                info = match.group(2).strip()
                lang = info.split()[0].lower() if info else ""
                start = number
                buffer = []
                continue
            prose.append((number, line))
            heading = HEADING_RE.match(line)
            if heading:
                headings.append(Heading(len(heading.group(1)), heading.group(2), number))
        elif match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) and not match.group(2).strip():
            blocks.append(CodeBlock(lang, start, tuple(buffer)))
            fence = None
        else:
            buffer.append(line)
    if fence is not None:
        blocks.append(CodeBlock(lang, start, tuple(buffer)))
    return headings, blocks, prose


def anchors_of(headings: list[Heading]) -> set[str]:
    seen: dict[str, int] = {}
    anchors: set[str] = set()
    for heading in headings:
        slug = github_slug(heading.text)
        count = seen.get(slug, 0)
        anchors.add(slug if count == 0 else f"{slug}-{count}")
        seen[slug] = count + 1
    return anchors


def _strip_html_comments(prose: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Remove HTML comments (including multiline) from prose while keeping inline code intact."""
    result: list[tuple[int, str]] = []
    in_comment = False
    for number, line in prose:
        out: list[str] = []
        i = 0
        n = len(line)
        while i < n:
            if in_comment:
                end = line.find("-->", i)
                if end == -1:
                    i = n
                else:
                    in_comment = False
                    i = end + 3
            elif line[i] == "`":
                tick_end = line.find("`", i + 1)
                if tick_end == -1:
                    out.append(line[i:])
                    i = n
                else:
                    out.append(line[i : tick_end + 1])
                    i = tick_end + 1
            elif line.startswith("<!--", i):
                end = line.find("-->", i + 4)
                if end == -1:
                    in_comment = True
                    i = n
                else:
                    i = end + 3
            else:
                out.append(line[i])
                i += 1
        result.append((number, "".join(out)))
    return result


def _get_file_anchors(path: Path, ctx: RepoContext) -> set[str]:
    resolved = path.resolve()
    if resolved not in ctx.file_anchors:
        try:
            text = resolved.read_text(encoding="utf-8")
        except OSError:
            ctx.file_anchors[resolved] = set()
        else:
            headings, _, _ = parse_markdown(text)
            ctx.file_anchors[resolved] = anchors_of(headings)
    return ctx.file_anchors[resolved]


def _check_link_target(
    target: str,
    number: int,
    readme_dir: Path,
    root: Path,
    anchors: set[str],
    ctx: RepoContext,
) -> list[Finding]:
    findings: list[Finding] = []
    cleaned = target.strip("<>").strip()
    if not cleaned:
        return findings
    if re.match(r"^(https?://|mailto:|tel:)", cleaned, re.IGNORECASE):
        findings.append(Finding("info", "external-link", f"External URL not checked: {cleaned}", number))
        return findings
    if cleaned.startswith("#"):
        if cleaned[1:].lower() not in anchors:
            findings.append(Finding("error", "broken-anchor", f"No heading matches anchor {cleaned}", number))
        return findings
    fragment = ""
    path_raw = cleaned
    if "#" in cleaned:
        path_raw, fragment = cleaned.split("#", maxsplit=1)
    path_part = unquote(path_raw.split("?", maxsplit=1)[0])
    if not path_part:
        return findings
    resolved = (readme_dir / path_part).resolve()
    if not resolved.is_relative_to(root) or not resolved.exists():
        findings.append(Finding("error", "broken-link", f"Relative link target not found: {path_part}", number))
        return findings
    if fragment and resolved.is_file() and resolved.suffix.lower() in {".md", ".markdown"}:
        target_anchors = _get_file_anchors(resolved, ctx)
        if fragment.lower() not in target_anchors:
            findings.append(Finding("error", "broken-anchor", f"No heading matches anchor #{fragment} in {path_part}", number))
    return findings


def check_links(
    prose: list[tuple[int, str]],
    readme_dir: Path,
    root: Path,
    anchors: set[str],
    ctx: RepoContext,
) -> list[Finding]:
    findings: list[Finding] = []
    ref_defs: dict[str, tuple[str, int]] = {}
    cleaned_lines: list[tuple[int, str]] = []
    for number, line in prose:
        cleaned = INLINE_CODE_RE.sub("", line)
        cleaned_lines.append((number, cleaned))
        def_match = REF_DEF_RE.match(cleaned)
        if def_match:
            label = def_match.group(1).strip().lower()
            target = def_match.group(2) if def_match.group(2) is not None else def_match.group(3)
            ref_defs.setdefault(label, (target, number))
            findings.extend(_check_link_target(target, number, readme_dir, root, anchors, ctx))
            continue
        for match in LINK_RE.finditer(cleaned):
            target = match.group(1) if match.group(1) is not None else match.group(2)
            findings.extend(_check_link_target(target, number, readme_dir, root, anchors, ctx))
        for html_match in HTML_ATTR_RE.finditer(cleaned):
            target = html_match.group(1) if html_match.group(1) is not None else html_match.group(2)
            findings.extend(_check_link_target(target, number, readme_dir, root, anchors, ctx))
    for number, cleaned in cleaned_lines:
        if REF_DEF_RE.match(cleaned):
            continue
        for ref_match in REF_USE_RE.finditer(cleaned):
            raw_label = ref_match.group(2) or ref_match.group(1)
            if raw_label.strip().lower() not in ref_defs:
                findings.append(Finding("warning", "undefined-reference", f"Undefined link reference [{raw_label}]", number))
    return findings


def _load_package_json(root: Path, ctx: RepoContext) -> dict[str, object] | None:
    resolved = root.resolve()
    if resolved in ctx.package_json:
        return ctx.package_json[resolved]
    path = resolved / "package.json"
    if not path.is_file():
        ctx.package_json[resolved] = None
        return None
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValidationError(f"{path} must contain a JSON object")
    ctx.package_json[resolved] = data
    return data


def load_package_scripts(root: Path, ctx: RepoContext) -> set[str] | None:
    data = _load_package_json(root, ctx)
    if data is None:
        return None
    scripts: object = data.get("scripts", {})
    if not isinstance(scripts, dict):
        raise ValidationError(f"{root / 'package.json'}: 'scripts' must be an object")
    return {key for key in scripts if isinstance(key, str)}


def load_make_targets(makefile: Path, ctx: RepoContext) -> set[str] | None:
    resolved = makefile.resolve()
    if resolved in ctx.make_targets:
        return ctx.make_targets[resolved]
    if not resolved.is_file():
        ctx.make_targets[resolved] = None
        return None
    try:
        targets = set(MAKE_TARGET_RE.findall(resolved.read_text(encoding="utf-8")))
    except OSError as exc:
        raise ValidationError(f"Cannot read {resolved}: {exc}") from exc
    ctx.make_targets[resolved] = targets
    return targets


def _load_toml(path: Path, cache: dict[Path, dict[str, Any] | None], ctx: RepoContext) -> dict[str, Any] | None:
    resolved = path.resolve()
    if resolved in cache:
        return cache[resolved]
    if not resolved.is_file():
        cache[resolved] = None
        return None
    if tomllib is None:
        ctx.note(
            Finding(
                "warning",
                "toml-unavailable",
                f"{resolved.name} not checked: Python {sys.version_info[0]}.{sys.version_info[1]} has no tomllib (3.11+ required)",
                1,
            )
        )
        cache[resolved] = None
        return None
    try:
        raw_data: object = tomllib.loads(resolved.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ValidationError(f"Cannot read {resolved}: {exc}") from exc
    if not isinstance(raw_data, dict):
        raise ValidationError(f"{resolved} must contain a TOML table")
    cache[resolved] = raw_data
    return raw_data


def _load_pyproject_toml(root: Path, ctx: RepoContext) -> dict[str, Any] | None:
    return _load_toml(root / "pyproject.toml", ctx.pyproject_toml, ctx)


def _load_cargo_toml(root: Path, ctx: RepoContext) -> dict[str, Any] | None:
    return _load_toml(root / "Cargo.toml", ctx.cargo_toml, ctx)


def load_python_scripts(root: Path, ctx: RepoContext) -> set[str] | None:
    data = _load_pyproject_toml(root, ctx)
    if data is None:
        return None
    names: set[str] = set()
    project = data.get("project")
    if isinstance(project, dict):
        scripts = project.get("scripts")
        if isinstance(scripts, dict):
            names.update(key for key in scripts if isinstance(key, str))
    tool_table = data.get("tool", {})
    if isinstance(tool_table, dict):
        poetry_tool = tool_table.get("poetry")
        if isinstance(poetry_tool, dict):
            poetry_scripts = poetry_tool.get("scripts")
            if isinstance(poetry_scripts, dict):
                names.update(key for key in poetry_scripts if isinstance(key, str))
    return names


def _extract_dep_names(items: object) -> set[str]:
    names: set[str] = set()
    if not isinstance(items, list):
        return names
    for item in items:
        if isinstance(item, str):
            match = re.match(r"^\s*([A-Za-z0-9_.-]+)", item)
            if match:
                names.add(match.group(1).lower().replace("-", "_"))
    return names


def _load_python_deps(root: Path, ctx: RepoContext) -> set[str]:
    data = _load_pyproject_toml(root, ctx)
    if data is None:
        return set()
    deps: set[str] = set()
    project = data.get("project")
    if isinstance(project, dict):
        deps.update(_extract_dep_names(project.get("dependencies")))
        opt = project.get("optional-dependencies")
        if isinstance(opt, dict):
            for group in opt.values():
                deps.update(_extract_dep_names(group))
    dep_groups = data.get("dependency-groups")
    if isinstance(dep_groups, dict):
        for group in dep_groups.values():
            deps.update(_extract_dep_names(group))
    tool_table = data.get("tool")
    if isinstance(tool_table, dict):
        poetry = tool_table.get("poetry")
        if isinstance(poetry, dict):
            for key in ("dependencies", "dev-dependencies"):
                table = poetry.get(key)
                if isinstance(table, dict):
                    deps.update(k.lower().replace("-", "_") for k in table if isinstance(k, str))
            groups = poetry.get("group")
            if isinstance(groups, dict):
                for group_val in groups.values():
                    if isinstance(group_val, dict):
                        g_deps = group_val.get("dependencies")
                        if isinstance(g_deps, dict):
                            deps.update(k.lower().replace("-", "_") for k in g_deps if isinstance(k, str))
    return deps


def _python_module_exists(pkg: str, cwd: Path, ctx: RepoContext) -> bool:
    if (cwd / pkg).is_dir() or (cwd / f"{pkg}.py").is_file() or (cwd / "src" / pkg).is_dir() or (cwd / "src" / f"{pkg}.py").is_file():
        return True
    stdlib = getattr(sys, "stdlib_module_names", _PY39_STDLIB_MODULES)
    if pkg in stdlib:
        return True
    return pkg.lower().replace("-", "_") in _load_python_deps(cwd, ctx)


def load_just_recipes(root: Path, ctx: RepoContext) -> set[str] | None:
    resolved = root.resolve()
    if resolved in ctx.just_recipes:
        return ctx.just_recipes[resolved]
    path = next((p for p in (resolved / "justfile", resolved / "Justfile") if p.is_file()), None)
    if path is None:
        ctx.just_recipes[resolved] = None
        return None
    recipes: set[str] = set()
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValidationError(f"Cannot read {path}: {exc}") from exc
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith(("#", "alias ", "export ", "set ", "import ", "mod ")):
            continue
        if raw[0].isspace():
            continue
        match = re.match(r"^(?:@[A-Za-z0-9_-]+\s+)?([A-Za-z_][A-Za-z0-9_-]*)(?:\s+[^:=]*?)?\s*:", raw)
        if match:
            recipes.add(match.group(1))
    ctx.just_recipes[resolved] = recipes
    return recipes


def load_task_targets(root: Path, ctx: RepoContext) -> set[str] | None:
    resolved = root.resolve()
    if resolved in ctx.task_targets:
        return ctx.task_targets[resolved]
    path = next((p for p in (resolved / "Taskfile.yml", resolved / "Taskfile.yaml") if p.is_file()), None)
    if path is None:
        ctx.task_targets[resolved] = None
        return None
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ValidationError(f"Cannot read {path}: {exc}") from exc
    tasks: set[str] = set()
    in_tasks = False
    task_indent: int | None = None
    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent == 0:
            in_tasks = stripped.startswith("tasks:")
            task_indent = None
            continue
        if not in_tasks:
            continue
        if task_indent is None:
            task_indent = indent
        if indent == task_indent:
            key_match = re.match(r"^([A-Za-z0-9_.:-]+)\s*:", stripped)
            if key_match:
                tasks.add(key_match.group(1))
    ctx.task_targets[resolved] = tasks
    return tasks


def _strip_jsonc_comments(text: str) -> str:
    """Strip // and /* */ comments outside JSON string literals."""
    out: list[str] = []
    i = 0
    n = len(text)
    in_string = False
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
        elif ch == '"':
            in_string = True
            out.append(ch)
            i += 1
        elif text.startswith("//", i):
            nl = text.find("\n", i)
            i = n if nl == -1 else nl
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def load_deno_tasks(root: Path, ctx: RepoContext) -> set[str] | None:
    resolved = root.resolve()
    if resolved in ctx.deno_tasks:
        return ctx.deno_tasks[resolved]
    path = next((p for p in (resolved / "deno.json", resolved / "deno.jsonc") if p.is_file()), None)
    if path is None:
        ctx.deno_tasks[resolved] = None
        return None
    try:
        raw = path.read_text(encoding="utf-8")
        cleaned = _strip_jsonc_comments(raw) if path.suffix == ".jsonc" else raw
        data: object = json.loads(cleaned)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValidationError(f"{path} must contain a JSON object")
    tasks = data.get("tasks", {})
    if not isinstance(tasks, dict):
        raise ValidationError(f"{path}: 'tasks' must be an object")
    result = {k for k in tasks if isinstance(k, str)}
    ctx.deno_tasks[resolved] = result
    return result


def _tokenize_shell_line(line: str) -> list[list[str]]:
    """Split a shell line into command token lists, respecting quotes and operators."""
    lexer = shlex.shlex(line, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    tokens = list(lexer)
    segments: list[list[str]] = []
    current: list[str] = []
    skip_redir = False
    for tok in tokens:
        if tok in SHELL_SEPARATORS:
            if current:
                segments.append(current)
                current = []
            skip_redir = False
            continue
        if skip_redir:
            continue
        if tok.startswith((">", "<")) or tok in {">&", "<&"}:
            skip_redir = True
            continue
        current.append(tok)
    if current:
        segments.append(current)
    return segments


def _strip_flags(tool: str, raw_args: list[str]) -> tuple[list[str], dict[str, str]]:
    """Return positional arguments and extracted directory/file/scope overrides."""
    value_flags = VALUE_FLAGS.get(tool, frozenset())
    positional: list[str] = []
    overrides: dict[str, str] = {}
    i = 0
    while i < len(raw_args):
        tok = raw_args[i]
        if tok == "--":
            positional.extend(raw_args[i + 1 :])
            break
        if tok.startswith("--") and "=" in tok:
            flag, val = tok.split("=", maxsplit=1)
            if flag in value_flags:
                overrides[flag] = val
            i += 1
            continue
        if tok in value_flags:
            if tok == "-j":
                if i + 1 < len(raw_args) and raw_args[i + 1].isdigit():
                    i += 2
                else:
                    i += 1
                continue
            if i + 1 < len(raw_args):
                overrides[tok] = raw_args[i + 1]
                i += 2
            else:
                i += 1
            continue
        if tok.startswith("-"):
            i += 1
            continue
        positional.append(tok)
        i += 1
    return positional, overrides


def check_command(tokens: list[str], cwd: Path, line: int, ctx: RepoContext) -> list[Finding]:
    """Compare one parsed command with real manifests. Never executes anything."""
    if not tokens:
        return []
    tool = tokens[0]
    args, overrides = _strip_flags(tool, tokens[1:])
    if tool in NODE_RUNNERS:
        effective_dir = cwd
        dir_override = overrides.get("--prefix") or overrides.get("--dir") or overrides.get("-C") or overrides.get("--cwd")
        if dir_override:
            effective_dir = (cwd / dir_override).resolve()
        scoped = any(k in overrides for k in ("--filter", "-F", "--workspace", "-w"))
        script: str | None = None
        if args[:1] in (["run"], ["run-script"]) and len(args) > 1:
            script = args[1]
        elif (tool == "npm" and args[:1] in (["test"], ["start"])) or (
            tool in {"pnpm", "yarn"} and args and args[0] not in NODE_BUILTIN_SUBCOMMANDS
        ):
            script = args[0]
        if script is None:
            return []
        scripts = load_package_scripts(effective_dir, ctx)
        if scripts is None:
            if scoped:
                return [Finding("info", "unverifiable-command", f"'{tool} ... {script}' targets a workspace package", line)]
            return [Finding("error", "missing-manifest", f"'{tool} ... {script}' cited but no package.json at {effective_dir.name}", line)]
        if script not in scripts:
            if scoped:
                return [Finding("info", "unverifiable-command", f"'{tool} ... {script}' targets a workspace package", line)]
            if tool in BIN_FALLBACK_RUNNERS:
                return [
                    Finding("info", "unverifiable-command", f"'{tool} run {script}' is not a package.json script (may run a binary)", line)
                ]
            return [Finding("error", "unknown-script", f"'{tool} {script}': script not defined in package.json", line)]
        return []
    if tool == "make":
        targets_args = [arg for arg in args if "=" not in arg]
        if not targets_args:
            return []
        make_dir = cwd
        dir_override = overrides.get("-C") or overrides.get("--directory")
        if dir_override:
            make_dir = (cwd / dir_override).resolve()
        file_override = overrides.get("-f") or overrides.get("--file") or overrides.get("--makefile")
        makefile = (make_dir / file_override).resolve() if file_override else make_dir / "Makefile"
        targets = load_make_targets(makefile, ctx)
        if targets is None:
            return [Finding("error", "missing-manifest", f"'make' cited but no {makefile.name} found", line)]
        return [
            Finding("error", "unknown-target", f"make target '{arg}' not defined in {makefile.name}", line)
            for arg in targets_args
            if arg not in targets
        ]
    if tool in PYTHON_RUNNERS and args[:1] == ["run"] and len(args) > 1:
        names = load_python_scripts(cwd, ctx)
        if names is None or args[1] not in names:
            return [
                Finding(
                    "info",
                    "unverifiable-command",
                    f"'{tool} run {args[1]}' not found in pyproject scripts (may be an installed tool)",
                    line,
                )
            ]
        return []
    if tool == "cargo" and args[:1] == ["run"]:
        if "-p" in overrides or "--package" in overrides:
            return [Finding("info", "unverifiable-command", "'cargo run -p ...' targets a workspace member", line)]
        manifest_dir = Path(overrides["--manifest-path"]).resolve().parent if "--manifest-path" in overrides else cwd
        if not (cwd / overrides["--manifest-path"]).is_file() if "--manifest-path" in overrides else False:
            return [Finding("error", "missing-manifest", f"Cargo manifest not found: {overrides['--manifest-path']}", line)]
        if "--manifest-path" in overrides:
            manifest_dir = (cwd / overrides["--manifest-path"]).resolve().parent
        bin_name = overrides.get("--bin")
        example_name = overrides.get("--example")
        if bin_name is None and example_name is None:
            return []
        cargo_data = _load_cargo_toml(manifest_dir, ctx)
        if cargo_data is None and not (manifest_dir / "Cargo.toml").is_file():
            return [Finding("error", "missing-manifest", "'cargo run' cited but no Cargo.toml found", line)]
        if bin_name is not None:
            bins: set[str] = set()
            if cargo_data is not None:
                raw_bins = cargo_data.get("bin")
                if isinstance(raw_bins, list):
                    for entry in raw_bins:
                        if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                            bins.add(entry["name"])
            if (
                bin_name not in bins
                and not (manifest_dir / "src" / "bin" / f"{bin_name}.rs").is_file()
                and not (manifest_dir / "src" / "bin" / bin_name / "main.rs").is_file()
            ):
                return [Finding("error", "unknown-target", f"cargo binary '{bin_name}' not found in Cargo.toml or src/bin/", line)]
        if example_name is not None:
            examples: set[str] = set()
            if cargo_data is not None:
                raw_examples = cargo_data.get("example")
                if isinstance(raw_examples, list):
                    for entry in raw_examples:
                        if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                            examples.add(entry["name"])
            if (
                example_name not in examples
                and not (manifest_dir / "examples" / f"{example_name}.rs").is_file()
                and not (manifest_dir / "examples" / example_name / "main.rs").is_file()
            ):
                return [Finding("error", "unknown-target", f"cargo example '{example_name}' not found in Cargo.toml or examples/", line)]
        return []
    if tool in {"python", "python3"} and "-m" in overrides:
        mod = overrides["-m"]
        pkg = mod.split(".", maxsplit=1)[0]
        if _python_module_exists(pkg, cwd, ctx):
            return []
        return [
            Finding(
                "warning",
                "module-not-found",
                f"Python module '{mod}' not found locally, in stdlib, or in pyproject.toml dependencies",
                line,
            )
        ]
    if tool == "just":
        recipe_args = [arg for arg in args if "=" not in arg]
        if not recipe_args:
            return []
        recipes = load_just_recipes(cwd, ctx)
        if recipes is None:
            return [Finding("error", "missing-manifest", "'just' cited but no justfile found", line)]
        return [
            Finding("error", "unknown-target", f"just recipe '{arg}' not defined in justfile", line)
            for arg in recipe_args
            if arg not in recipes
        ]
    if tool == "task":
        task_args = [arg for arg in args if "=" not in arg]
        if not task_args:
            return []
        tasks = load_task_targets(cwd, ctx)
        if tasks is None:
            return [Finding("error", "missing-manifest", "'task' cited but no Taskfile.yml found", line)]
        return [
            Finding("error", "unknown-target", f"task '{arg}' not defined in Taskfile.yml", line) for arg in task_args if arg not in tasks
        ]
    if tool == "deno" and args[:1] == ["task"] and len(args) > 1:
        deno_tasks = load_deno_tasks(cwd, ctx)
        if deno_tasks is None:
            return [Finding("error", "missing-manifest", "'deno task' cited but no deno.json/deno.jsonc found", line)]
        if args[1] not in deno_tasks:
            return [Finding("error", "unknown-script", f"'deno task {args[1]}': task not defined in deno.json", line)]
        return []
    if tool == "go" and args[:1] == ["run"] and len(args) > 1:
        target = args[1]
        if target.startswith(("./", "../")) and not (cwd / target).resolve().exists():
            return [Finding("error", "missing-path", f"Go run target not found: {target}", line)]
        return []
    return [Finding("info", "unverifiable-command", f"Command not verified: {tool}", line)]


def check_commands(blocks: list[CodeBlock], root: Path, ctx: RepoContext) -> list[Finding]:
    findings: list[Finding] = []
    for block in blocks:
        if block.lang not in SHELL_LANGS:
            continue
        pending = ""
        pending_line = 0
        logical: list[tuple[int, str]] = []
        for offset, raw in enumerate(block.lines, start=1):
            if not pending:
                pending_line = block.start_line + offset
            if raw.rstrip().endswith("\\"):
                pending += raw.rstrip()[:-1] + " "
                continue
            logical.append((pending_line, pending + raw))
            pending = ""
        if pending:
            logical.append((pending_line, pending))
        cwd = root
        for line, raw in logical:
            stripped = raw.strip().removeprefix("$ ").strip()
            if not stripped or stripped.startswith("#"):
                continue
            try:
                segments = _tokenize_shell_line(stripped)
            except ValueError as exc:
                findings.append(Finding("warning", "unparsable-command", f"Cannot parse command '{stripped}': {exc}", line))
                continue
            for tokens in segments:
                if tokens[0] == "cd" and len(tokens) >= 2 and tokens[1] not in {"-", "~"}:
                    candidate = (cwd / tokens[1]).resolve()
                    if candidate.is_dir():
                        cwd = candidate
                    continue
                findings.extend(check_command(tokens, cwd, line, ctx))
    return findings


def check_placeholders(text: str) -> list[Finding]:
    findings: list[Finding] = []
    for number, line in enumerate(text.splitlines(), start=1):
        for match in PLACEHOLDER_RE.finditer(line):
            token = match.group(0)
            if token.startswith("<") and token.endswith(">"):
                inner = token[1:-1]
                # Keep case sensitivity for uppercase/camelCase template tokens vs plain HTML tags.
                if inner.islower() and "-" not in inner and inner not in {"default", "params", "language"}:
                    continue
            findings.append(Finding("warning", "placeholder", f"Placeholder text found: {token}", number))
    return findings


def check_sections(headings: list[Heading], prose: list[tuple[int, str]], blocks: list[CodeBlock]) -> list[Finding]:
    findings: list[Finding] = []
    titles = [heading.text.lower() for heading in headings]
    h1 = next((heading for heading in headings if heading.level == 1), None)
    if h1 is None:
        findings.append(Finding("warning", "missing-title", "No H1 title found", 1))
    else:
        first_h2 = next((heading.line for heading in headings if heading.level == 2), None)
        has_intro = any(
            line.strip() and not line.lstrip().startswith(("#", "!", "[", "<"))
            for number, line in prose
            if number > h1.line and (first_h2 is None or number < first_h2)
        )
        if not has_intro:
            findings.append(Finding("warning", "missing-description", "No description paragraph under the title", h1.line))
    if not any(any(word in title for word in USAGE_WORDS) for title in titles):
        findings.append(Finding("warning", "missing-usage", "No Installation, Usage or Getting Started section", 1))
    if not any(any(word in title for word in LICENSE_WORDS) for title in titles):
        findings.append(Finding("warning", "missing-license", "No License section", 1))
    for idx, heading in enumerate(headings):
        if heading.level != 2:
            continue
        next_line = next(
            (other.line for other in headings[idx + 1 :] if other.level <= heading.level),
            sys.maxsize,
        )
        has_body = any(line.strip() for number, line in prose if heading.line < number < next_line) or any(
            heading.line < block.start_line < next_line for block in blocks
        )
        if not has_body:
            findings.append(Finding("warning", "empty-section", f"Section '{heading.text}' has no content", heading.line))
    return findings


def _dir_has_license(directory: Path, ctx: RepoContext) -> bool:
    if any(entry.is_file() and entry.name.lower().startswith(("license", "licence", "copying")) for entry in directory.iterdir()):
        return True
    data = _load_package_json(directory, ctx)
    if data is not None and bool(data.get("license")):
        return True
    py_data = _load_pyproject_toml(directory, ctx)
    if py_data is not None:
        project = py_data.get("project")
        if isinstance(project, dict) and (bool(project.get("license")) or bool(project.get("license-files"))):
            return True
        tool_table = py_data.get("tool")
        if isinstance(tool_table, dict):
            poetry_tool = tool_table.get("poetry")
            if isinstance(poetry_tool, dict) and bool(poetry_tool.get("license")):
                return True
    cargo_data = _load_cargo_toml(directory, ctx)
    if cargo_data is not None:
        package = cargo_data.get("package")
        if isinstance(package, dict) and (bool(package.get("license")) or bool(package.get("license-file"))):
            return True
    return False


def has_license_declaration(root: Path, ctx: RepoContext, stop_at: Path | None = None) -> bool:
    """True if a LICENSE-like file or manifest license exists at root or an ancestor up to stop_at."""
    cur = root.resolve()
    stop = stop_at.resolve() if stop_at is not None else cur
    while True:
        if _dir_has_license(cur, ctx):
            return True
        if cur == stop or cur.parent == cur:
            break
        cur = cur.parent
    return False


def check_license_consistency(headings: list[Heading], root: Path, link_root: Path, ctx: RepoContext) -> list[Finding]:
    """Warn when the README has a license section but the repo declares no license."""
    for heading in headings:
        if any(word in heading.text.lower() for word in LICENSE_WORDS):
            if has_license_declaration(root, ctx, stop_at=link_root):
                return []
            return [
                Finding(
                    "warning",
                    "license-undeclared",
                    "README has a license section but no LICENSE file or package manifest 'license' field exists",
                    heading.line,
                )
            ]
    return []


def check_undocumented_scripts(text: str, root: Path, ctx: RepoContext) -> list[Finding]:
    """Report package.json scripts, Makefile targets, pyproject scripts, and justfile recipes missing from the README."""
    findings: list[Finding] = []
    sources: list[tuple[str, set[str] | None]] = [
        ("package.json script", load_package_scripts(root, ctx)),
        (
            "Makefile target",
            {t for t in (load_make_targets(root / "Makefile", ctx) or set()) if not t.startswith(".")} or None,
        ),
        ("pyproject.toml script", load_python_scripts(root, ctx)),
        ("justfile recipe", load_just_recipes(root, ctx)),
    ]
    for label, names in sources:
        if not names:
            continue
        for name in sorted(names):
            if not re.search(rf"(?<![\w:-]){re.escape(name)}(?![\w:-])", text):
                findings.append(Finding("info", "undocumented-script", f"{label} '{name}' is not mentioned in the README", 1))
    return findings


def check_inline_commands(prose: list[tuple[int, str]], root: Path, ctx: RepoContext) -> list[Finding]:
    """Verify inline code spans that start with a known verifiable runner."""
    findings: list[Finding] = []
    for number, line in prose:
        for match in INLINE_CODE_RE.finditer(line):
            inner = match.group(0)[1:-1].strip().removeprefix("$ ").strip()
            if not inner:
                continue
            first_word = inner.split(maxsplit=1)[0]
            if first_word not in INLINE_RUNNERS:
                continue
            try:
                segments = _tokenize_shell_line(inner)
            except ValueError:
                continue
            for tokens in segments:
                for finding in check_command(tokens, root, number, ctx):
                    if finding.severity in {"error", "warning"}:
                        findings.append(finding)
    return findings


def _extract_min_version(spec: str, parts: int) -> tuple[int, ...] | None:
    match = re.search(r"(\d+)(?:\.(\d+))?", spec)
    if not match:
        return None
    major = int(match.group(1))
    if parts == 1:
        return (major,)
    minor = int(match.group(2)) if match.group(2) is not None else 0
    return (major, minor)


def check_prerequisites(prose: list[tuple[int, str]], root: Path, ctx: RepoContext) -> list[Finding]:
    """Warn when version prerequisites in prose clearly disagree with manifest declarations."""
    findings: list[Finding] = []
    manifest_specs: dict[str, tuple[tuple[int, ...], str, int]] = {}
    pkg = _load_package_json(root, ctx)
    if pkg is not None:
        engines = pkg.get("engines")
        if isinstance(engines, dict) and isinstance(engines.get("node"), str):
            ver = _extract_min_version(engines["node"], 1)
            if ver is not None:
                manifest_specs["Node.js"] = (ver, engines["node"], 1)
    py = _load_pyproject_toml(root, ctx)
    if py is not None:
        project = py.get("project")
        if isinstance(project, dict) and isinstance(project.get("requires-python"), str):
            ver = _extract_min_version(project["requires-python"], 2)
            if ver is not None:
                manifest_specs["Python"] = (ver, project["requires-python"], 2)
    cargo = _load_cargo_toml(root, ctx)
    if cargo is not None:
        package = cargo.get("package")
        if isinstance(package, dict) and isinstance(package.get("rust-version"), str):
            ver = _extract_min_version(package["rust-version"], 2)
            if ver is not None:
                manifest_specs["Rust"] = (ver, package["rust-version"], 2)
    go_mod = root / "go.mod"
    if go_mod.is_file():
        try:
            go_text = go_mod.read_text(encoding="utf-8")
        except OSError:
            go_text = ""
        go_match = re.search(r"^go\s+(\d+\.\d+)", go_text, re.MULTILINE)
        if go_match:
            ver = _extract_min_version(go_match.group(1), 2)
            if ver is not None:
                manifest_specs["Go"] = (ver, go_match.group(1), 2)

    if not manifest_specs:
        return findings

    patterns: dict[str, re.Pattern[str]] = {
        "Node.js": re.compile(r"\bNode(?:\.js)?\s+v?(\d+)(?:\.\d+)?\+?", re.IGNORECASE),
        "Python": re.compile(r"\bPython\s+(\d+\.\d+)\+?", re.IGNORECASE),
        "Rust": re.compile(r"\bRust\s+(\d+\.\d+)(?:\.\d+)?\+?", re.IGNORECASE),
        "Go": re.compile(r"\bGo\s+(\d+\.\d+)(?:\.\d+)?\+?", re.IGNORECASE),
    }
    for number, line in prose:
        for runtime, (manifest_ver, raw_spec, parts) in manifest_specs.items():
            for match in patterns[runtime].finditer(line):
                prose_ver = _extract_min_version(match.group(1), parts)
                if prose_ver is not None and prose_ver != manifest_ver:
                    ver_str = ".".join(str(x) for x in prose_ver)
                    findings.append(
                        Finding(
                            "warning",
                            "prerequisite-mismatch",
                            f"{runtime} {ver_str} mentioned in README differs from manifest '{raw_spec}'",
                            number,
                        )
                    )
    return findings


def check_tree_blocks(blocks: list[CodeBlock], root: Path) -> list[Finding]:
    """Verify paths in ASCII project-structure trees against the repository."""
    findings: list[Finding] = []
    for block in blocks:
        if block.lang not in TREE_LANGS:
            continue
        if not any("├──" in line or "└──" in line for line in block.lines):
            continue
        stack: list[tuple[int, str]] = []
        top_level_seen: set[str] = set()
        for offset, raw in enumerate(block.lines, start=1):
            idx = raw.find("├──")
            if idx == -1:
                idx = raw.find("└──")
            if idx == -1:
                continue
            depth = idx // 4
            entry = raw[idx + 3 :].split("#", maxsplit=1)[0].strip().rstrip("/")
            if not entry or "..." in entry or "<" in entry or ">" in entry:
                continue
            while stack and stack[-1][0] >= depth:
                stack.pop()
            stack.append((depth, entry))
            if depth == 0:
                top_level_seen.add(entry)
            rel = Path(*[item[1] for item in stack])
            if not (root / rel).exists():
                findings.append(
                    Finding(
                        "warning",
                        "stale-tree-entry",
                        f"Project tree entry does not exist: {rel.as_posix()}",
                        block.start_line + offset,
                    )
                )
        if top_level_seen:
            for item in sorted(root.iterdir()):
                if item.name.startswith(".") or item.name in IGNORED_WALK_DIRS:
                    continue
                if item.name not in top_level_seen:
                    findings.append(
                        Finding(
                            "info",
                            "tree-missing-entry",
                            f"Top-level entry '{item.name}' is not listed in the project tree",
                            block.start_line,
                        )
                    )
    return findings


def check_badges(headings: list[Heading], prose: list[tuple[int, str]]) -> list[Finding]:
    """Warn when badges are not clickable or more than 5 appear in the header."""
    findings: list[Finding] = []
    first_h2 = next((heading.line for heading in headings if heading.level == 2), None)
    header_badges = 0
    first_badge_line = 1
    for number, line in prose:
        clickable_spans = [match.span() for match in CLICKABLE_BADGE_RE.finditer(line)]
        for match in BADGE_IMAGE_RE.finditer(line):
            if first_h2 is None or number < first_h2:
                if header_badges == 0:
                    first_badge_line = number
                header_badges += 1
            if not any(start <= match.start() and match.end() <= end for start, end in clickable_spans):
                findings.append(Finding("warning", "unlinked-badge", "Badge is not clickable (wrap it in a Markdown link)", number))
    if header_badges > 5:
        findings.append(
            Finding("warning", "too-many-badges", f"Header has {header_badges} badges (recommended maximum is 5)", first_badge_line)
        )
    return findings


def _discover_readmes(root: Path) -> list[Path]:
    """Recursively find README.md files under root, skipping ignored and hidden directories (except .github)."""
    found: list[Path] = []
    for current in sorted(root.iterdir()):
        if current.is_dir():
            if current.name in IGNORED_WALK_DIRS:
                continue
            if current.name.startswith(".") and current.name != ".github":
                continue
            found.extend(_discover_readmes(current))
        elif current.is_file() and current.name.lower() == "readme.md":
            found.append(current)
    return found


def validate(readme: Path, root: Path, link_root: Path | None = None) -> list[Finding]:
    if not readme.is_file():
        raise ValidationError(f"README not found: {readme}")
    if not root.is_dir():
        raise ValidationError(f"Root is not a directory: {root}")
    resolved_root = root.resolve()
    resolved_link_root = link_root.resolve() if link_root is not None else resolved_root
    try:
        text = readme.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValidationError(f"Cannot read {readme}: {exc}") from exc
    ctx = RepoContext()
    headings, blocks, raw_prose = parse_markdown(text)
    prose = _strip_html_comments(raw_prose)
    findings = check_links(prose, readme.resolve().parent, resolved_link_root, anchors_of(headings), ctx)
    findings += check_commands(blocks, resolved_root, ctx)
    findings += check_inline_commands(prose, resolved_root, ctx)
    findings += check_placeholders(text)
    findings += check_sections(headings, prose, blocks)
    findings += check_badges(headings, prose)
    findings += check_license_consistency(headings, resolved_root, resolved_link_root, ctx)
    findings += check_prerequisites(prose, resolved_root, ctx)
    findings += check_tree_blocks(blocks, resolved_root)
    findings += check_undocumented_scripts(text, resolved_root, ctx)
    findings += ctx.notes
    return sorted(findings, key=lambda finding: (finding.line, finding.code))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a README against its repository.")
    parser.add_argument("readme", nargs="?", type=Path, default=Path("README.md"), help="Path to the README file")
    parser.add_argument("--root", type=Path, default=Path("."), help="Repository root (default: .)")
    parser.add_argument("--json", action="store_true", help="Emit findings as JSON")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 on warnings as well as errors")
    parser.add_argument("--recursive", action="store_true", help="Validate all README.md files under --root")
    args = parser.parse_args(argv)
    fail_severities = {"error", "warning"} if args.strict else {"error"}
    try:
        if args.recursive:
            if not args.root.is_dir():
                raise ValidationError(f"Root is not a directory: {args.root}")
            readmes = _discover_readmes(args.root)
            if not readmes:
                raise ValidationError(f"No README.md files found under {args.root}")
            results: list[tuple[Path, list[Finding]]] = [(path, validate(path, path.parent, link_root=args.root)) for path in readmes]
        else:
            results = [(args.readme, validate(args.readme, args.root))]
    except ValidationError as exc:
        print(f"validate_readme: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"validate_readme: unexpected error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        if args.recursive:
            payload = [{"file": str(path), **dataclasses.asdict(finding)} for path, items in results for finding in items]
        else:
            payload = [dataclasses.asdict(finding) for _, items in results for finding in items]
        print(json.dumps(payload, indent=2))
    else:
        all_findings = [finding for _, items in results for finding in items]
        for path, items in results:
            for finding in items:
                print(f"{path}:{finding.line}: {finding.severity} [{finding.code}] {finding.message}")
        errors = sum(1 for finding in all_findings if finding.severity == "error")
        warnings = sum(1 for finding in all_findings if finding.severity == "warning")
        print(f"{errors} error(s), {warnings} warning(s)")
    return 1 if any(finding.severity in fail_severities for _, items in results for finding in items) else 0


if __name__ == "__main__":
    sys.exit(main())
