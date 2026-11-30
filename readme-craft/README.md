# README Craft

An Antigravity plugin that writes and updates README files from real repository data, then validates them.

## Features

- `readme-writer` skill: analyze the repo, pick sections by project type, draft, validate.
- Original, modular section templates (inspired by the approach of [readme.so](https://readme.so)).
- `validate_readme.py`: checks relative links, anchors, cited commands and leftover placeholders.
- Always-on rule that triggers the skill whenever a README is involved.

## Prerequisites

- Python 3.11+ (uses stdlib `tomllib`; no third-party dependencies)

## Installation

Place this folder in `~/.gemini/config/plugins/readme-craft/` (a symlink works while developing), then enable it from the Customizations page.

## Usage

Ask the agent, for example: "Write a README for this project". To validate manually:

```bash
python3 skills/readme-writer/scripts/validate_readme.py README.md --root .
```

The validator never executes README commands and never fetches external URLs. Exit codes: `0` clean, `1` errors, `2` usage or I/O error.

## Testing

```bash
cd skills/readme-writer/scripts
python3 -m unittest discover -s tests -v
```

## Project Structure

```text
readme-craft/
├── plugin.json
├── README.md
├── LICENSE
├── assets/logo.svg
├── rules/AGENTS.md
└── skills/readme-writer/
    ├── SKILL.md
    ├── resources/
    └── scripts/
```

## License

Distributed under the MIT license. See [LICENSE](LICENSE) for details.
