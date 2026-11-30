# License Choices

Offer these options with `ask_question` when the repository declares no license (no `LICENSE*`/`COPYING*` file and no `license` field in the manifest). Put the option that best fits the project type first, prefixed with "(Recommended)". Always include "No license for now" and let the user pick "Other".

| SPDX id            | In one line                                                           | Good default for                                  |
| ------------------ | --------------------------------------------------------------------- | ------------------------------------------------- |
| `MIT`              | Very permissive: reuse allowed, keep the copyright notice.            | Libraries, small tools, plugins, demos            |
| `Apache-2.0`       | Permissive plus an explicit patent grant.                             | Libraries or SDKs from companies, larger projects |
| `BSD-3-Clause`     | Permissive, forbids using the author's name for endorsement.          | Academic or research code                         |
| `MPL-2.0`          | Weak copyleft: changes to MPL files must stay open, the rest is free. | Libraries that want improvements shared back      |
| `GPL-3.0-only`     | Strong copyleft: derivatives must be GPL as well.                     | Apps that must stay open source                   |
| `AGPL-3.0-only`    | GPL plus network use counts as distribution.                          | Self-hosted services and SaaS back-ends           |
| `Unlicense`        | Public domain dedication.                                             | Snippets and examples                             |
| No license for now | All rights reserved by default; others may not reuse the code.        | Private or undecided projects                     |

## Applying the choice

1. Write the official license text to a `LICENSE` file at the repository root. Take it from the SPDX source (`https://spdx.org/licenses/<SPDX id>.txt`) or the project's own copy, never from memory. If the text cannot be fetched, stop and tell the user instead of improvising.
2. Fill the placeholders (year, copyright holder) from the manifest author or `git config user.name`; ask the user if neither exists.
3. Set the `license` field in `package.json` or `[project] license` in `pyproject.toml` when the manifest exists, using the SPDX id.
4. Update the README license section (`resources/sections/license.md`) to name the same license and link `LICENSE`.
5. Do not choose a license on the user's behalf and do not change an existing license without explicit confirmation.
