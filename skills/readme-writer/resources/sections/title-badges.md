Source: project name from the manifest (`displayName` or `name`), optional logo (`logo` in `plugin.json` or image in `assets/`/`docs/`), one-line value proposition, and badges from CI files, license (`LICENSE*` file or manifest `license`), runtime versions, and repository metadata. Follow `resources/badges.md` (3 to 5 clickable `for-the-badge` badges max, real services only). Keep blank lines around `# <Project Name>` inside `<div align="center">` so CommonMark parses the H1 heading, and write the tagline as plain/bold Markdown (not `<p>` tags) so it satisfies the intro check.

```markdown
<div align="center">

<img src="<logo-path>" alt="<Project Name> logo" width="96" />

# <Project Name>

**<One-line value proposition: what it does and why it matters.>**

[![License](https://img.shields.io/badge/license-<SPDX>-blue.svg?style=for-the-badge)](LICENSE)
<!-- Add up to 2-4 more clickable badges (CI, version, runtime, contributing) only when backed by real repo files; see resources/badges.md -->

</div>
```
