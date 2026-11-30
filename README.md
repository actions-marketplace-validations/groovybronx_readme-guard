# README Craft

[![CI](https://github.com/groovybronx/readme-craft/actions/workflows/ci.yml/badge.svg)](https://github.com/groovybronx/readme-craft/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)

An Antigravity plugin that writes, updates, and validates project `README.md` files from real repository data.

Inspired by the modular-section approach of [readme.so](https://readme.so), it inspects your project manifests, selects the right sections for your project type, resolves missing licenses interactively, and verifies links, anchors, commands, and placeholders before finishing.

## Table of Contents

- [Features](#features)
- [Generated README Sections](#generated-readme-sections)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Contributing](#contributing)
- [License](#license)

## Features

- **`readme-writer` skill**: Five-step workflow (analyze, choose sections, resolve license, draft, validate) defined in [SKILL.md](skills/readme-writer/SKILL.md).
- **14 modular section templates**: Original Markdown skeletons in [resources/sections/](skills/readme-writer/resources/sections) covering libraries, CLIs, apps, and plugins.
- **Curated badge guide**: [resources/badges.md](skills/readme-writer/resources/badges.md) covers CI/CD, release/license, and stack/community badges (3–5 clickable badges max, real services only).
- **Interactive license resolution**: Detects missing license declarations and guides the user through [resources/licenses.md](skills/readme-writer/resources/licenses.md) without guessing.
- **Zero-execution validator**: [validate_readme.py](skills/readme-writer/scripts/validate_readme.py) checks relative links, heading anchors, cited `npm`/`pnpm`/`yarn`/`bun`/`make`/`uv`/`poetry` commands, empty sections, and leftover placeholders without executing commands or fetching external URLs.
- **Always-on rule**: [rules/AGENTS.md](rules/AGENTS.md) enforces skill-first drafting, real-data accuracy, and mandatory validation whenever a README is created or edited.

## Generated README Sections

Every generated or updated README is assembled in canonical order from general ("what is this?") to specific ("how do I contribute?"). Empty sections are omitted rather than left with placeholder text. When a README reaches 6 or more `##` headings, an optional Table of Contents is added right after the description.

### Section Catalog

| Order | Template                                                                            | Source Data                                                              | Purpose                                                            |
| :---: | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------ |
|   1   | [`title-badges`](skills/readme-writer/resources/sections/title-badges.md)           | Manifest `displayName`/`name`, `LICENSE*`, `.github/workflows/`          | Project H1 title and real status/license badges                    |
|   2   | [`description`](skills/readme-writer/resources/sections/description.md)             | Manifest `description`, entry-point code                                 | Concise 2–4 sentence summary of what it is and why it exists       |
|   3   | [`features`](skills/readme-writer/resources/sections/features.md)                   | Public modules, CLI commands, skills/rules, resources                    | Concrete list or table of capabilities implemented in the repo     |
|   4   | [`screenshots`](skills/readme-writer/resources/sections/screenshots.md)             | Image files in `docs/` or `assets/`                                      | Visual previews (skipped if no real image exists)                  |
|   5   | [`prerequisites`](skills/readme-writer/resources/sections/prerequisites.md)         | `engines`, `requires-python`, `rust-version`, `go.mod`, `.tool-versions` | Exact runtime and tool versions required                           |
|   6   | [`installation`](skills/readme-writer/resources/sections/installation.md)           | Lockfiles, manifest `bin`/`name`, plugin layout                          | Step-by-step install instructions for the real distribution method |
|   7   | [`usage`](skills/readme-writer/resources/sections/usage.md)                         | Scripts/targets, CLI `--help`, `suggestedPrompts`                        | Minimal working example first, plus flags and variations           |
|   8   | [`configuration`](skills/readme-writer/resources/sections/configuration.md)         | `.env.example`, config files, CLI flags, `rules/AGENTS.md`, `resources/` | Documented options, defaults, and customization points             |
|   9   | [`api-reference`](skills/readme-writer/resources/sections/api-reference.md)         | Exported symbols, type signatures, docstrings                            | Exact function/class signatures and minimal call examples          |
|  10   | [`testing`](skills/readme-writer/resources/sections/testing.md)                     | Test scripts and CI workflow steps                                       | Exact commands used to run the test suite                          |
|  11   | [`project-structure`](skills/readme-writer/resources/sections/project-structure.md) | Top-level directory layout (max 2 levels)                                | Annotated directory tree for non-obvious folders                   |
|  12   | [`roadmap`](skills/readme-writer/resources/sections/roadmap.md)                     | Open issues, TODOs, user-stated milestones                               | Optional checklist of completed and planned items                  |
|  13   | [`contributing`](skills/readme-writer/resources/sections/contributing.md)           | `CONTRIBUTING.md`, PR templates, lint/test scripts                       | How to propose changes and which checks to run first               |
|  14   | [`license`](skills/readme-writer/resources/sections/license.md)                     | `LICENSE*` file and manifest `license` field                             | SPDX license reference matching the repository declaration         |

### Project-Type Selection Matrix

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

## Prerequisites

- Python 3.11+ (uses stdlib `tomllib`; no third-party dependencies)

## Installation

Clone this repository into your Antigravity plugins directory (or symlink a local checkout while developing), then enable it from the Antigravity Customizations page:

```bash
git clone https://github.com/groovybronx/readme-craft.git ~/.gemini/config/plugins/readme-craft
```

## Usage

### In Antigravity

Once enabled, the plugin activates automatically on README tasks (see `suggestedPrompts` in [plugin.json](plugin.json)):

- `"Write a README for this project"`
- `"Update the README to match the current scripts and structure"`
- `"Validate the README links, anchors and cited commands"`

The agent follows the quality bar in [resources/checklist.md](skills/readme-writer/resources/checklist.md) and runs the validator before finishing.

### Running the Validator Manually

```bash
python3 skills/readme-writer/scripts/validate_readme.py README.md --root .
```

Pass `--json` for machine-readable output, `--strict` to fail on warnings as well, or `--recursive` to validate all `README.md` files in a monorepo:

```bash
python3 skills/readme-writer/scripts/validate_readme.py README.md --root . --json --strict
python3 skills/readme-writer/scripts/validate_readme.py --root . --recursive
```

Exit codes:

- `0`: no errors (warnings and info notes may still be printed unless `--strict` is set)
- `1`: one or more `error` findings (`broken-link`, `broken-anchor`, `missing-manifest`, `unknown-script`, `unknown-target`), or `warning` findings when `--strict` is set
- `2`: usage or I/O error (missing README, invalid JSON/TOML manifest)

## Configuration

- **Always-on behavior**: [rules/AGENTS.md](rules/AGENTS.md) defines five rules (`Skill-first`, `Real data only`, `Validate before finishing`, `Language`, and `No unrequested rewrites`).
- **Section templates**: Customize or extend the Markdown skeletons in [skills/readme-writer/resources/sections/](skills/readme-writer/resources/sections).
- **Badges & licenses**: Edit [skills/readme-writer/resources/badges.md](skills/readme-writer/resources/badges.md) for badge presets or [skills/readme-writer/resources/licenses.md](skills/readme-writer/resources/licenses.md) to adjust the interactive license choices.

## Testing

```bash
cd skills/readme-writer/scripts
python3 -m unittest discover -s tests -v
```

## Project Structure

```text
readme-craft/
├── plugin.json                              # Plugin manifest and suggested prompts
├── README.md                                # Plugin documentation
├── LICENSE                                  # MIT license text
├── assets/
│   └── logo.svg                             # Plugin icon
├── rules/
│   └── AGENTS.md                            # Always-on README Craft rules
└── skills/
    └── readme-writer/
        ├── SKILL.md                         # 5-step README authoring workflow
        ├── resources/
        │   ├── badges.md                    # Curated badge catalog and rules
        │   ├── checklist.md                 # Final quality checklist
        │   ├── licenses.md                  # Interactive license resolution guide
        │   └── sections/                    # 14 modular section templates
        └── scripts/
            ├── validate_readme.py           # Static README validator
            └── tests/
                └── test_validate_readme.py  # Validator unit tests
```

## Contributing

Contributions are welcome. Open an issue to discuss a change, then submit a pull request.
Run the unit test suite (`python3 -m unittest discover -s tests -v`) and validate this README with `validate_readme.py` before pushing.

## License

Distributed under the MIT license. See [LICENSE](LICENSE) for details.
