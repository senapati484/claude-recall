import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class StatuslineTests(unittest.TestCase):
    def test_hook_and_wrapper_share_the_configured_temp_directory(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            temp = root / "custom temp"
            claude = home / ".claude"
            project = home / "projects" / "demo"
            sessions = home / "vault" / "claude-recall" / "projects" / "demo" / "sessions"
            for path in (temp, claude, project, sessions):
                path.mkdir(parents=True)
            (sessions.parent / "context.md").touch()
            (sessions / "session-1.md").touch()
            (claude / "claude-recall.json").write_text(
                json.dumps({"vault_path": str(home / "vault")}), encoding="utf-8"
            )

            env = dict(
                os.environ,
                HOME=str(home),
                USERPROFILE=str(home),
                TMPDIR=str(temp),
                TEMP=str(temp),
                TMP=str(temp),
                PYTHONIOENCODING="utf-8",
                COLUMNS="120",
            )

            def run(name, hook_input):
                return subprocess.run(
                    [sys.executable, str(SCRIPTS / name)],
                    input=json.dumps(hook_input),
                    text=True,
                    encoding="utf-8",
                    capture_output=True,
                    check=True,
                    timeout=10,
                    env=env,
                ).stdout

            self.assertEqual(run("statusline_wrapper.py", {}), "")
            run("session_start.py", {"cwd": str(project)})
            cache = temp / "claude-recall-status.json"
            self.assertTrue(cache.is_file(), "SessionStart should use the platform temp directory")
            status = json.loads(cache.read_text(encoding="utf-8"))
            self.assertEqual(status["slug"], "demo")
            self.assertEqual(status["sessions"], 1)
            self.assertFalse(status["is_new"])
            self.assertIn("claude-recall: 1 sessions", run("statusline_wrapper.py", {}))


if __name__ == "__main__":
    unittest.main()
