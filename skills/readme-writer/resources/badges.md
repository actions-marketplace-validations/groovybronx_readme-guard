# README Badges Guide

Badges summarize project status, distribution, and stack at a glance. Every badge added to a README must reflect real files, workflows, or published packages in the repository — never invent `OWNER/REPO`, registries, or unconfigured services.

## Best Practices

- **Keep it concise**: include **3 to 5 badges** maximum inside the centered hero block under the H1 title and tagline so the value proposition stays above the fold.
- **Make every badge clickable**: wrap each badge image in a Markdown link to its source (`[![Label](badge-url)](target-url)`).
- **Avoid permanent red badges**: omit badges for failing, unmaintained, or unconfigured services.
- **Consistent style**: pick one Shields.io style across the row — prefer `style=for-the-badge` for the centered product hero (append `?style=for-the-badge`, or `&style=for-the-badge` when query parameters like `?logo=...` are already present), or use `flat` / `flat-square` consistently.

## 1. Project Status & CI/CD

| Badge                   | Source to Verify in Repo                                                                 | Markdown Snippet                                                                                                                                  |
| ----------------------- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| GitHub Actions CI       | `.github/workflows/<file>.yml` + `OWNER/REPO` from `git remote` or manifest `repository` | `[![CI](https://github.com/OWNER/REPO/actions/workflows/<file>.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/<file>.yml)`       |
| Test Coverage (Codecov) | `codecov.yml` or Codecov upload step in CI                                               | `[![Coverage](https://codecov.io/gh/OWNER/REPO/branch/main/graph/badge.svg)](https://codecov.io/gh/OWNER/REPO)`                                   |
| OpenSSF Scorecard       | `.github/workflows/*scorecard*.yml`                                                      | `[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/OWNER/REPO/badge)](https://scorecard.dev/viewer/?uri=github.com/OWNER/REPO)` |

## 2. Version, License & Distribution

| Badge                   | Source to Verify in Repo                                   | Markdown Snippet                                                                                                                                                                 |
| ----------------------- | ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| License (local)         | `LICENSE*` file or manifest `license`                      | `[![License](https://img.shields.io/badge/license-<SPDX>-blue.svg)](LICENSE)`                                                                                                    |
| License (GitHub)        | `LICENSE*` + `OWNER/REPO`                                  | `[![License](https://img.shields.io/github/license/OWNER/REPO)](LICENSE)`                                                                                                        |
| GitHub Release          | Published releases on `OWNER/REPO`                         | `[![Release](https://img.shields.io/github/v/release/OWNER/REPO)](https://github.com/OWNER/REPO/releases)`                                                                       |
| npm Version / Downloads | `package.json` (`private` is not `true`, published on npm) | `[![npm](https://img.shields.io/npm/v/<pkg>)](https://www.npmjs.com/package/<pkg>)` / `[![Downloads](https://img.shields.io/npm/dm/<pkg>)](https://www.npmjs.com/package/<pkg>)` |
| PyPI Version            | `pyproject.toml` (published on PyPI)                       | `[![PyPI](https://img.shields.io/pypi/v/<pkg>)](https://pypi.org/project/<pkg>/)`                                                                                                |
| Crates.io Version       | `Cargo.toml` (published on crates.io)                      | `[![Crates.io](https://img.shields.io/crates/v/<crate>)](https://crates.io/crates/<crate>)`                                                                                      |

## 3. Tech Stack, Community & Support

| Badge                 | Source to Verify in Repo                                                       | Markdown Snippet                                                                                                         |
| --------------------- | ------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------ |
| Runtime / Language    | `requires-python`, `engines`, `go.mod`, `rust-version`, `Dockerfile`           | `[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)` |
| Community / Docs      | Real URL in `README.md`, `plugin.json`, or `package.json` (`homepage`, `bugs`) | `[![Docs](https://img.shields.io/badge/docs-online-brightgreen.svg)](<docs-url>)`                                        |
| Sponsoring            | `.github/FUNDING.yml`                                                          | `[![Sponsor](https://img.shields.io/github/sponsors/OWNER?logo=githubsponsors)](https://github.com/sponsors/OWNER)`      |
| Contributions Welcome | `CONTRIBUTING.md`                                                              | `[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)`                            |
