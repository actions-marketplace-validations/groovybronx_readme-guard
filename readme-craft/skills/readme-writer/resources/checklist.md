# README Quality Checklist

- [ ] The first screen answers: what is it, why does it exist, how do I install and use it.
- [ ] Every command appears in a real script, Makefile target, or manifest entry.
- [ ] Every relative link and image points to an existing file; every `#anchor` matches a heading.
- [ ] No placeholder text remains (`TODO`, `your-username`, `<project-name>`).
- [ ] Badges (3 to 5 max) are clickable, use a consistent style, and point only to services/workflows the project actually uses (`resources/badges.md`).
- [ ] The license section matches the `LICENSE` file.
- [ ] Prerequisites list exact tool versions when the manifest declares them.
- [ ] Exposed components (templates, CLI flags, exit codes, plugin skills/rules, validator checks) are explicitly documented rather than summarized generically.
- [ ] Sections are ordered from general to specific; empty sections are removed.
- [ ] Language is English unless the user asked otherwise.
- [ ] `validate_readme.py` reports zero errors.
