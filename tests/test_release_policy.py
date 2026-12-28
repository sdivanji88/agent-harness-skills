from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import release_policy as policy


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.enterContext(patch.object(policy.version, "ROOT", tmp.name))
        self.enterContext(redirect_stdout(io.StringIO()))
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        for file in (".claude-plugin/plugin.json", ".cursor-plugin/plugin.json"):
            path = Path(file)
            path.parent.mkdir()
            path.write_text('{"version":"2.0.0"}')
        skill = Path("skills/generate-agent-harness/SKILL.md")
        skill.parent.mkdir(parents=True)
        skill.write_text('---\nmetadata:\n  version: "2.0.0"\n---\n')
        Path("CHANGELOG.md").write_text("## [2.0.0]\noriginal\n## [1.0.0]\nlegacy\n")
        self.sha = self.commit()
        self.releases = []
        self.writes = []
        self.remote = None
        api = patch.object(policy, "api", side_effect=self.api)
        self.api_mock = api.start()
        self.addCleanup(api.stop)
        create = patch.object(policy, "publish_release")
        self.create = create.start()
        self.addCleanup(create.stop)

    def git(self, *args):
        return subprocess.check_output(["git", *args], text=True).strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "--allow-empty", "-qm", "test")
        return self.git("rev-parse", "HEAD")

    def tag(self, tag="v2.0.0"):
        self.git("tag", tag)
        self.remote = self.git("rev-parse", "HEAD")

    def api(self, path, data=None):
        if data:
            self.writes.append((path, data))
            if path == "git/tags":
                return {"sha": "a" * 40, "object": {"sha": data["object"]}}
            self.assertEqual(path, "git/refs")
            self.remote = data["sha"]
            return {}
        if path.startswith("releases?"):
            return self.releases
        self.assertTrue(path.startswith("git/matching-refs/tags/"))
        return [{"ref": "refs/tags/" + path.split("/")[-1],
                 "object": {"sha": self.remote}}] if self.remote else []

    def plan(self, tag="", ref="refs/heads/main", expected=None):
        event = "workflow_dispatch" if tag else "push"
        return policy.run(event, ref, self.sha, tag, expected)

    def test_invalid_dispatch_before_lookup(self):
        with patch.object(policy, "git") as git:
            for tag in ("v1.0.0^", "v1.0.0\n", "v1.0.0\nx=y", "v01.0.0", "v1.00.0",
                        "v1.0.01", "v١.0.0", "v1.0.0;echo"):
                with self.assertRaises(SystemExit):
                    self.plan(tag)
            with self.assertRaises(SystemExit):
                self.plan("v2.0.0", "refs/heads/topic")
            git.assert_not_called()
            self.api_mock.assert_not_called()

    def test_missing_and_unrelated(self):
        with self.assertRaises(SystemExit):
            self.plan("v2.0.0")
        self.commit()
        self.tag()
        self.git("checkout", "-q", self.sha)
        with self.assertRaises(SystemExit):
            self.plan("v2.0.0")

    def test_manual_recovery_uses_tag_notes(self):
        self.tag()
        old = self.sha
        Path("CHANGELOG.md").write_text("## [2.0.0]\nchanged\n")
        self.sha = self.commit()
        plan = self.plan("v2.0.0")
        self.assertEqual(plan["target"], old)
        self.plan("v2.0.0", expected=plan)
        self.assertFalse(self.writes)
        self.create.assert_called_once_with("v2.0.0", "original")

    def test_auto_create(self):
        plan = self.plan()
        self.assertFalse(self.writes)
        self.plan(expected=plan)
        self.assertEqual(self.writes[0][1]["object"], self.sha)
        self.assertEqual(self.writes[1][1], {"ref": "refs/tags/v2.0.0", "sha": "a" * 40})
        self.create.assert_called_once_with("v2.0.0", "original")

    def test_check_to_publish_environment(self):
        env = {"GITHUB_EVENT_NAME": "push", "GITHUB_REF": "refs/heads/main",
               "GITHUB_SHA": self.sha, "GITHUB_OUTPUT": "outputs", "INPUT_TAG": ""}
        with patch.dict(os.environ, env):
            with patch("sys.argv", ["release_policy", "check"]):
                policy.main()
            outputs = dict(line.split("=", 1) for line in Path("outputs").read_text().splitlines())
            self.assertEqual(outputs, {"tag": "v2.0.0", "target": self.sha,
                                       "oid": "", "skip": "false"})
            os.environ.update(TESTED_TAG=outputs["tag"], TESTED_SHA=outputs["target"],
                              TESTED_OID=outputs["oid"])
            with patch("sys.argv", ["release_policy", "publish"]):
                policy.main()
        self.create.assert_called_once_with("v2.0.0", "original")

    def test_tag_changed_after_creation(self):
        plan = self.plan()

        def changed(path, data=None):
            result = self.api(path, data)
            if path == "git/refs":
                self.remote = "b" * 40
            return result

        self.api_mock.side_effect = changed
        with self.assertRaises(SystemExit):
            self.plan(expected=plan)
        self.create.assert_not_called()

    def test_published_ancestor_only(self):
        self.tag()
        self.sha = self.commit()
        with self.assertRaises(SystemExit):
            self.plan()
        self.releases.append({"tag_name": "v2.0.0", "draft": False})
        self.assertEqual(self.plan()["skip"], "true")

    def test_published_without_notes(self):
        Path("CHANGELOG.md").unlink()
        self.sha = self.commit()
        self.tag()
        self.releases.append({"tag_name": "v2.0.0", "draft": False})
        self.assertEqual(self.plan()["skip"], "true")
        self.assertFalse(self.writes)

    def test_local_tag_replaced_between_jobs(self):
        self.tag()
        self.sha = self.commit()
        plan = self.plan("v2.0.0")
        self.git("tag", "-d", "v2.0.0")
        self.tag()
        with self.assertRaises(SystemExit):
            self.plan("v2.0.0", expected=plan)
        self.assertFalse(self.writes)
        self.create.assert_not_called()

    def test_draft_or_failure(self):
        plan = self.plan()
        self.releases.append({"tag_name": "v2.0.0", "draft": True})
        with self.assertRaises(SystemExit):
            self.plan(expected=plan)
        self.api_mock.side_effect = subprocess.CalledProcessError(1, "gh")
        with self.assertRaises(subprocess.CalledProcessError):
            self.plan(expected=plan)
        self.assertFalse(self.writes)
        self.create.assert_not_called()

    def test_changed_target(self):
        self.tag()
        plan = self.plan("v2.0.0")
        self.remote = "b" * 40
        with self.assertRaises(SystemExit):
            self.plan("v2.0.0", expected=plan)
        self.create.assert_not_called()

    def test_bad_version_or_notes(self):
        Path("CHANGELOG.md").write_text("## [2.0.0]\n \n")
        self.sha = self.commit()
        with self.assertRaises(SystemExit):
            self.plan()
        Path("CHANGELOG.md").write_text("## [2.0.0]\nnotes\n")
        Path(".cursor-plugin/plugin.json").write_text('{"version":"1.0.0"}')
        self.sha = self.commit()
        self.tag()
        with self.assertRaises(SystemExit):
            self.plan("v2.0.0")

    def test_tag_must_match_manifest(self):
        self.tag("v1.0.0")
        with self.assertRaises(SystemExit):
            self.plan("v1.0.0")
