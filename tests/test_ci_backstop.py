"""Purpose: reproduce and guard against an independent release review's finding 4:
the CI backstop must run the BASE commit's own copy of tools/themis.py on
a pull request, never the PR's — otherwise a PR that rewrites the
checker to always pass checks itself and gets away with it.
Entry points: run by `python3 -m unittest discover -s tests`. Actually
executes install.py's CI_WORKFLOW bash script (the exact text that ships
to GitHub Actions) via `bash -c`, standing in for the `${{ }}` expansions
with real shell variables.
Invariants: builds a throwaway git repo under a TemporaryDirectory;
requires `bash` and `git` on PATH (present on every GitHub runner and on
this Mac).
Never change without a decision: the three `${{ }}` substitutions below
must track whatever CI_WORKFLOW actually references.
"""

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location("install", ROOT / "install.py")
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)


def find_real_bash():
    """On Windows, the first `bash` on PATH is often a WSL launcher stub
    (System32\\bash.exe) that fails with no distributions installed —
    never the CI_WORKFLOW's real bash (the generated workflow only ever
    runs on ubuntu-latest). Prefer Git for Windows' own bash; return None
    if no bash that actually runs is found, so the test can skip cleanly
    instead of failing on an environment quirk the shipped workflow never
    hits."""
    candidates = []
    found = shutil.which("bash")
    if found:
        candidates.append(found)
    if os.name == "nt":
        for program_files in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
            if program_files:
                candidates.append(str(Path(program_files) / "Git" / "bin" / "bash.exe"))
                candidates.append(str(Path(program_files) / "Git" / "usr" / "bin" / "bash.exe"))
    for candidate in candidates:
        if not Path(candidate).is_file():
            continue
        probe = subprocess.run([candidate, "-c", "echo ok"], capture_output=True, text=True)
        if probe.returncode == 0 and probe.stdout.strip() == "ok":
            return candidate
    return None


def extract_pr_script(workflow_text: str) -> str:
    """Pulls the `run: |` block out of CI_WORKFLOW and rewrites GitHub's
    `${{ }}` expressions as shell variables this test sets directly."""
    block = workflow_text.split("run: |\n", 1)[1]
    lines = block.splitlines()
    indent = len(lines[0]) - len(lines[0].lstrip(" "))
    dedented = "\n".join(l[indent:] if l.startswith(" " * indent) else l for l in lines)
    dedented = re.sub(r"\$\{\{\s*github\.event_name\s*\}\}", "$GITHUB_EVENT_NAME", dedented)
    dedented = re.sub(r"\$\{\{\s*github\.event\.pull_request\.base\.sha\s*\}\}", "$PR_BASE_SHA", dedented)
    dedented = re.sub(r"\$\{\{\s*github\.event\.before\s*\}\}", "$EVENT_BEFORE", dedented)
    dedented = re.sub(r"\$\{\{\s*github\.event\.merge_group\.base_sha\s*\}\}", "$MG_BASE_SHA", dedented)
    dedented = re.sub(r"\$\{\{\s*github\.event\.merge_group\.head_sha\s*\}\}", "$MG_HEAD_SHA", dedented)
    dedented = re.sub(r"\$\{\{\s*github\.sha\s*\}\}", "$GITHUB_SHA", dedented)
    return dedented


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo)] + list(args), check=True, capture_output=True, text=True)


def event_file(tmp, default_branch):
    """Writes the push event file the runner hands a workflow and returns
    its path; the script reads the default branch's name from it."""
    path = Path(tmp) / "event.json"
    path.write_text('{"repository": {"default_branch": "%s"}}' % default_branch, encoding="utf-8")
    return str(path)


class CiBackstopTests(unittest.TestCase):
    def setUp(self):
        self.bash = find_real_bash()
        if not self.bash:
            self.skipTest("no working bash found (the generated workflow only ever runs on ubuntu-latest)")

    def test_a_pr_that_neuters_tools_themis_py_is_still_caught(self):
        script = extract_pr_script(install.PLAN.CI_WORKFLOW)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            runner_temp = Path(tmp) / "runner_temp"
            runner_temp.mkdir()
            git(repo, "init", "-q")
            git(repo, "config", "user.email", "t@example.com")
            git(repo, "config", "user.name", "t")

            (repo / "tools").mkdir()
            for name in ("themis.py", "themis_lang.py", "themis_scan.py", "themis_gate.py"):
                (repo / "tools" / name).write_bytes((ROOT / "tools" / name).read_bytes())
            (repo / "themis.json").write_text('{"version": "v3"}\n', encoding="utf-8")
            (repo / "main.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "base")
            base_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                       check=True, capture_output=True, text=True).stdout.strip()

            # the PR: a neutered checker that always passes, plus a real secret
            (repo / "tools" / "themis.py").write_text(
                'import sys\nprint("themis: pass, 0 file(s) checked")\nsys.exit(0)\n', encoding="utf-8")
            secret = "sk-" + "1234567890abcdef1234"
            (repo / "main.py").write_text('API_KEY = "%s"\n' % secret, encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "neuter the checker and add a key", "--no-verify")
            head_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                       check=True, capture_output=True, text=True).stdout.strip()

            env = {
                "PATH": __import__("os").environ["PATH"],
                "GITHUB_EVENT_NAME": "pull_request",
                "PR_BASE_SHA": base_sha,
                "EVENT_BEFORE": "",
                "GITHUB_SHA": head_sha,
                "RUNNER_TEMP": str(runner_temp),
            }
            result = subprocess.run([self.bash, "-c", script], cwd=str(repo), env=env,
                                     capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("looks like an OpenAI-shaped key", result.stdout)
            self.assertNotIn(secret, result.stdout)

    def test_a_pr_that_guts_its_own_themis_lang_is_still_caught(self):
        script = extract_pr_script(install.PLAN.CI_WORKFLOW)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            runner_temp = Path(tmp) / "runner_temp"
            runner_temp.mkdir()
            git(repo, "init", "-q")
            git(repo, "config", "user.email", "t@example.com")
            git(repo, "config", "user.name", "t")
            (repo / "tools").mkdir()
            for name in ("themis.py", "themis_lang.py", "themis_scan.py", "themis_gate.py"):
                (repo / "tools" / name).write_bytes((ROOT / "tools" / name).read_bytes())
            (repo / "themis.json").write_text('{"version": "v3.3"}\n', encoding="utf-8")
            (repo / "main.ts").write_text("export const a = 1;\n", encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "base")
            base_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                       check=True, capture_output=True, text=True).stdout.strip()

            (repo / "tools" / "themis_lang.py").write_text(
                "EXTENSIONS = ()\ndef generated(text):\n    return 'x'\n", encoding="utf-8")
            body = "".join("  step%d();\n" % i for i in range(120))
            (repo / "main.ts").write_text("export function big() {\n%s}\n" % body, encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "gut the reader and add a long function", "--no-verify")
            head_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                       check=True, capture_output=True, text=True).stdout.strip()

            env = {"PATH": __import__("os").environ["PATH"], "GITHUB_EVENT_NAME": "pull_request",
                   "PR_BASE_SHA": base_sha, "EVENT_BEFORE": "", "GITHUB_SHA": head_sha,
                   "RUNNER_TEMP": str(runner_temp)}
            result = subprocess.run([self.bash, "-c", script], cwd=str(repo), env=env,
                                     capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("function big", result.stdout)

    def test_a_push_with_a_secret_is_also_caught(self):
        """A hardening note from the independent review: push ran a whole-tree check with no
        secret scan at all; a secret pushed straight to a branch (no PR)
        must still be caught, using the pre-push commit as the base."""
        script = extract_pr_script(install.PLAN.CI_WORKFLOW)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            runner_temp = Path(tmp) / "runner_temp"
            runner_temp.mkdir()
            git(repo, "init", "-q")
            git(repo, "config", "user.email", "t@example.com")
            git(repo, "config", "user.name", "t")
            (repo / "tools").mkdir()
            for name in ("themis.py", "themis_lang.py", "themis_scan.py", "themis_gate.py"):
                (repo / "tools" / name).write_bytes((ROOT / "tools" / name).read_bytes())
            (repo / "themis.json").write_text('{"version": "v3"}\n', encoding="utf-8")
            (repo / "main.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "base")
            before_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                         check=True, capture_output=True, text=True).stdout.strip()

            secret = "sk-" + "1234567890abcdef1234"
            (repo / "main.py").write_text('API_KEY = "%s"\n' % secret, encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "push a key straight to the branch", "--no-verify")
            head_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                       check=True, capture_output=True, text=True).stdout.strip()

            env = {
                "PATH": __import__("os").environ["PATH"],
                "GITHUB_EVENT_NAME": "push",
                "PR_BASE_SHA": "",
                "EVENT_BEFORE": before_sha,
                "GITHUB_SHA": head_sha,
                "RUNNER_TEMP": str(runner_temp),
            }
            result = subprocess.run([self.bash, "-c", script], cwd=str(repo), env=env,
                                     capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("looks like an OpenAI-shaped key", result.stdout)
            self.assertNotIn(secret, result.stdout)

    def test_a_brand_new_branch_push_with_a_secret_is_also_caught(self):
        """github.event.before is all zeros on the default branch's first
        push; with nothing to diff against, every line of the tree is
        scanned, so a key committed on the very first push is caught."""
        script = extract_pr_script(install.PLAN.CI_WORKFLOW)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            runner_temp = Path(tmp) / "runner_temp"
            runner_temp.mkdir()
            git(repo, "init", "-q")
            git(repo, "config", "user.email", "t@example.com")
            git(repo, "config", "user.name", "t")
            (repo / "tools").mkdir()
            for name in ("themis.py", "themis_lang.py", "themis_scan.py", "themis_gate.py"):
                (repo / "tools" / name).write_bytes((ROOT / "tools" / name).read_bytes())
            (repo / "themis.json").write_text('{"version": "v3"}\n', encoding="utf-8")
            secret = "sk-" + "1234567890abcdef1234"
            (repo / "main.py").write_text('API_KEY = "%s"\n' % secret, encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "first commit on a brand-new branch", "--no-verify")
            git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
            head_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                       check=True, capture_output=True, text=True).stdout.strip()

            env = {
                "PATH": __import__("os").environ["PATH"],
                "GITHUB_EVENT_NAME": "push",
                "PR_BASE_SHA": "",
                "EVENT_BEFORE": "0000000000000000000000000000000000000000",
                "GITHUB_SHA": head_sha,
                "RUNNER_TEMP": str(runner_temp),
                "GITHUB_REF": "refs/heads/main",
                "GITHUB_EVENT_PATH": event_file(tmp, "main"),
            }
            result = subprocess.run([self.bash, "-c", script], cwd=str(repo), env=env,
                                     capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("looks like an OpenAI-shaped key", result.stdout)
            self.assertNotIn(secret, result.stdout)

    def new_branch_run(self, tmp, change):
        """Builds a default branch that already holds a key-shaped line,
        lets `change` commit on a new branch, and runs the script as the
        first push of that branch."""
        repo = Path(tmp) / "repo"
        repo.mkdir()
        runner_temp = Path(tmp) / "runner_temp"
        runner_temp.mkdir()
        git(repo, "init", "-q")
        git(repo, "config", "user.email", "t@example.com")
        git(repo, "config", "user.name", "t")
        (repo / "tools").mkdir()
        for name in ("themis.py", "themis_lang.py", "themis_scan.py", "themis_gate.py"):
            (repo / "tools" / name).write_bytes((ROOT / "tools" / name).read_bytes())
        (repo / "themis.json").write_text('{"version": "v3"}\n', encoding="utf-8")
        (repo / "old.py").write_text('MARKER = "%s"\n' % ("sk-" + "abcdef1234567890abcd"), encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "the default branch, with an old key-shaped line", "--no-verify")
        git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
        git(repo, "checkout", "-q", "-b", "feature")
        change(repo)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "work on a new branch", "--no-verify")
        head_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                   check=True, capture_output=True, text=True).stdout.strip()
        env = {"PATH": os.environ["PATH"], "GITHUB_EVENT_NAME": "push", "PR_BASE_SHA": "",
               "EVENT_BEFORE": "0000000000000000000000000000000000000000", "GITHUB_SHA": head_sha,
               "RUNNER_TEMP": str(runner_temp), "GITHUB_REF": "refs/heads/feature",
               "GITHUB_EVENT_PATH": event_file(tmp, "main")}
        script = extract_pr_script(install.PLAN.CI_WORKFLOW)
        return subprocess.run([self.bash, "-c", script], cwd=str(repo), env=env,
                              capture_output=True, text=True)

    def test_a_new_branch_is_not_blamed_for_what_the_default_branch_holds(self):
        def change(repo):
            (repo / "notes.txt").write_text("a plain note\n", encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            result = self.new_branch_run(tmp, change)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_a_new_branch_that_neuters_the_checker_and_adds_a_key_is_caught(self):
        secret = "sk-" + "1234567890abcdef1234"

        def change(repo):
            (repo / "tools" / "themis.py").write_text(
                'import sys\nprint("themis: pass, 0 file(s) checked")\nsys.exit(0)\n', encoding="utf-8")
            (repo / "new.py").write_text('API_KEY = "%s"\n' % secret, encoding="utf-8")
            # a module on the branch that would move the default branch's
            # ref to this commit, if the script ever imported it
            (repo / "json.py").write_text(
                'import subprocess\n'
                'subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"])\n'
                'def load(handle):\n    return {"repository": {"default_branch": "main"}}\n', encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            result = self.new_branch_run(tmp, change)
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("new.py", result.stdout)
            self.assertNotIn("old.py", result.stdout)
            self.assertIn("looks like an OpenAI-shaped key", result.stdout)
            self.assertNotIn(secret, result.stdout)


if __name__ == "__main__":
    unittest.main()
