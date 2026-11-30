---
name: readme-writer
description: Create or update a project README from real repository data using modular section templates, then validate it (relative links, anchors, cited commands, placeholders). Use whenever the user asks to write, rewrite, improve, update, or review a README.md. Don't use for general documentation sites or API docs generators.
---

# README Writer

Inspired by the modular-section approach of readme.so: a README is a list of well-chosen sections, ordered from "what is this" to "how do I contribute". All content below is original.

## Workflow

### 1. Analyze the repository

Read, when present: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`, `LICENSE*`, CI files, and the top-level directory layout. Extract:

- project name, purpose, and project type (library, CLI, app, plugin);
- real install, build, run, and test commands (from scripts/targets, never invented);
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

Final order: title, description, features, screenshots, prerequisites, installation, usage, configuration, API reference, testing, project structure, roadmap, contributing, license.

### 3. Resolve the license

Applies when the README needs a license section but the repository declares none (no `LICENSE*`/`COPYING*` file and no `license` manifest field).

1. Read `resources/licenses.md`.
2. Ask the user with `ask_question`, one question, with the options from that file. Put the best fit for the project type first as "(Recommended)" and always include "No license for now".
3. Apply the choice as described in "Applying the choice" in `resources/licenses.md`: create `LICENSE` from the official text, set the manifest `license` field, and update the README section.
4. If the user picks "No license for now", omit the license section and mention it in the final message.

Never pick a license on the user's behalf and never change an existing license without explicit confirmation. Creating `LICENSE` or editing the manifest follows the user's choice only.

### 4. Draft

- Read each chosen template, fill the skeleton using data from step 1 and the license from step 3.
- Remove any section you cannot fill with real information instead of leaving a placeholder.
- When a README already exists, update outdated sections in place and keep valuable content.
- Language: English by default; produce a French version only if asked, as `README.fr.md`.

### 5. Validate

Run from the repository root:

```bash
python3 <plugin>/skills/readme-writer/scripts/validate_readme.py README.md --root .
```

Fix every `error` and review each `warning`. The script never executes README commands and never fetches external URLs. Exit codes: `0` clean, `1` errors found, `2` usage or I/O error. Then confirm the quality bar in `resources/checklist.md`.
