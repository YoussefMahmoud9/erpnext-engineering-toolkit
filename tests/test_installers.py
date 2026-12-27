"""Verify installer behavior only against disposable repository-local fixtures."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
POWERSHELL = shutil.which("pwsh")


@unittest.skipUnless(POWERSHELL, "PowerShell 7 (pwsh) is required for installer checks")
class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="toolkit_test_", dir=ROOT)
        self.addCleanup(self.temporary.cleanup)
        self.fixture = Path(self.temporary.name)
        self.codex = self.fixture / "fictional_codex"

    def run_script(self, name, *args, env=None):
        return subprocess.run(
            [POWERSHELL, "-NoLogo", "-NoProfile", "-File", str(ROOT / name),
             *(str(arg) for arg in args)],
            capture_output=True, text=True, encoding="utf-8", env=env, timeout=30,
        )

    def install(self):
        result = self.run_script("Install-Skills.ps1", "-TargetRoot", self.codex / "skills")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_install_preserves_all_bundled_file_bytes(self):
        self.install()
        source = ROOT / "skills"
        for path in source.rglob("*"):
            if path.is_file():
                self.assertEqual((self.codex / "skills" / path.relative_to(source)).read_bytes(),
                                 path.read_bytes())

    def test_rerun_preserves_existing_user_edits_and_marker(self):
        self.install()
        skill = self.codex / "skills" / "engineering-team"
        marker = skill / "fictional-user-marker.txt"
        marker.write_bytes(b"Fictional user-owned content")
        entry = skill / "SKILL.md"
        updated = entry.read_bytes() + b"\nFictional user annotation\n"
        entry.write_bytes(updated)
        self.install()
        self.assertEqual(entry.read_bytes(), updated)
        self.assertEqual(marker.read_bytes(), b"Fictional user-owned content")

    def test_custom_codex_home_is_shared_by_both_scripts(self):
        # Only the child's environment changes. Real account variables and
        # configuration directories remain untouched by the test process.
        env = dict(os.environ, CODEX_HOME=str(self.codex),
                   USERPROFILE=str(self.fixture / "fictional_profile"))
        result = self.run_script("Install-Skills.ps1", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.codex / "skills" / "engineering-team" / "SKILL.md").is_file())
        self.assertFalse((self.fixture / "fictional_profile" / ".codex").exists())
        result = self.run_script("Enable-Team-Default.ps1", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.codex / "AGENTS.md").is_file())

    def test_default_append_preserves_original_encoding_and_is_idempotent(self):
        self.install()
        agents = self.codex / "AGENTS.md"
        prefix = b"\xef\xbb\xbf" + "# Fictional instructions\r\nPreserve Unicode: مثال\r\n".encode("utf-8")
        agents.write_bytes(prefix)
        for _ in range(2):
            result = self.run_script("Enable-Team-Default.ps1", "-CodexDirectory", self.codex)
            self.assertEqual(result.returncode, 0, result.stderr)
            current = agents.read_bytes()
            self.assertTrue(current.startswith(prefix))
            self.assertEqual(current.count(b"<!-- BEGIN USER DEFAULT: ENGINEERING TEAM -->"), 1)
            if _ == 0:
                first = current
            else:
                self.assertEqual(current, first)

    def test_conflicting_default_is_rejected_without_overwriting(self):
        self.install()
        agents = self.codex / "AGENTS.md"
        original = b"<!-- BEGIN USER DEFAULT: ENGINEERING TEAM -->\nFictional differing rules\n"
        agents.write_bytes(original)
        result = self.run_script("Enable-Team-Default.ps1", "-CodexDirectory", self.codex)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(agents.read_bytes(), original)

    def test_invalid_encodings_are_rejected_without_overwriting(self):
        self.install()
        agents = self.codex / "AGENTS.md"
        for content in ("Fictional UTF16 text".encode("utf-16"), b"\xff invalid UTF8"):
            with self.subTest(content=content):
                agents.write_bytes(content)
                result = self.run_script("Enable-Team-Default.ps1", "-CodexDirectory", self.codex)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(agents.read_bytes(), content)


if __name__ == "__main__":
    unittest.main()
