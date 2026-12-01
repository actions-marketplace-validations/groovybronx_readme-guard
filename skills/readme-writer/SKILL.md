---
name: readme-writer
description: Create or update a project README from real repository data using modular section templates, then validate it (relative links, anchors, cited commands, placeholders). Use whenever the user asks to write, rewrite, improve, update, or review a README.md. Don't use for general documentation sites or API docs generators.
---

# README Writer

Inspired by the modular-section approach of readme.so: a README is a list of well-chosen sections, ordered from "what is this" to "how do I contribute". All content below is original.

## Workflow

### 1. Analyze the repository

Read, when present: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`, `plugin.json`, `skills/*/SKILL.md`, `rules/AGENTS.md`, `hooks.json`, `LICENSE*`, `.github/workflows/*`, `.github/FUNDING.yml`, resource/template directories (`resources/`, `templates/`, `schemas/`), and the top-level directory layout. Extract:

- project name, purpose, repository URL (`repository` field or git remote), and project type (library, CLI, app, plugin);
- real install, build, run, and test commands (from scripts/targets, never invented);
- exposed components (skills, rules, CLI flags/exit codes, section templates, schemas, or checks);
- license identifier and existing README content to preserve.

### 2. Choose the sections

Templates live in `resources/sections/`. Pick by project type:

| Section template                         | Library  |   CLI    |   App    |  Plugin  |
| ---------------------------------------- | :------: | :------: | :------: | :------: |
| `title-badges`, `description`            |    ✔     |    ✔     |    ✔     |    ✔     |
| `features`                               |    ✔     |    ✔     |    ✔     |    ✔     |
| `screenshots`                            |          |          |    ✔     |    ✔     |
| `prerequisites`, `installation`, `usage` |    ✔     |    ✔     |    ✔     |    ✔     |
| `configuration`                          |          |    ✔     |    ✔     |    ✔     |
| `api-reference`                          |    ✔     |          |          |          |
| `testing`                                |    ✔     |    ✔     |    ✔     |    ✔     |
| `project-structure`                      |          |          |    ✔     |    ✔     |
| `roadmap`                                | optional | optional | optional | optional |
| `contributing`, `license`                |    ✔     |    ✔     |    ✔     |    ✔     |

Final order: title, description, (optional Table of Contents when the README has 6 or more `##` sections), features, screenshots, prerequisites, installation, usage, configuration, API reference, testing, project structure, roadmap, contributing, license.

### 3. Resolve the license

Applies when the README needs a license section but the repository declares none (no `LICENSE*`/`COPYING*` file and no `license` manifest field).

1. Read `resources/licenses.md`.
2. Ask the user with `ask_question`, one question, with the options from that file. Put the best fit for the project type first as "(Recommended)" and always include "No license for now".
3. Apply the choice as described in "Applying the choice" in `resources/licenses.md`: create `LICENSE` from the official text, set the manifest `license` field, and update the README section.
4. If the user picks "No license for now", omit the license section and mention it in the final message.

Never pick a license on the user's behalf and never change an existing license without explicit confirmation. Creating `LICENSE` or editing the manifest follows the user's choice only.

### 4. Draft

- Read each chosen template, fill the skeleton using data from step 1 and the license from step 3.
- Document exposed components concretely (for example, list available section templates, CLI flags and exit codes, plugin skills/rules, or validator checks) rather than summarizing them in a single generic bullet.
- Add 3 to 5 clickable badges in `title-badges` following `resources/badges.md` (never invent `OWNER/REPO` or unconfigured services), and an optional Table of Contents after the description when the README has 6 or more `##` headings.
- Remove any section you cannot fill with real information instead of leaving a placeholder.
- When a README already exists, update outdated sections in place and keep valuable content.
- Language: English by default; produce a French version only if asked, as `README.fr.md`.

### 5. Validate

Run from the repository root using `scripts/validate_readme.py` relative to this `SKILL.md` directory:

```bash
python3 scripts/validate_readme.py README.md --root .
```

The plugin also ships a `PostToolUse` + `Stop` lifecycle hook (`hooks.json` / `hooks/readme_guard.py`) that automatically validates any modified README at the end of a turn.

For CI or strict checks, pass `--strict` (exit `1` on warnings too). For monorepos, pass `--recursive --root .` to validate every `README.md` against its local package manifest while resolving relative links across the repository.

Supported command checks cover `npm`/`pnpm`/`yarn`/`bun`, `make`, `uv`/`poetry`, `cargo run --bin/--example`, `python -m`, `just`, `task`, `deno task`, and `go run ./`, plus prerequisite version alignment and ASCII project-tree verification. Requires Python 3.9+ (Python 3.11+ for TOML manifests; older versions emit an explicit `toml-unavailable` warning).

Fix every `error` and review each `warning`. The script never executes README commands and never fetches external URLs. Exit codes: `0` clean, `1` errors found (or warnings with `--strict`), `2` usage or I/O error. Then confirm the quality bar in `resources/checklist.md`.
