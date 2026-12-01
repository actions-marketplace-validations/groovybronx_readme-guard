---
name: readme-writer
description: Create or update a project README from real repository data using modular section templates, then validate it (relative links, anchors, cited commands, placeholders). Use whenever the user asks to write, rewrite, improve, update, or review a README.md. Don't use for general documentation sites or API docs generators.
---

# README Writer

Inspired by the modular-section approach of readme.so: a README is a list of well-chosen sections, ordered from "what is this" to "how do I contribute". All content below is original.

## Workflow

### 1. Analyze the repository

Read, when present: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`, `plugin.json`, `skills/*/SKILL.md`, `rules/AGENTS.md`, `hooks.json`, `LICENSE*`, `.github/workflows/*`, `.github/FUNDING.yml`, `assets/` / `docs/` (logos, screenshots, benchmark charts), resource/template directories (`resources/`, `templates/`, `schemas/`), and the top-level directory layout. Extract:

- project name, purpose, core problem solved, repository URL (`repository` field or git remote), and project type (library, CLI, app, plugin);
- real install, build, run, and test commands (from scripts/targets, never invented);
- exposed components (skills, rules, CLI flags/exit codes, MCP tools, section templates, schemas, or checks);
- architectural principles, measured benchmarks/charts in `docs/`, license identifier, and existing README content to preserve.

### 2. Choose the sections

Structure the README **benefits-first, technical-details-second** so a reader immediately understands the value before diving into setup and internals. Templates live in `resources/sections/`. Pick by project type:

| Section template                         | Library  |   CLI    |   App    |  Plugin  |
| ---------------------------------------- | :------: | :------: | :------: | :------: |
| `title-badges` (centered hero)           |    ✔     |    ✔     |    ✔     |    ✔     |
| `why`                                    |    ✔     |    ✔     |    ✔     |    ✔     |
| `proof` (benchmarks/charts in `docs/`)   | optional | optional | optional | optional |
| `use-cases` (replaces flat `features`)   |    ✔     |    ✔     |    ✔     |    ✔     |
| `designed-differently`                   |    ✔     |    ✔     |    ✔     |    ✔     |
| `screenshots`                            |          |          |    ✔     |    ✔     |
| `prerequisites`, `installation`, `usage` |    ✔     |    ✔     |    ✔     |    ✔     |
| `configuration`                          |          |    ✔     |    ✔     |    ✔     |
| `api-reference`                          |    ✔     |          |          |          |
| `testing`                                |    ✔     |    ✔     |    ✔     |    ✔     |
| `project-structure`                      |          |          |    ✔     |    ✔     |
| `roadmap`                                | optional | optional | optional | optional |
| `contributing`, `license`, `footer-cta`  |    ✔     |    ✔     |    ✔     |    ✔     |

Final order:

1. **Centered hero** (`title-badges`): `<div align="center">` with optional logo + `# <Project Name>` (blank lines around it) + tagline + 3–5 `for-the-badge` badges.
2. **Why `<Project Name>`?** (`why`): the concrete problem solved before technical details (and optional Table of Contents when the README has 6 or more `##` headings).
3. **Built for Efficiency / Proof** (`proof`, optional): measured metrics or charts when present in `docs/`.
4. **What You Can Do** (`use-cases`): capabilities grouped by concrete user workflows/use cases (prefer this over a flat `features` list).
5. **Designed Differently** (`designed-differently`): core architectural principles.
6. **Screenshots** (`screenshots`, optional for App/Plugin): visual previews when real images exist.
7. **Get Started & Try It** (`prerequisites`, `installation`, `usage`): prerequisites, 1-block installation, and minimal working examples.
8. **Reference & Community** (`configuration`, `api-reference`, `testing`, `project-structure`, `roadmap`, `contributing`, `license`, `footer-cta`): technical reference, contribution guide, license, and centered footer CTA.

### 3. Resolve the license

Applies when the README needs a license section but the repository declares none (no `LICENSE*`/`COPYING*` file and no `license` manifest field).

1. Read `resources/licenses.md`.
2. Ask the user with `ask_question`, one question, with the options from that file. Put the best fit for the project type first as "(Recommended)" and always include "No license for now".
3. Apply the choice as described in "Applying the choice" in `resources/licenses.md`: create `LICENSE` from the official text, set the manifest `license` field, and update the README section.
4. If the user picks "No license for now", omit the license section and mention it in the final message.

Never pick a license on the user's behalf and never change an existing license without explicit confirmation. Creating `LICENSE` or editing the manifest follows the user's choice only.

### 4. Draft

- Read each chosen template, fill the skeleton using data from step 1 and the license from step 3.
- Document exposed components concretely (for example, list available section templates, CLI flags and exit codes, plugin skills/rules, MCP tools, or validator checks) grouped under real use cases in `use-cases` rather than a generic bullet list.
- Build the centered hero in `title-badges` (`<div align="center">` with optional logo, blank lines around `# <Project Name>`, a plain/bold tagline, and 3 to 5 clickable `for-the-badge` badges following `resources/badges.md` — never invent `OWNER/REPO` or unconfigured services), and add an optional Table of Contents after `why` when the README has 6 or more `##` headings.
- Remove any section you cannot fill with real information instead of leaving a placeholder (omit `proof` if no real metrics/charts exist, and omit `<img>` in `title-badges` if no logo exists).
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
