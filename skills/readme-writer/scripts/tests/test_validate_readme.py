"""Unit tests for validate_readme.py (stdlib unittest, fake repos in temp dirs)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import validate_readme as vr  # noqa: E402

GOOD_HEAD = "# Demo\n\nA demo project.\n\n## Usage\n\nRun it.\n\n## License\n\nMIT\n"


class ValidateReadmeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_readme(self, body: str) -> list[vr.Finding]:
        readme = self.root / "README.md"
        readme.write_text(body, encoding="utf-8")
        return vr.validate(readme, self.root)

    def codes(self, body: str, severity: str | None = None) -> list[str]:
        return [f.code for f in self.run_readme(body) if severity is None or f.severity == severity]

    def test_clean_readme_has_no_errors(self) -> None:
        self.assertEqual(self.codes(GOOD_HEAD, "error"), [])

    def test_relative_link_valid_and_broken(self) -> None:
        (self.root / "docs.md").write_text("x", encoding="utf-8")
        self.assertEqual(self.codes(GOOD_HEAD + "[ok](docs.md)\n", "error"), [])
        self.assertIn("broken-link", self.codes(GOOD_HEAD + "[bad](nope.md)\n"))

    def test_anchor_valid_and_invalid_with_accents(self) -> None:
        body = GOOD_HEAD + "## Café & thé\n\n[a](#café--thé) [b](#missing)\n"
        errors = self.codes(body, "error")
        self.assertEqual(errors, ["broken-anchor"])

    def test_external_links_listed_not_fetched(self) -> None:
        self.assertIn("external-link", self.codes(GOOD_HEAD + "[x](https://example.invalid)\n", "info"))

    def test_npm_script_existing_and_missing(self) -> None:
        (self.root / "package.json").write_text('{"scripts": {"build": "x"}}', encoding="utf-8")
        ok = GOOD_HEAD + "```bash\nnpm run build\n```\n"
        bad = GOOD_HEAD + "```bash\nnpm run deploy\n```\n"
        self.assertEqual(self.codes(ok, "error"), [])
        self.assertEqual(self.codes(bad, "error"), ["unknown-script"])

    def test_npm_without_manifest(self) -> None:
        self.assertEqual(self.codes(GOOD_HEAD + "```sh\nnpm run build\n```\n", "error"), ["missing-manifest"])

    def test_make_target_existing_and_missing(self) -> None:
        (self.root / "Makefile").write_text("build:\n\techo hi\n", encoding="utf-8")
        self.assertEqual(self.codes(GOOD_HEAD + "```bash\nmake build\n```\n", "error"), [])
        self.assertEqual(self.codes(GOOD_HEAD + "```bash\nmake ship\n```\n", "error"), ["unknown-target"])

    def test_invalid_package_json_raises(self) -> None:
        (self.root / "package.json").write_text("{not json", encoding="utf-8")
        with self.assertRaises(vr.ValidationError):
            self.run_readme(GOOD_HEAD + "```bash\nnpm run build\n```\n")

    def test_invalid_package_json_with_license_section_raises(self) -> None:
        (self.root / "package.json").write_text("{not json", encoding="utf-8")
        with self.assertRaises(vr.ValidationError):
            self.run_readme(GOOD_HEAD)

    def test_make_without_makefile(self) -> None:
        self.assertEqual(self.codes(GOOD_HEAD + "```bash\nmake build\n```\n", "error"), ["missing-manifest"])

    def test_pyproject_scripts_uv_run(self) -> None:
        (self.root / "pyproject.toml").write_text('[project.scripts]\ncli = "pkg:main"\n', encoding="utf-8")
        ok = GOOD_HEAD + "```bash\nuv run cli\n```\n"
        unknown = GOOD_HEAD + "```bash\nuv run other\n```\n"
        self.assertEqual(self.codes(ok, "info"), [])
        self.assertIn("unverifiable-command", self.codes(unknown, "info"))

    def test_bun_run_binary_is_not_an_error(self) -> None:
        (self.root / "package.json").write_text('{"scripts": {}}', encoding="utf-8")
        body = "# T\n\nIntro.\n\n```bash\nbun run tsc --noEmit\n```\n" + "\n## Usage\n\nx\n\n## License\n\nMIT\n"
        self.assertEqual(self.codes(body, "error"), [])

    def test_line_continuation_is_one_command(self) -> None:
        (self.root / "LICENSE").write_text("MIT", encoding="utf-8")
        body = "# T\n\nIntro.\n\n```bash\nclaude mcp add x \\\n  --url y\n```\n" + "\n## Usage\n\nx\n\n## License\n\nMIT\n"
        self.assertEqual(self.codes(body, "warning"), [])

    def test_french_headings_are_accepted(self) -> None:
        (self.root / "LICENSE").write_text("MIT", encoding="utf-8")
        body = "# Titre\n\nIntro.\n\n## Utilisation\n\nx\n\n## Licence\n\nMIT\n"
        self.assertEqual(self.codes(body, "warning"), [])

    def test_license_section_without_declaration_warns(self) -> None:
        body = "# T\n\nIntro.\n\n## Usage\n\nx\n\n## License\n\nMIT\n"
        self.assertIn("license-undeclared", self.codes(body, "warning"))
        (self.root / "LICENSE").write_text("MIT", encoding="utf-8")
        self.assertNotIn("license-undeclared", self.codes(body, "warning"))

    def test_license_field_in_package_json_counts(self) -> None:
        (self.root / "package.json").write_text('{"license": "MIT", "scripts": {}}', encoding="utf-8")
        body = "# T\n\nIntro.\n\n## Usage\n\nx\n\n## License\n\nMIT\n"
        self.assertNotIn("license-undeclared", self.codes(body, "warning"))

    def test_undocumented_script_reported_as_info(self) -> None:
        (self.root / "package.json").write_text('{"scripts": {"dev": "x", "clean": "y"}}', encoding="utf-8")
        body = "# T\n\nIntro.\n\n## Usage\n\n`npm run dev`\n\n## License\n\nMIT\n"
        infos = [f for f in self.run_readme(body) if f.code == "undocumented-script"]
        self.assertEqual(len(infos), 1)
        self.assertIn("clean", infos[0].message)

    def test_placeholders_detected(self) -> None:
        self.assertIn("placeholder", self.codes(GOOD_HEAD + "TODO write more\n", "warning"))
        self.assertIn("placeholder", self.codes(GOOD_HEAD + "git clone <repository-url>\n", "warning"))
        self.assertIn("placeholder", self.codes(GOOD_HEAD + "License: <SPDX>\n", "warning"))
        self.assertNotIn("placeholder", self.codes(GOOD_HEAD + "<details><summary>More</summary><br></details>\n", "warning"))
        self.assertNotIn("placeholder", self.codes(GOOD_HEAD + "See <https://example.com> and `Array<string>`.\n", "warning"))

    def test_empty_section_warned(self) -> None:
        (self.root / "LICENSE").write_text("MIT", encoding="utf-8")
        body = "# T\n\nIntro.\n\n## Features\n\n## Usage\n\nRun it.\n\n## License\n\nMIT\n"
        self.assertIn("empty-section", self.codes(body, "warning"))
        with_code = "# T\n\nIntro.\n\n## Usage\n\n```bash\necho hi\n```\n\n## License\n\nMIT\n"
        self.assertNotIn("empty-section", self.codes(with_code, "warning"))
        with_h3 = "# T\n\nIntro.\n\n## Usage\n\n### CLI\n\nRun it.\n\n## License\n\nMIT\n"
        self.assertNotIn("empty-section", self.codes(with_h3, "warning"))

    def test_license_field_in_pyproject_counts(self) -> None:
        (self.root / "pyproject.toml").write_text('[project]\nname = "demo"\nlicense = {text = "MIT"}\n', encoding="utf-8")
        body = "# T\n\nIntro.\n\n## Usage\n\nx\n\n## License\n\nMIT\n"
        self.assertNotIn("license-undeclared", self.codes(body, "warning"))

    def test_unlinked_and_too_many_badges_warned(self) -> None:
        (self.root / "LICENSE").write_text("MIT", encoding="utf-8")
        unlinked = "# T\n\n![License](https://img.shields.io/badge/license-MIT-blue.svg)\n\nIntro.\n\n## Usage\n\nx\n\n## License\n\nMIT\n"
        self.assertIn("unlinked-badge", self.codes(unlinked, "warning"))
        six_badges = "\n".join(
            f"[![B{i}](https://img.shields.io/badge/b-{i}-blue.svg)](LICENSE)" for i in range(6)
        )
        many = f"# T\n\n{six_badges}\n\nIntro.\n\n## Usage\n\nx\n\n## License\n\nMIT\n"
        self.assertIn("too-many-badges", self.codes(many, "warning"))
        self.assertNotIn("unlinked-badge", self.codes(many, "warning"))

    def test_missing_sections_warned(self) -> None:
        codes = self.codes("# Only title\n", "warning")
        self.assertIn("missing-license", codes)
        self.assertIn("missing-usage", codes)

    def test_commands_are_never_executed(self) -> None:
        marker = self.root / "PWNED"
        self.run_readme(GOOD_HEAD + f"```bash\ntouch {marker}\n```\n")
        self.assertFalse(marker.exists())

    def test_missing_readme_raises(self) -> None:
        with self.assertRaises(vr.ValidationError):
            vr.validate(self.root / "absent.md", self.root)

    def test_main_exit_codes(self) -> None:
        readme = self.root / "README.md"
        readme.write_text(GOOD_HEAD, encoding="utf-8")
        self.assertEqual(vr.main([str(readme), "--root", str(self.root)]), 0)
        self.assertEqual(vr.main([str(readme), "--root", str(self.root), "--json"]), 0)
        readme.write_text(GOOD_HEAD + "[bad](nope.md)\n", encoding="utf-8")
        self.assertEqual(vr.main([str(readme), "--root", str(self.root)]), 1)
        self.assertEqual(vr.main([str(self.root / "absent.md")]), 2)

    def test_inline_code_links_are_ignored(self) -> None:
        (self.root / "LICENSE").write_text("MIT", encoding="utf-8")
        body = "# T\n\nIntro with `[example](nope.md)` inline.\n\n## Usage\n\nx\n\n## License\n\nMIT\n"
        self.assertEqual(self.codes(body, "error"), [])

    def test_owner_repo_placeholder_detected(self) -> None:
        self.assertIn(
            "placeholder",
            self.codes(GOOD_HEAD + "[![CI](https://github.com/OWNER/REPO/badge.svg)](https://github.com/OWNER/REPO)\n", "warning"),
        )

    def test_pnpm_and_yarn_direct_scripts(self) -> None:
        (self.root / "package.json").write_text('{"scripts": {"build": "x"}}', encoding="utf-8")
        ok = GOOD_HEAD + "```bash\npnpm build\nyarn build\nyarn tsc\n```\n"
        bad = GOOD_HEAD + "```bash\npnpm deploy\n```\n"
        self.assertEqual(self.codes(ok, "error"), [])
        self.assertEqual(self.codes(bad, "error"), ["unknown-script"])

    def test_license_field_in_cargo_toml_counts(self) -> None:
        (self.root / "Cargo.toml").write_text('[package]\nname = "demo"\nlicense = "MIT"\n', encoding="utf-8")
        body = "# T\n\nIntro.\n\n## Usage\n\nx\n\n## License\n\nMIT\n"
        self.assertNotIn("license-undeclared", self.codes(body, "warning"))
        (self.root / "Cargo.toml").write_text("[package\n", encoding="utf-8")
        with self.assertRaises(vr.ValidationError):
            self.run_readme(body)

    def test_strict_flag_fails_on_warnings(self) -> None:
        readme = self.root / "README.md"
        readme.write_text(GOOD_HEAD, encoding="utf-8")
        self.assertEqual(vr.main([str(readme), "--root", str(self.root), "--strict"]), 1)
        (self.root / "LICENSE").write_text("MIT", encoding="utf-8")
        self.assertEqual(vr.main([str(readme), "--root", str(self.root), "--strict"]), 0)

    def test_recursive_monorepo_validation(self) -> None:
        (self.root / "LICENSE").write_text("MIT", encoding="utf-8")
        (self.root / "README.md").write_text(GOOD_HEAD, encoding="utf-8")
        pkg = self.root / "packages" / "a"
        pkg.mkdir(parents=True)
        (pkg / "package.json").write_text('{"license": "MIT", "scripts": {"test": "echo ok"}}', encoding="utf-8")
        (pkg / "README.md").write_text(
            "# Pkg A\n\nSubpackage.\n\n## Usage\n\n```bash\npnpm test\n```\n\n## License\n\nSee [LICENSE](../../LICENSE).\n",
            encoding="utf-8",
        )
        ignored = self.root / "node_modules" / "dep"
        ignored.mkdir(parents=True)
        (ignored / "README.md").write_text("# Broken [link](missing.md)\n", encoding="utf-8")
        self.assertEqual(vr.main(["--root", str(self.root), "--recursive", "--strict"]), 0)


if __name__ == "__main__":
    unittest.main()
