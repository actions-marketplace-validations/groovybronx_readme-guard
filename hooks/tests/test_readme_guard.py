"""Unit tests for hooks/readme_guard.py."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import readme_guard as rg


class ReadmeGuardTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.plugin_data = self.root / "plugin_data"
        self._env_patch = mock.patch.dict(os.environ, {"PLUGIN_DATA": str(self.plugin_data)})
        self._env_patch.start()

    def tearDown(self) -> None:
        self._env_patch.stop()
        self._tmp.cleanup()

    def test_track_records_readme_and_ignores_other_files(self) -> None:
        readme = self.root / "README.md"
        other = self.root / "src" / "app.py"
        self.assertEqual(
            rg.handle_track({"conversationId": "c1", "toolCall": {"args": {"Path": str(other)}}}),
            {},
        )
        self.assertFalse(rg._state_file("c1").exists())

        self.assertEqual(
            rg.handle_track({"conversationId": "c1", "toolCall": {"args": {"Path": str(readme)}}}),
            {},
        )
        self.assertEqual(json.loads(rg._state_file("c1").read_text(encoding="utf-8")), [str(readme)])

    def test_stop_validates_broken_readme_and_purges_state(self) -> None:
        readme = self.root / "README.md"
        readme.write_text("# Demo\n\nIntro.\n\n## Usage\n\n[bad](missing.md)\n\n## License\n\nMIT\n", encoding="utf-8")
        rg.handle_track({"conversationId": "c2", "toolCall": {"args": {"Path": str(readme)}}})
        res = rg.handle_stop(
            {"conversationId": "c2", "terminationReason": "NO_TOOL_CALL", "continuationActive": False, "workspacePaths": [str(self.root)]}
        )
        self.assertEqual(res["decision"], "continue")
        self.assertIn("broken-link", res["reason"])
        self.assertFalse(rg._state_file("c2").exists())

    def test_stop_clean_readme_allows_stop(self) -> None:
        (self.root / "LICENSE").write_text("MIT", encoding="utf-8")
        readme = self.root / "README.md"
        readme.write_text("# Demo\n\nIntro.\n\n## Usage\n\nRun it.\n\n## License\n\nMIT\n", encoding="utf-8")
        rg.handle_track({"conversationId": "c3", "toolCall": {"args": {"Path": str(readme)}}})
        res = rg.handle_stop(
            {"conversationId": "c3", "terminationReason": "NO_TOOL_CALL", "continuationActive": False, "workspacePaths": [str(self.root)]}
        )
        self.assertEqual(res, {})

    def test_stop_respects_continuation_active_and_non_normal_termination(self) -> None:
        readme = self.root / "README.md"
        readme.write_text("# Demo\n\n[bad](missing.md)\n", encoding="utf-8")
        rg.handle_track({"conversationId": "c4", "toolCall": {"args": {"Path": str(readme)}}})
        self.assertEqual(
            rg.handle_stop({"conversationId": "c4", "terminationReason": "USER_CANCELED", "continuationActive": False}),
            {},
        )
        self.assertTrue(rg._state_file("c4").exists())
        self.assertEqual(
            rg.handle_stop({"conversationId": "c4", "terminationReason": "NO_TOOL_CALL", "continuationActive": True}),
            {},
        )
        self.assertFalse(rg._state_file("c4").exists())

    def test_stop_reports_internal_exception_explicitly(self) -> None:
        import io
        from contextlib import redirect_stdout

        buf = io.StringIO()
        with (
            mock.patch.object(rg, "handle_stop", side_effect=RuntimeError("boom")),
            mock.patch.object(sys, "stdin", new=mock.MagicMock(read=lambda: '{"conversationId":"c5"}')),
            redirect_stdout(buf),
        ):
            rc = rg.main(["stop"])
        self.assertEqual(rc, 0)
        out = json.loads(buf.getvalue())
        self.assertEqual(out["decision"], "continue")
        self.assertIn("readme-craft hook failed: boom", out["reason"])


if __name__ == "__main__":
    unittest.main()
