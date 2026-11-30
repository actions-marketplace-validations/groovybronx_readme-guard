#!/usr/bin/env python3
"""Validate a README against the repository it documents.

Checks relative links/images, anchors, cited commands (compared with real
manifests, never executed), leftover placeholders and minimal sections.
External URLs are listed but never fetched.

Exit codes: 0 no errors, 1 errors found, 2 usage or I/O error.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

SHELL_LANGS: frozenset[str] = frozenset({"bash", "sh", "shell", "zsh", "console"})
NODE_RUNNERS: frozenset[str] = frozenset({"npm", "pnpm", "yarn", "bun"})
PYTHON_RUNNERS: frozenset[str] = frozenset({"uv", "poetry"})
# These runners fall back to executables in node_modules/.bin when no script matches.
BIN_FALLBACK_RUNNERS: frozenset[str] = frozenset({"bun", "yarn"})
# Heading keywords accepted for the minimal-structure checks (English and French).
USAGE_WORDS: tuple[str, ...] = ("install", "usage", "getting started", "utilisation", "démarrage", "quick start")
LICENSE_WORDS: tuple[str, ...] = ("license", "licence")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(```+|~~~+)\s*([\w+-]*)")
MAKE_TARGET_RE = re.compile(r"^([A-Za-z0-9_.-]+)\s*:(?!=)", re.MULTILINE)
# Built-in subcommands for pnpm/yarn that are not package.json script names.
NODE_BUILTIN_SUBCOMMANDS: frozenset[str] = frozenset({
    "add", "audit", "config", "create", "dlx", "env", "exec", "info", "init",
    "install", "link", "list", "login", "logout", "outdated", "pack", "publish",
    "remove", "run", "run-script", "store", "unlink", "update", "upgrade",
    "whoami", "why",
})
IGNORED_WALK_DIRS: frozenset[str] = frozenset({
    ".git", ".mypy_cache", ".pytest_cache", ".venv", "__pycache__", "build", "dist", "node_modules", "venv",
})
INLINE_CODE_RE = re.compile(r"`[^`]*`")
PLACEHOLDER_RE = re.compile(
    r"\bTODO\b|\bFIXME\b|OWNER/REPO|your[-_]username|<project[-_ ]name>|lorem ipsum"
    r"|(?<![A-Za-z0-9_])<(?:[A-Z][A-Za-z0-9_-]*(?:\s+[A-Za-z0-9_-]+)*|[a-z]+(?:-[a-z]+)+|default|params|functionName|language)>",
    re.IGNORECASE,
)
COMMAND_SPLIT_RE = re.compile(r"&&|\|\||;|\|")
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
    severity: str  # "error" | "warning" | "info"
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
                fence, lang, start, buffer = match.group(1)[:3], match.group(2).lower(), number, []
                continue
            prose.append((number, line))
            heading = HEADING_RE.match(line)
            if heading:
                headings.append(Heading(len(heading.group(1)), heading.group(2), number))
        elif match and match.group(1)[:3] == fence and not match.group(2):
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


def check_links(
    prose: list[tuple[int, str]], readme_dir: Path, root: Path, anchors: set[str]
) -> list[Finding]:
    findings: list[Finding] = []
    for number, line in prose:
        cleaned = INLINE_CODE_RE.sub("", line)
        for match in LINK_RE.finditer(cleaned):
            target = match.group(1).strip("<>")
            if re.match(r"^(https?://|mailto:)", target):
                findings.append(Finding("info", "external-link", f"External URL not checked: {target}", number))
            elif target.startswith("#"):
                if target[1:].lower() not in anchors:
                    findings.append(Finding("error", "broken-anchor", f"No heading matches anchor {target}", number))
            else:
                path_part = re.split(r"[#?]", target, maxsplit=1)[0]
                resolved = (readme_dir / path_part).resolve()
                if not resolved.is_relative_to(root) or not resolved.exists():
                    findings.append(Finding("error", "broken-link", f"Relative link target not found: {path_part}", number))
    return findings


def _load_package_json(root: Path) -> dict[str, object] | None:
    path = root / "package.json"
    if not path.is_file():
        return None
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValidationError(f"{path} must contain a JSON object")
    return data


def load_package_scripts(root: Path) -> set[str] | None:
    data = _load_package_json(root)
    if data is None:
        return None
    scripts: object = data.get("scripts", {})
    if not isinstance(scripts, dict):
        raise ValidationError(f"{root / 'package.json'}: 'scripts' must be an object")
    return {key for key in scripts if isinstance(key, str)}


def load_make_targets(root: Path) -> set[str] | None:
    path = root / "Makefile"
    if not path.is_file():
        return None
    try:
        return set(MAKE_TARGET_RE.findall(path.read_text(encoding="utf-8")))
    except OSError as exc:
        raise ValidationError(f"Cannot read {path}: {exc}") from exc


def _load_pyproject_toml(root: Path) -> dict[str, object] | None:
    path = root / "pyproject.toml"
    if not path.is_file():
        return None
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ValidationError(f"Cannot read {path}: {exc}") from exc
    return data


def _load_cargo_toml(root: Path) -> dict[str, object] | None:
    path = root / "Cargo.toml"
    if not path.is_file():
        return None
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ValidationError(f"Cannot read {path}: {exc}") from exc
    return data


def load_python_scripts(root: Path) -> set[str] | None:
    data = _load_pyproject_toml(root)
    if data is None:
        return None
    names: set[str] = set()
    project = data.get("project")
    if isinstance(project, dict):
        scripts = project.get("scripts")
        if isinstance(scripts, dict):
            names.update(key for key in scripts if isinstance(key, str))
    poetry = data.get("tool", {})
    if isinstance(poetry, dict):
        poetry_tool = poetry.get("poetry")
        if isinstance(poetry_tool, dict):
            poetry_scripts = poetry_tool.get("scripts")
            if isinstance(poetry_scripts, dict):
                names.update(key for key in poetry_scripts if isinstance(key, str))
    return names


def check_command(tokens: list[str], root: Path, line: int) -> list[Finding]:
    """Compare one parsed command with real manifests. Never executes anything."""
    if not tokens:
        return []
    tool = tokens[0]
    args = [token for token in tokens[1:] if not token.startswith("-")]
    if tool in NODE_RUNNERS:
        script: str | None = None
        if args[:1] in (["run"], ["run-script"]) and len(args) > 1:
            script = args[1]
        elif tool == "npm" and args[:1] in (["test"], ["start"]):
            script = args[0]
        elif tool in {"pnpm", "yarn"} and args and args[0] not in NODE_BUILTIN_SUBCOMMANDS:
            script = args[0]
        if script is None:
            return []
        scripts = load_package_scripts(root)
        if scripts is None:
            return [Finding("error", "missing-manifest", f"'{tool} ... {script}' cited but no package.json at root", line)]
        if script not in scripts:
            if tool in BIN_FALLBACK_RUNNERS:
                return [Finding("info", "unverifiable-command", f"'{tool} run {script}' is not a package.json script (may run a binary)", line)]
            return [Finding("error", "unknown-script", f"'{tool} {script}': script not defined in package.json", line)]
        return []
    if tool == "make":
        targets_args = [arg for arg in args if "=" not in arg]
        if not targets_args:
            return []
        targets = load_make_targets(root)
        if targets is None:
            return [Finding("error", "missing-manifest", "'make' cited but no Makefile at root", line)]
        return [
            Finding("error", "unknown-target", f"make target '{arg}' not defined in Makefile", line)
            for arg in targets_args
            if arg not in targets
        ]
    if tool in PYTHON_RUNNERS and args[:1] == ["run"] and len(args) > 1:
        names = load_python_scripts(root)
        if names is None or args[1] not in names:
            return [Finding("info", "unverifiable-command", f"'{tool} run {args[1]}' not found in pyproject scripts (may be an installed tool)", line)]
        return []
    return [Finding("info", "unverifiable-command", f"Command not verified: {tool}", line)]


def check_commands(blocks: list[CodeBlock], root: Path) -> list[Finding]:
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
        for line, raw in logical:
            stripped = raw.strip().removeprefix("$ ").strip()
            if not stripped or stripped.startswith("#"):
                continue
            for segment in COMMAND_SPLIT_RE.split(stripped):
                try:
                    tokens = shlex.split(segment, comments=True)
                except ValueError as exc:
                    findings.append(Finding("warning", "unparsable-command", f"Cannot parse command '{segment.strip()}': {exc}", line))
                    continue
                findings.extend(check_command(tokens, root, line))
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


def check_sections(
    headings: list[Heading], prose: list[tuple[int, str]], blocks: list[CodeBlock]
) -> list[Finding]:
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
            float("inf"),
        )
        has_body = any(
            line.strip() for number, line in prose if heading.line < number < next_line
        ) or any(
            heading.line < block.start_line < next_line for block in blocks
        )
        if not has_body:
            findings.append(Finding("warning", "empty-section", f"Section '{heading.text}' has no content", heading.line))
    return findings


def has_license_declaration(root: Path) -> bool:
    """True if a LICENSE-like file exists or package.json/pyproject.toml/Cargo.toml declares a license."""
    if any(
        entry.is_file() and entry.name.lower().startswith(("license", "licence", "copying"))
        for entry in root.iterdir()
    ):
        return True
    data = _load_package_json(root)
    if data is not None and bool(data.get("license")):
        return True
    py_data = _load_pyproject_toml(root)
    if py_data is not None:
        project = py_data.get("project")
        if isinstance(project, dict) and bool(project.get("license")):
            return True
    cargo_data = _load_cargo_toml(root)
    if cargo_data is not None:
        package = cargo_data.get("package")
        if isinstance(package, dict) and (bool(package.get("license")) or bool(package.get("license-file"))):
            return True
    return False


def check_license_consistency(headings: list[Heading], root: Path) -> list[Finding]:
    """Warn when the README has a license section but the repo declares no license."""
    for heading in headings:
        if any(word in heading.text.lower() for word in LICENSE_WORDS):
            if has_license_declaration(root):
                return []
            return [Finding("warning", "license-undeclared", "README has a license section but no LICENSE file or package.json 'license' field exists", heading.line)]
    return []


def check_undocumented_scripts(text: str, root: Path) -> list[Finding]:
    """Report package.json scripts never mentioned in the README."""
    scripts = load_package_scripts(root)
    if not scripts:
        return []
    return [
        Finding("info", "undocumented-script", f"package.json script '{name}' is not mentioned in the README", 1)
        for name in sorted(scripts)
        if not re.search(rf"(?<![\w:-]){re.escape(name)}(?![\w:-])", text)
    ]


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
                findings.append(
                    Finding("warning", "unlinked-badge", "Badge is not clickable (wrap it in a Markdown link)", number)
                )
    if header_badges > 5:
        findings.append(
            Finding("warning", "too-many-badges", f"Header has {header_badges} badges (recommended maximum is 5)", first_badge_line)
        )
    return findings


def _discover_readmes(root: Path) -> list[Path]:
    """Recursively find README.md files under root, skipping ignored directories."""
    found: list[Path] = []
    for current in sorted(root.iterdir()):
        if current.is_dir():
            if current.name in IGNORED_WALK_DIRS:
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
    headings, blocks, prose = parse_markdown(text)
    findings = check_links(prose, readme.resolve().parent, resolved_link_root, anchors_of(headings))
    findings += check_commands(blocks, resolved_root)
    findings += check_placeholders(text)
    findings += check_sections(headings, prose, blocks)
    findings += check_badges(headings, prose)
    findings += check_license_consistency(headings, resolved_root)
    findings += check_undocumented_scripts(text, resolved_root)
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
            results: list[tuple[Path, list[Finding]]] = [
                (path, validate(path, path.parent, link_root=args.root)) for path in readmes
            ]
        else:
            results = [(args.readme, validate(args.readme, args.root))]
    except ValidationError as exc:
        print(f"validate_readme: {exc}", file=sys.stderr)
        return 2
    if args.json:
        if args.recursive:
            payload = [
                {"file": str(path), **finding.__dict__}
                for path, items in results
                for finding in items
            ]
        else:
            payload = [finding.__dict__ for _, items in results for finding in items]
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
