"""Exercise the CI publisher against a disposable local Git remote, never GitHub."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class PublishTests(unittest.TestCase):
    def test_bootstrap_and_update_preserve_main_and_data_history(self):
        script = Path(__file__).with_name("publish.sh").resolve()
        self.assertTrue(script.exists(), "Stats branch publisher is not implemented")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            remote, work = root / "remote.git", root / "work"
            env = dict(os.environ, GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.com",
                       GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.com")

            def git(*args, cwd=root):
                return subprocess.check_output(["git", *args], cwd=cwd, env=env, text=True).strip()

            git("init", "--bare", str(remote))
            git("init", "-b", "main", str(work))
            (work / "homepage.txt").write_text("keep this source\n")
            git("add", "homepage.txt", cwd=work)
            git("-c", "commit.gpgsign=false", "commit", "-m", "Initial", cwd=work)
            git("remote", "add", "origin", str(remote), cwd=work)
            git("push", "origin", "main", cwd=work)
            original = git("rev-parse", "HEAD", cwd=work)
            snapshot = root / "snapshot.json"
            for citations in (2, 3):
                snapshot.write_text('{"citedby":' + str(citations) + '}\n')
                subprocess.run(["bash", str(script), str(snapshot)], cwd=work, env=env, check=True)
            self.assertEqual(git("rev-parse", "HEAD", cwd=work), original)
            self.assertEqual(git("status", "--porcelain", cwd=work), "")
            self.assertEqual(git("--git-dir", str(remote), "rev-parse", "main"), original)
            self.assertEqual(git("--git-dir", str(remote), "ls-tree", "--name-only", "google-scholar-stats"), "gs_data.json")
            self.assertEqual(git("--git-dir", str(remote), "rev-list", "--count", "google-scholar-stats"), "2")
            self.assertEqual(git("--git-dir", str(remote), "show", "google-scholar-stats:gs_data.json"), '{"citedby":3}')


if __name__ == "__main__":
    unittest.main()
