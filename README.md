<div align="center">

<img src="assets/logo.svg" alt="Readme Guard logo" width="96" />

# Readme Guard

**Write, update, and validate project READMEs from real repository data — zero invented commands, zero broken links, zero leftover placeholders.**

[![CI](https://img.shields.io/github/actions/workflow/status/groovybronx/readme-guard/ci.yml?style=for-the-badge&label=CI)](https://github.com/groovybronx/readme-guard/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=for-the-badge)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg?logo=python&logoColor=white&style=for-the-badge)](https://www.python.org/)
[![Antigravity Plugin](https://img.shields.io/badge/Antigravity-Plugin-4285F4.svg?style=for-the-badge)](https://github.com/groovybronx/readme-guard)

</div>

## Why Readme Guard?

Most generated READMEs drift out of sync with the actual codebase: they invent `npm` or `make` commands that do not exist, link to missing files or renamed headings, guess a license, or leave template placeholders behind.

Readme Guard solves this at authoring time and in CI. It inspects your repository manifests first, structures documentation **benefits-first, technical-details-second** using modular section templates, resolves missing licenses interactively, and runs a zero-execution static validator before finishing.

## Table of Contents

- [Why Readme Guard?](#why-readme-guard)
- [What You Can Do](#what-you-can-do)
- [Designed Differently](#designed-differently)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Contributing](#contributing)
- [License](#license)

## What You Can Do

### Author Product-Oriented READMEs from Real Data

- **`readme-writer` skill** ([SKILL.md](skills/readme-writer/SKILL.md)): Guides a 5-step workflow (analyze, choose sections, resolve license, draft, validate) grounded in real manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`, `plugin.json`).
- **19 modular section templates** ([resources/sections/](skills/readme-writer/resources/sections)): Covers centered hero (`title-badges`), problem framing (`why`), measured benchmarks (`proof`), use-case grouping (`use-cases`), architecture principles (`designed-differently`), setup (`prerequisites`, `installation`, `usage`), reference (`configuration`, `api-reference`, `testing`, `project-structure`), and community (`roadmap`, `contributing`, `license`, `footer-cta`), plus legacy `description` and `features`.
- **Curated badge & license guides**: [resources/badges.md](skills/readme-writer/resources/badges.md) enforces 3–5 clickable badges backed by real files (`for-the-badge` hero style by default), and [resources/licenses.md](skills/readme-writer/resources/licenses.md) resolves missing license declarations interactively without guessing.

### Catch Broken Links, Commands & Placeholders Automatically

- **Zero-execution static validator** ([validate_readme.py](skills/readme-writer/scripts/validate_readme.py)): Verifies relative links (inline, reference, HTML `<img>`/`<a>`), same-file and cross-file heading anchors, cited commands (`npm`, `pnpm`, `yarn`, `bun`, `make`, `uv`, `poetry`, `cargo`, `python -m`, `just`, `task`, `deno task`, `go run`), prerequisite versions, ASCII project trees, empty sections, and leftover placeholders.
- **Automatic Antigravity turn hooks** ([hooks.json](hooks.json) / [hooks/readme_guard.py](hooks/readme_guard.py)): Tracks modified README files during `PostToolUse` and validates them automatically on `Stop` before the agent finishes.
- **CI & pre-commit integration**: Run the same validator outside Antigravity with [action.yml](action.yml) or [.pre-commit-hooks.yaml](.pre-commit-hooks.yaml), including `--recursive` monorepo support and `--strict` mode.

## Designed Differently

- **Benefits-first, tech-second structure**: Leads with a centered hero, the problem solved (`Why`), and concrete workflows (`What You Can Do`) before installation and internals.
- **Zero-execution safety**: Never executes README shell commands and never fetches external URLs—command verification parses manifests and Makefiles statically.
- **Zero third-party runtime dependencies**: Runs on Python 3.9+ standard library only (Python 3.11+ enables native `tomllib` for `pyproject.toml` and `Cargo.toml`; older versions emit an explicit `toml-unavailable` warning).
- **Real data only**: Enforced by [rules/AGENTS.md](rules/AGENTS.md) (`Skill-first` and `Real data only`) and verified against [resources/checklist.md](skills/readme-writer/resources/checklist.md).

## Prerequisites

- **Python 3.9+** (stdlib only; **Python 3.11+** is required for `pyproject.toml` and `Cargo.toml` checks via `tomllib`, otherwise `toml-unavailable` is reported)

## Installation

Clone this repository into your Antigravity plugins directory (or symlink a local checkout while developing), then enable it from the Antigravity Customizations page:

```bash
git clone https://github.com/groovybronx/readme-guard.git ~/.gemini/config/plugins/readme-guard
```

## Usage

### In Antigravity

Once enabled, the plugin activates automatically on README tasks (declared in [plugin.json](plugin.json)):

- `"Write a README for this project"`
- `"Update the README to match the current scripts and structure"`
- `"Validate the README links, anchors and cited commands"`

### Running the Validator Manually

```bash
python3 skills/readme-writer/scripts/validate_readme.py README.md --root .
```

Pass `--json` for machine-readable output, `--strict` to fail on warnings too, or `--recursive` to validate every `README.md` in a monorepo:

```bash
python3 skills/readme-writer/scripts/validate_readme.py README.md --root . --json --strict
python3 skills/readme-writer/scripts/validate_readme.py --root . --recursive
```

Exit codes:

- `0`: clean (no errors; warnings/info notes may still print unless `--strict` is set)
- `1`: one or more `error` findings (`broken-link`, `broken-anchor`, `missing-manifest`, `unknown-script`, `unknown-target`, `missing-path`), or `warning` findings (`empty-section`, `license-undeclared`, `missing-description`, `missing-license`, `missing-title`, `missing-usage`, `module-not-found`, `placeholder`, `prerequisite-mismatch`, `stale-tree-entry`, `toml-unavailable`, `too-many-badges`, `undefined-reference`, `unlinked-badge`, `unparsable-command`) when `--strict` is set
- `2`: usage or I/O error (missing README, invalid JSON/TOML manifest, unexpected runtime error)

### Pre-commit Hook

Add to `.pre-commit-config.yaml` in any repository:

```yaml
repos:
  - repo: https://github.com/groovybronx/readme-guard
    rev: v1.1.0
    hooks:
      - id: validate-readme
```

### GitHub Action

Add to a workflow in `.github/workflows/`:

```yaml
- uses: actions/checkout@v4
- uses: groovybronx/readme-guard@v1.1.0
  with:
    strict: "true"
    recursive: "true"
```

## Configuration

- **Always-on rules**: [rules/AGENTS.md](rules/AGENTS.md) enforces `Skill-first` drafting and `Real data only` accuracy.
- **Validation hooks**: [hooks.json](hooks.json) configures `readme-guard-track` (`PostToolUse`) and `readme-guard-validate` (`Stop`).
- **Section templates**: Customize or extend the Markdown skeletons in [skills/readme-writer/resources/sections/](skills/readme-writer/resources/sections).
- **Badges & licenses**: Edit [skills/readme-writer/resources/badges.md](skills/readme-writer/resources/badges.md) or [skills/readme-writer/resources/licenses.md](skills/readme-writer/resources/licenses.md).

## Testing

```bash
python3 -m unittest discover -s skills/readme-writer/scripts/tests -v
python3 -m unittest discover -s hooks/tests -v
```

## Project Structure

```text
readme-guard/
├── plugin.json                              # Plugin manifest and suggested prompts
├── hooks.json                               # PostToolUse + Stop validation hooks
├── action.yml                               # Composite GitHub Action
├── .pre-commit-hooks.yaml                   # Pre-commit hook definition
├── release-please-config.json               # Release Please configuration
├── ruff.toml                                # Ruff lint/format configuration
├── mypy.ini                                 # Mypy strict type-check configuration
├── README.md                                # Plugin documentation
├── LICENSE                                  # MIT license text
├── SECURITY.md                              # Vulnerability disclosure policy
├── .github/                                 # CI, Release Please, CODEOWNERS, Dependabot
├── assets/
│   └── logo.svg                             # Plugin icon
├── hooks/
│   ├── readme_guard.py                      # PostToolUse tracker & Stop validator
│   └── tests/
│       └── test_readme_guard.py             # Hook unit tests
├── rules/
│   └── AGENTS.md                            # Always-on Readme Guard rules
└── skills/
    └── readme-writer/
        ├── SKILL.md                         # 5-step README authoring workflow
        ├── resources/
        │   ├── badges.md                    # Curated badge catalog and rules
        │   ├── checklist.md                 # Final quality checklist
        │   ├── licenses.md                  # Interactive license resolution guide
        │   └── sections/                    # 19 modular section templates
        └── scripts/
            ├── validate_readme.py           # Static README validator
            └── tests/
                └── test_validate_readme.py  # Validator unit tests
```

## Contributing

Contributions are welcome. Open an issue to discuss a change, then submit a pull request.
Run both unit test suites (`python3 -m unittest discover -s skills/readme-writer/scripts/tests -v` and `python3 -m unittest discover -s hooks/tests -v`) and validate this README with `validate_readme.py` before pushing.

## License

Distributed under the MIT license. See [LICENSE](LICENSE) for details.

<div align="center">

**[Get Started](#installation)** · **[Contributing](#contributing)** · **[License](LICENSE)**

</div>
