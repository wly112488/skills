"""Test the launcher with a real Git checkout and a model-free CLI stand-in."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).with_name("checkpoint-dispatch.py")
EVENT = "pstack.checkpoint.intake"


class CheckpointDispatchTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name).resolve()
        self.repo = self.directory / "source"
        self.repo.mkdir()
        self.git(self.repo, "init", "-q")
        (self.repo / "one.txt").write_text("first\nsecond\n")
        (self.repo / "two.txt").write_text("shared\n")
        self.git(self.repo, "add", ".")
        self.git(self.repo, "-c", "user.name=test", "-c", "user.email=test@example.test",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
        self.head = self.git(self.repo, "rev-parse", "HEAD").strip()
        self.checkpoint = self.directory / "candidate-checkpoint.txt"
        self.checkpoint.write_text(
            f"Git root {self.repo}; HEAD {self.head}\n"
            + "".join(f"{sha256((self.repo / p).read_bytes()).hexdigest()}  {p}\n"
                      for p in ["one.txt", "two.txt"])
            + "one.txt:2:second\ntwo.txt:1:shared\nTests PASS OLD-RESULT\n",
        )
        self.env = {**os.environ, "PATH": str(self.directory) + os.pathsep + os.environ["PATH"]}
        cli = self.directory / "codex"
        cli.write_text(
            f"#!{sys.executable}\n"
            "import json, pathlib, sys\n"
            "text = sys.stdin.read()\n"
            "print(json.dumps({'type':'thread.started','thread_id':'mock'}))\n"
            "print(json.dumps({'type':'turn.started'}))\n"
            "print(json.dumps({'type':'item.completed','item':{'type':'command_execution',"
            "'id':'first','command':'rg candidate'}}))\n"
            "print(json.dumps({'type':'observed_input','text':text,'cwd':str(pathlib.Path.cwd()),"
            "'args':sys.argv[1:]}))\n"
        )
        cli.chmod(0o700)
        self.brief = "Read /user/worker.md before anything else.\nDeliver the code.\n"

    @staticmethod
    def git(cwd, *args):
        return subprocess.check_output(["git", "-C", str(cwd), *args], text=True)

    def command(self, *args, stdin=None):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                              input=stdin, text=True, capture_output=True, env=self.env)

    def launch(self, cwd, *options):
        result = self.command("run", "--checkout", cwd, *options, stdin=self.brief)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(rows[0]["type"], EVENT)
        received = rows[-1]
        self.assertEqual(received["cwd"], str(cwd))
        self.assertEqual(sha256(received["text"].encode()).hexdigest(), rows[0]["prompt_sha256"])
        self.events = self.directory / "worker.events.jsonl"
        self.events.write_text(result.stdout)
        return rows[0], received

    @staticmethod
    def delivered_facts(received):
        return json.loads(received["text"].splitlines()[3])

    def test_checked_linked_worktree_is_delivered_before_first_tool(self):
        cwd = self.directory / "worker"
        self.git(self.repo, "worktree", "add", "-q", "--detach", str(cwd), self.head)
        receipt, received = self.launch(cwd, "--checkpoint", self.checkpoint, "--",
                                        "-m", "fixture", "-s", "workspace-write")
        self.assertEqual(receipt["status"], "reused")
        self.assertTrue(receipt["different_worktree"])
        self.assertEqual(receipt["anchors"], ["one.txt:2", "two.txt:1"])
        self.assertTrue(received["text"].startswith(self.brief.splitlines()[0]))
        self.assertEqual(self.delivered_facts(received), {
            "status": "reused", "checkout": str(cwd), "head": self.head,
            "scoped_status": [], "source_lines": {"one.txt": [2], "two.txt": [1]},
        })
        self.assertNotIn("OLD-RESULT", received["text"])
        result = self.command("audit", self.events, "--expected-checkpoint", self.checkpoint)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["first_candidate_tool"]["item"], "first")

    def test_changed_bytes_invalidate_only_their_anchors(self):
        (self.repo / "one.txt").write_text("moved\n")
        receipt, received = self.launch(self.repo, "--checkpoint", self.checkpoint)
        self.assertEqual(receipt["status"], "partial")
        self.assertEqual(receipt["changed"], ["one.txt"])
        self.assertEqual(receipt["scoped_status"], [" M one.txt"])
        self.assertEqual(receipt["anchors"], ["two.txt:1"])
        self.assertEqual(self.delivered_facts(received)["source_lines"], {"two.txt": [1]})
        self.assertEqual(self.delivered_facts(received)["changed"], ["one.txt"])

    def test_matching_bytes_do_not_verify_an_incorrect_line_excerpt(self):
        self.checkpoint.write_text(self.checkpoint.read_text().replace("one.txt:2:second", "one.txt:2:wrong"))
        receipt, received = self.launch(self.repo, "--checkpoint", self.checkpoint)
        self.assertEqual(receipt["status"], "partial")
        self.assertEqual(receipt["unverified_anchors"], 1)
        self.assertEqual(self.delivered_facts(received)["source_lines"], {"one.txt": [], "two.txt": [1]})

    def test_unrelated_repo_falls_back_and_unrequested_intake_works_without_git(self):
        other = self.directory / "other"
        other.mkdir()
        receipt, received = self.launch(other)
        self.assertEqual(receipt["status"], "not_requested")
        self.assertEqual(received["text"], self.brief)
        self.git(self.repo, "clone", "-q", str(self.repo), str(other))
        receipt, received = self.launch(other, "--checkpoint", self.checkpoint)
        self.assertEqual(receipt["status"], "fallback")
        self.assertEqual(receipt["reason"], "different_repository")
        self.assertEqual(self.delivered_facts(received), {
            "status": "fallback", "reason": "different_repository",
        })

    def test_missing_and_symlinked_input_fall_back(self):
        receipt, _ = self.launch(self.repo, "--checkpoint", self.directory / "missing")
        self.assertEqual(receipt["status"], "fallback")
        (self.repo / "one.txt").unlink()
        (self.repo / "one.txt").symlink_to(self.repo / "two.txt")
        receipt, _ = self.launch(self.repo, "--checkpoint", self.checkpoint)
        self.assertEqual(receipt["reason"], "linked_candidate_path")

    def test_resume_uses_the_same_cli_session_and_checked_root(self):
        receipt, received = self.launch(self.repo, "--checkpoint", self.checkpoint,
                                        "--resume", "existing-thread", "--", "-m", "fixture")
        self.assertEqual(receipt["status"], "reused")
        self.assertEqual(received["args"], [
            "-C", str(self.repo), "exec", "resume", "--json", "-m", "fixture", "existing-thread", "-",
        ])
        result = self.command("run", "--checkout", self.repo, "--",
                              "-C", self.directory, stdin=self.brief)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_audit_detects_omitted_late_and_ambiguous_intake(self):
        self.launch(self.repo, "--checkpoint", self.checkpoint)
        rows = self.events.read_text().splitlines()
        for contents, status in [
            (rows[1:], "intake_not_observed"),
            ([rows[1], rows[0], *rows[2:]], "late_intake"),
            ([*rows[1:4], rows[0], *rows[4:]], "late_intake"),
            ([rows[0], *rows], "ambiguous_intake"),
            (rows[:1], "worker_not_started"),
        ]:
            with self.subTest(status=status):
                self.events.write_text("\n".join(contents) + "\n")
                result = self.command("audit", self.events, "--expected-checkpoint", self.checkpoint)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(json.loads(result.stdout)["status"], status)


if __name__ == "__main__":
    unittest.main()
