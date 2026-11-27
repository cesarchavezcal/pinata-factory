"""Behavior tests for the zero-terminal global Pinata Factory installer."""

import inspect
import json
import os
import re
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from scripts.global_factory_setup import (
    DEFAULT_UPDATE_TIMEOUT_SECONDS,
    GLOBAL_SKILL_NAMES,
    WorktreeEscapeError,
    check_for_update,
    decide_github_auth,
    discard_worktree,
    dispatch_phrase,
    effective_skill,
    factory_update,
    factory_use,
    install_factory,
    link_factory_command,
    main,
    PRODUCT_AGENTS,
    resume_worktree,
    run_auth_gate,
    select_preset,
    uninstall_factory,
    unfinished_work_notice,
)

REPO = Path(__file__).resolve().parents[1]
TIER_DOC = REPO / "docs" / "planning" / "✅_global-factory-ux-and-skill-tiering.md"
OAUTH_ARGV = ["gh", "auth", "login", "--web", "--hostname", "github.com"]
AUTH_TEXT = (
    "GitHub needs a sign-in in the browser. "
    "You can cancel and the local setup stays in place."
)
EXACT_PHRASES = (
    "Update the Factory",
    "Resume my unfinished task",
    "Discard my unfinished task",
    "Uninstall the Factory",
)
ENTRY_SKILLS = {
    "orchestrate",
    "brief",
    "planner",
    "work",
    "review",
    "ship",
    "scaffold-project",
    "select-project",
    "setup-models",
}
PLANNING_SKILLS = {
    "reframe",
    "wayfinder",
    "grill-with-docs",
    "domain-modeling",
    "to-spec",
    "to-tickets",
    "how",
    "architect",
    "arena",
    "plan-epic",
}
BUILD_SKILLS = {
    "tdd",
    "poteto-mode",
    "blast-radius",
    "unslop",
    "benchmark-checklist",
    "show-me-your-work",
    "no-comments",
}
REVIEW_SKILLS = {
    "review-pr",
    "interrogate",
    "in-your-own-words",
    "merge-risk",
    "factory-doctor",
    "verify-app",
}
INTERFACE_SKILLS = {
    "interface-engineering",
    "interface-init",
    "interface-planning",
    "interface-audit",
    "interface-composition",
    "interface-validation",
    "component-discovery",
    "component-evolution",
    "design-system-governance",
}
ENGINE_SKILL_ROOTS = {
    "antigravity": Path(".gemini") / "skills",
    "claude": Path(".claude") / "skills",
    "codex": Path(".codex") / "skills",
    "agents": Path(".agents") / "skills",
}
ACTIVE_ACCOUNT = """
github.com
  ✓ Logged in to github.com account cesarchavezcal (keyring)
  - Active account: true
"""


def tier1_names_from_doc(text: str) -> set[str]:
    start = text.index("### Tier 1")
    end = text.index("### Tier 2")
    section = text[start:end]
    return set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)*)`", section))


def directory_names(root: Path) -> set[str]:
    found = set()
    for dirpath, dirnames, _files in os.walk(root, followlinks=False):
        for name in dirnames:
            found.add(str(Path(dirpath, name).relative_to(root)))
    return found


def symlink_targets(home: Path) -> dict[str, str]:
    found = {}
    for relative in ENGINE_SKILL_ROOTS.values():
        root = home / relative
        if not root.exists():
            continue
        for child in root.iterdir():
            if child.is_symlink():
                found[str(child.relative_to(home))] = os.readlink(child)
    return found


def file_snapshot(root: Path) -> list[tuple[str, str, bytes | str]]:
    rows = []
    if not root.exists():
        return rows
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        for name in dirnames:
            path = current / name
            if path.is_symlink():
                rows.append((str(path.relative_to(root)), "link", os.readlink(path)))
        for name in filenames:
            path = current / name
            if path.is_symlink():
                rows.append((str(path.relative_to(root)), "link", os.readlink(path)))
            elif path.is_file():
                rows.append((str(path.relative_to(root)), "file", path.read_bytes()))
    return sorted(rows, key=lambda row: row[0])


class TestGlobalFactorySetup(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def extra_home(self) -> Path:
        nested = tempfile.TemporaryDirectory()
        self.addCleanup(nested.cleanup)
        return Path(nested.name)

    def present_engines(self, home: Path) -> None:
        for name in (".gemini", ".claude", ".codex"):
            (home / name).mkdir(parents=True, exist_ok=True)

    def test_global_skill_names_match_repo_and_tier_doc(self):
        grouped = ENTRY_SKILLS | PLANNING_SKILLS | BUILD_SKILLS | REVIEW_SKILLS | INTERFACE_SKILLS
        self.assertEqual(len(ENTRY_SKILLS), 9)
        self.assertEqual(len(PLANNING_SKILLS), 10)
        self.assertEqual(len(BUILD_SKILLS), 7)
        self.assertEqual(len(REVIEW_SKILLS), 6)
        self.assertEqual(len(INTERFACE_SKILLS), 9)
        self.assertEqual(len(GLOBAL_SKILL_NAMES), 41)
        self.assertEqual(set(GLOBAL_SKILL_NAMES), grouped)
        repo_skills = {
            path.name
            for path in (REPO / ".agents" / "skills").iterdir()
            if path.is_dir()
        }
        self.assertEqual(set(GLOBAL_SKILL_NAMES), repo_skills)
        documented = tier1_names_from_doc(TIER_DOC.read_text(encoding="utf-8"))
        self.assertEqual(documented, grouped)
        for excluded in ("ui-sdk", "implement-ticket", "fix-bug"):
            self.assertNotIn(excluded, GLOBAL_SKILL_NAMES)

    def test_install_is_idempotent_and_readback_links_engines(self):
        self.assertEqual(select_preset({"gemini"}), "gemini")
        self.assertEqual(select_preset({"grok"}), "grok")
        self.assertEqual(select_preset({"gemini", "grok"}), "gemini-grok")
        self.assertEqual(select_preset(set()), "gemini")
        self.assertEqual(select_preset({"claude", "codex"}), "gemini")
        self.assertEqual(select_preset({"grok", "claude"}), "grok")

        self.present_engines(self.home)
        report = install_factory(self.home, providers={"gemini", "grok"})
        factory = self.home / ".pinata-factory"
        installed = factory / "skills"
        self.assertEqual(
            {path.name for path in installed.iterdir() if path.is_dir()},
            set(GLOBAL_SKILL_NAMES),
        )
        for name in ("global_factory_setup.py", "git_identity.py", "skills_resolver.py"):
            self.assertEqual(
                (factory / "cli" / name).read_bytes(),
                (REPO / "scripts" / name).read_bytes(),
            )
        self.assertTrue((factory / "models.yml").is_file())
        self.assertTrue((factory / "state.json").is_file())
        written = yaml.safe_load((factory / "models.yml").read_text(encoding="utf-8"))
        templates = yaml.safe_load((REPO / "models.templates.yml").read_text(encoding="utf-8"))
        roles = templates["templates"]["gemini-grok"]["roles"]
        self.assertEqual(written, roles)
        self.assertNotEqual(written["auditor"], written["builder"])
        self.assertEqual(report.preset, "gemini-grok")
        self.assertEqual(json.loads((factory / "state.json").read_text(encoding="utf-8"))["preset"], "gemini-grok")
        self.assertTrue(report.engines)
        for engine, relative in ENGINE_SKILL_ROOTS.items():
            self.assertIn(engine, report.engines)
            self.assertTrue(report.engines[engine].ok)
            self.assertEqual(report.engines[engine].method, "symlink")
            for skill in GLOBAL_SKILL_NAMES:
                linked = self.home / relative / skill / "SKILL.md"
                canonical = installed / skill / "SKILL.md"
                self.assertEqual(linked.read_bytes(), canonical.read_bytes())

        before_dirs = directory_names(self.home)
        before_links = symlink_targets(self.home)
        before_models = (factory / "models.yml").read_bytes()
        second = install_factory(self.home, providers={"claude", "codex"})
        self.assertEqual(directory_names(self.home), before_dirs)
        self.assertEqual(symlink_targets(self.home), before_links)
        self.assertEqual((factory / "models.yml").read_bytes(), before_models)
        self.assertEqual(second.preset, "gemini-grok")
        self.assertEqual(json.loads((factory / "state.json").read_text(encoding="utf-8"))["preset"], "gemini-grok")

    def test_symlink_kept_when_discover_succeeds(self):
        self.present_engines(self.home)
        external = self.home / "external-skills"
        external.mkdir()
        (external / "keep.txt").write_text("keep", encoding="utf-8")
        claude_skills = self.home / ".claude" / "skills"
        claude_skills.symlink_to(external, target_is_directory=True)

        report = install_factory(self.home)
        self.assertFalse(claude_skills.is_symlink())
        self.assertTrue(claude_skills.is_dir())
        self.assertEqual((external / "keep.txt").read_text(encoding="utf-8"), "keep")
        self.assertFalse((external / "tdd").exists())
        for engine, relative in ENGINE_SKILL_ROOTS.items():
            self.assertEqual(report.engines[engine].method, "symlink")
            self.assertTrue(report.engines[engine].ok)
            for skill in GLOBAL_SKILL_NAMES:
                self.assertTrue((self.home / relative / skill).is_symlink())

        other = self.extra_home()
        self.present_engines(other)
        forced = install_factory(other, discover_probe=lambda path: True)
        for engine in ENGINE_SKILL_ROOTS:
            self.assertEqual(forced.engines[engine].method, "symlink")
            self.assertTrue((other / ENGINE_SKILL_ROOTS[engine] / "tdd").is_symlink())

    def test_copy_fallback_when_discover_rejects_symlink(self):
        self.present_engines(self.home)

        def reject_symlink(path: Path) -> bool:
            return False if path.is_symlink() else True

        report = install_factory(
            self.home,
            discover_probes={
                "codex": reject_symlink,
                "claude": lambda path: True,
            },
        )
        canonical = self.home / ".pinata-factory" / "skills"
        for skill in GLOBAL_SKILL_NAMES:
            copied = self.home / ".codex" / "skills" / skill
            self.assertFalse(copied.is_symlink())
            self.assertTrue(copied.is_dir())
            self.assertEqual(
                (copied / "SKILL.md").read_bytes(),
                (canonical / skill / "SKILL.md").read_bytes(),
            )
            self.assertTrue((self.home / ".claude" / "skills" / skill).is_symlink())
            self.assertTrue((self.home / ".gemini" / "skills" / skill).is_symlink())
            self.assertTrue((self.home / ".agents" / "skills" / skill).is_symlink())
        self.assertEqual(report.engines["codex"].method, "copy")
        self.assertTrue(report.engines["codex"].ok)
        self.assertEqual(report.engines["claude"].method, "symlink")
        self.assertTrue(report.engines["claude"].ok)
        self.assertEqual(report.engines["antigravity"].method, "symlink")
        self.assertEqual(report.engines["agents"].method, "symlink")

        before = os.readlink(self.home / ".claude" / "skills" / "tdd")
        copy_marker = self.home / ".codex" / "skills" / "tdd"
        self.assertTrue(copy_marker.is_dir())
        again = install_factory(
            self.home,
            discover_probes={"codex": reject_symlink, "claude": lambda path: True},
        )
        self.assertFalse((self.home / ".codex" / "skills" / "tdd").is_symlink())
        self.assertEqual(os.readlink(self.home / ".claude" / "skills" / "tdd"), before)
        self.assertEqual(again.engines["codex"].method, "copy")
        self.assertEqual(again.engines["claude"].method, "symlink")

    def test_wrappers_have_no_skill_root(self):
        expectations = {
            ("codex",): ["codex"],
            ("claude",): ["claude"],
            ("codex", "claude"): ["codex", "claude"],
        }
        homes = {
            "codex": ".codex",
            "claude": ".claude",
        }
        for present, inherited in expectations.items():
            home = self.extra_home()
            for engine in present:
                (home / homes[engine]).mkdir()
            report = install_factory(home)
            for wrapper in ("t3", "conductor", "paseo"):
                self.assertEqual(report.wrappers[wrapper], inherited)
                self.assertFalse((home / f".{wrapper}" / "skills").exists())

    def test_project_local_skill_wins(self):
        project = self.home / "project"
        local = project / ".agents" / "skills" / "tdd"
        local.mkdir(parents=True)
        (local / "SKILL.md").write_text("# Project Custom TDD\n", encoding="utf-8")
        before = file_snapshot(project)
        self.present_engines(self.home)
        install_factory(self.home)
        self.assertEqual(file_snapshot(project), before)
        self.assertEqual((local / "SKILL.md").read_text(encoding="utf-8"), "# Project Custom TDD\n")
        self.assertFalse(local.is_symlink())
        chosen = effective_skill(self.home, project, "tdd")
        self.assertEqual(chosen.resolve(), local.resolve())
        global_tdd = self.home / ".pinata-factory" / "skills" / "tdd"
        self.assertNotEqual(chosen.resolve(), global_tdd.resolve())
        self.assertTrue((global_tdd / "SKILL.md").is_file())

    def test_update_check_rate_limit_offline_and_deferral(self):
        self.assertEqual(DEFAULT_UPDATE_TIMEOUT_SECONDS, 2.0)
        self.assertEqual(
            inspect.signature(check_for_update).parameters["timeout_s"].default,
            2.0,
        )
        self.present_engines(self.home)
        install_factory(self.home, providers={"gemini"})
        factory = self.home / ".pinata-factory"
        work = factory / "worktrees" / "demo" / "3"
        work.mkdir(parents=True)
        (work / "notes.txt").write_text("stay", encoding="utf-8")
        (work / "state.json").write_text(json.dumps({"status": "unfinished"}), encoding="utf-8")

        def mutable_snapshot():
            return (
                file_snapshot(factory / "skills"),
                (factory / "models.yml").read_bytes(),
                symlink_targets(self.home),
                file_snapshot(factory / "worktrees"),
            )

        state_path = factory / "state.json"

        def read_state():
            return json.loads(state_path.read_text(encoding="utf-8"))

        calls = []

        def spy_fetcher():
            calls.append("fetched")
            return "9.9.9"

        before = mutable_snapshot()
        state_before = state_path.read_bytes()
        deferred = check_for_update(
            self.home,
            now=100,
            fetcher=spy_fetcher,
            task_in_progress=True,
            timeout_s=2.0,
        )
        self.assertEqual(deferred.status, "deferred")
        self.assertIsNone(deferred.notice)
        self.assertEqual(calls, [])
        self.assertEqual(mutable_snapshot(), before)
        self.assertEqual(state_path.read_bytes(), state_before)
        self.assertIsNone(read_state().get("last_notice_at"))

        state = read_state()
        state["last_update_check_at"] = 1_000_000
        state["installed_version"] = "1.0.0"
        state_path.write_text(json.dumps(state), encoding="utf-8")
        limited = check_for_update(
            self.home,
            now=1_000_100,
            fetcher=spy_fetcher,
            task_in_progress=False,
            timeout_s=2.0,
        )
        self.assertEqual(limited.status, "rate_limited")
        self.assertIsNone(limited.notice)
        self.assertEqual(calls, [])

        state = read_state()
        state["last_update_check_at"] = 50
        state["last_notice_at"] = 4
        state_path.write_text(json.dumps(state), encoding="utf-8")
        frozen_state = state_path.read_bytes()
        frozen_tree = mutable_snapshot()

        def blocking_fetcher():
            time.sleep(15)
            return "9.9.9"

        started = time.monotonic()
        offline = check_for_update(
            self.home,
            now=50 + 86400 + 5,
            fetcher=blocking_fetcher,
            task_in_progress=False,
            timeout_s=2.0,
        )
        elapsed = time.monotonic() - started
        self.assertEqual(offline.status, "offline")
        self.assertIsNone(offline.notice)
        self.assertLessEqual(offline.elapsed_s, 2.5)
        self.assertLessEqual(elapsed, 2.5)
        self.assertEqual(state_path.read_bytes(), frozen_state)
        self.assertEqual(json.loads(frozen_state)["last_update_check_at"], 50)
        self.assertEqual(mutable_snapshot(), frozen_tree)

        state = read_state()
        state["last_update_check_at"] = None
        state["installed_version"] = "5.0.0"
        state_path.write_text(json.dumps(state), encoding="utf-8")
        current = check_for_update(
            self.home,
            now=5_000_000,
            fetcher=lambda: "5.0.0",
            task_in_progress=False,
        )
        self.assertEqual(current.status, "up_to_date")
        self.assertIsNone(current.notice)
        self.assertEqual(read_state()["last_update_check_at"], 5_000_000)
        self.assertEqual(mutable_snapshot(), frozen_tree)

        state = read_state()
        state["last_update_check_at"] = None
        state["installed_version"] = "1.0.0"
        state_path.write_text(json.dumps(state), encoding="utf-8")
        with patch("scripts.global_factory_setup.apply_update") as apply_spy:
            notice = check_for_update(
                self.home,
                now=9_000_000,
                fetcher=lambda: "2.0.0",
                task_in_progress=False,
                timeout_s=2.0,
            )
            apply_spy.assert_not_called()
        expected = (
            'Pinata Factory 2.0.0 is available. '
            'Reply "Update the Factory" when you want it installed.'
        )
        self.assertEqual(notice.status, "update_available")
        self.assertEqual(notice.notice, expected)
        self.assertEqual(read_state()["last_notice_at"], 9_000_000)
        self.assertEqual(read_state()["last_update_check_at"], 9_000_000)
        self.assertFalse((factory / "releases").exists())
        lowered = notice.notice.lower()
        for banned in ("urgent", "asap", "right now", "don't miss", "immediately"):
            self.assertNotIn(banned, lowered)
        self.assertNotIn("!!!", notice.notice)

        later_calls = []

        def later_fetcher():
            later_calls.append("fetched")
            return "3.0.0"

        silent = check_for_update(
            self.home,
            now=9_000_000 + 3600,
            fetcher=later_fetcher,
            task_in_progress=False,
        )
        self.assertEqual(silent.status, "rate_limited")
        self.assertIsNone(silent.notice)
        self.assertEqual(later_calls, [])
        self.assertEqual(mutable_snapshot(), frozen_tree)

    def test_plugin_manifests_and_bootstrap_prompt(self):
        claude_path = REPO / "share" / "pinata-factory" / "plugins" / "claude" / "plugin.json"
        antigravity_path = REPO / "share" / "pinata-factory" / "plugins" / "antigravity" / "plugin.json"
        bootstrap_path = REPO / "share" / "pinata-factory" / "BOOTSTRAP.md"
        claude = json.loads(claude_path.read_text(encoding="utf-8"))
        antigravity = json.loads(antigravity_path.read_text(encoding="utf-8"))
        for manifest in (claude, antigravity):
            self.assertEqual(manifest["name"], "pinata-factory")
            self.assertTrue(manifest["version"])
            self.assertTrue(manifest["description"])
            self.assertTrue(manifest["skills"])
        self.assertEqual(antigravity["engine"], "antigravity")
        bootstrap = bootstrap_path.read_text(encoding="utf-8")
        self.assertIn("Set up Pinata Factory on this machine.", bootstrap)
        self.assertIn("Do not ask the user to open a terminal.", bootstrap)
        for phrase in EXACT_PHRASES:
            self.assertIn(phrase, bootstrap)
        lowered = bootstrap.lower()
        for banned in ("urgent", "asap", "right now", "don't miss", "nag"):
            self.assertNotIn(banned, lowered)

        self.present_engines(self.home)
        install_factory(self.home)
        installed_claude = self.home / ".claude" / "plugins" / "pinata-factory" / ".claude-plugin" / "plugin.json"
        installed_antigravity = self.home / ".gemini" / "plugins" / "pinata-factory" / "plugin.json"
        skills = (self.home / ".pinata-factory" / "skills").resolve()
        for path in (installed_claude, installed_antigravity):
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["name"], "pinata-factory")
            self.assertTrue(data["version"])
            self.assertTrue(data["description"])
            self.assertEqual(Path(data["skills"]).resolve(), skills)
            self.assertTrue(Path(data["skills"]).is_dir())
            self.assertTrue((Path(data["skills"]) / "tdd" / "SKILL.md").is_file())
        self.assertEqual(json.loads(installed_antigravity.read_text(encoding="utf-8"))["engine"], "antigravity")

    def test_missing_gh_auth_decides_browser_oauth_without_launching_real_gh(self):
        unauthenticated = decide_github_auth(1, ACTIVE_ACCOUNT)
        self.assertEqual(unauthenticated.action, "launch_browser_oauth")
        self.assertEqual(list(unauthenticated.argv), OAUTH_ARGV)
        self.assertEqual(unauthenticated.message, AUTH_TEXT)
        missing = decide_github_auth(0, "You are not logged in to github.com")
        self.assertEqual(missing.action, "launch_browser_oauth")
        self.assertEqual(list(missing.argv), OAUTH_ARGV)
        signed_in = decide_github_auth(0, ACTIVE_ACCOUNT)
        self.assertEqual(signed_in.action, "already_authenticated")
        self.assertIsNone(signed_in.argv)
        self.assertEqual(signed_in.account, "cesarchavezcal")

        self.present_engines(self.home)
        install_factory(self.home)
        sentinel = (self.home / ".pinata-factory" / "state.json").read_bytes()
        launched = []

        def launch(argv):
            launched.append(list(argv))
            self.assertFalse(getattr(launch, "__wrapped__", False))
            return 1

        with patch("subprocess.run") as run_spy, patch("subprocess.Popen") as popen_spy:
            failed = run_auth_gate(self.home, lambda: (1, ""), launch)
            quiet = run_auth_gate(self.home, lambda: (0, ACTIVE_ACCOUNT), launch)
            run_spy.assert_not_called()
            popen_spy.assert_not_called()
        self.assertEqual(failed.action, "launch_browser_oauth")
        self.assertEqual(failed.launch_code, 1)
        self.assertEqual(launched, [OAUTH_ARGV])
        self.assertEqual(quiet.action, "already_authenticated")
        self.assertEqual((self.home / ".pinata-factory" / "state.json").read_bytes(), sentinel)
        self.assertTrue((self.home / ".pinata-factory" / "skills" / "tdd" / "SKILL.md").is_file())

    def test_uninstall_and_worktree_resume_discard(self):
        self.present_engines(self.home)

        def reject_symlink(path: Path) -> bool:
            return False if path.is_symlink() else True

        install_factory(self.home, discover_probes={"codex": reject_symlink})
        unrelated = self.home / ".codex" / "skills" / "my-notes"
        unrelated.mkdir()
        (unrelated / "SKILL.md").write_text("mine\n", encoding="utf-8")
        foreign = self.extra_home() / "foreign-skill"
        foreign.mkdir()
        (foreign / "SKILL.md").write_text("foreign\n", encoding="utf-8")
        foreign_link = self.home / ".codex" / "skills" / "foreign"
        foreign_link.symlink_to(foreign, target_is_directory=True)
        project = self.home / "checkout"
        (project / ".git").mkdir(parents=True)
        (project / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        (project / "README.md").write_text("keep the checkout\n", encoding="utf-8")
        self.assertTrue((self.home / ".codex" / "skills" / "tdd" / ".pinata-factory-owned").is_file())
        self.assertTrue((self.home / ".claude" / "skills" / "tdd").is_symlink())

        uninstall_factory(self.home)
        self.assertFalse((self.home / ".pinata-factory").exists())
        self.assertFalse((self.home / ".codex" / "skills" / "tdd").exists())
        self.assertFalse((self.home / ".claude" / "skills" / "tdd").exists())
        self.assertFalse((self.home / ".gemini" / "skills" / "tdd").exists())
        self.assertFalse((self.home / ".agents" / "skills" / "tdd").exists())
        self.assertEqual((unrelated / "SKILL.md").read_text(encoding="utf-8"), "mine\n")
        self.assertTrue(foreign_link.is_symlink())
        self.assertEqual((foreign / "SKILL.md").read_text(encoding="utf-8"), "foreign\n")
        self.assertEqual((project / "README.md").read_text(encoding="utf-8"), "keep the checkout\n")

        work_home = self.extra_home()
        issue = work_home / ".pinata-factory" / "worktrees" / "widget" / "12"
        issue.mkdir(parents=True)
        (issue / "notes.txt").write_text("keep-me\n", encoding="utf-8")
        (issue / "state.json").write_text(
            json.dumps({"status": "unfinished", "title": "Widget"}),
            encoding="utf-8",
        )
        self.assertEqual(
            unfinished_work_notice(work_home),
            'You have unfinished work on widget #12. Reply "Resume my unfinished task" or "Discard my unfinished task".',
        )
        resumed = resume_worktree(work_home)
        self.assertEqual(resumed.resolve(), issue.resolve())
        resumed_state = json.loads((issue / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(resumed_state["status"], "active")
        self.assertEqual(resumed_state["title"], "Widget")
        self.assertEqual((issue / "notes.txt").read_text(encoding="utf-8"), "keep-me\n")

        other = work_home / ".pinata-factory" / "worktrees" / "widget" / "13"
        other.mkdir()
        (other / "draft.txt").write_text("gone\n", encoding="utf-8")
        (other / "state.json").write_text(json.dumps({"status": "unfinished"}), encoding="utf-8")
        (issue.parent / "keep.txt").write_text("repo stays\n", encoding="utf-8")
        discard_worktree(work_home)
        self.assertFalse(other.exists())
        self.assertTrue((issue / "notes.txt").is_file())
        self.assertEqual((issue.parent / "keep.txt").read_text(encoding="utf-8"), "repo stays\n")

        outside = self.extra_home() / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("safe\n", encoding="utf-8")
        with self.assertRaises(WorktreeEscapeError):
            discard_worktree(work_home, outside)
        self.assertEqual((outside / "secret.txt").read_text(encoding="utf-8"), "safe\n")

        secret = self.extra_home() / "secret-repo"
        secret.mkdir()
        (secret / "data.txt").write_text("nope\n", encoding="utf-8")
        (secret / "state.json").write_text(json.dumps({"status": "unfinished"}), encoding="utf-8")
        link = work_home / ".pinata-factory" / "worktrees" / "widget" / "99"
        link.symlink_to(secret, target_is_directory=True)
        with self.assertRaises(WorktreeEscapeError):
            discard_worktree(work_home, link)
        self.assertEqual((secret / "data.txt").read_text(encoding="utf-8"), "nope\n")
        self.assertTrue(link.is_symlink())
        self.assertTrue((issue / "notes.txt").is_file())

    def test_plain_english_phrases(self):
        self.present_engines(self.home)
        report = install_factory(self.home, providers={"grok"})
        self.assertNotIn("terminal", report.message.lower())
        self.assertTrue(report.message.strip())
        issue = self.home / ".pinata-factory" / "worktrees" / "widget" / "4"
        issue.mkdir(parents=True)
        (issue / "state.json").write_text(json.dumps({"status": "unfinished"}), encoding="utf-8")
        (issue / "notes.txt").write_text("open\n", encoding="utf-8")
        custom = self.home / ".codex" / "skills" / "my-notes"
        custom.mkdir()
        (custom / "SKILL.md").write_text("mine\n", encoding="utf-8")
        before = file_snapshot(self.home)

        for nearby in (
            "Please Uninstall the Factory",
            "Update the Factory now",
            "Discard my unfinished task!",
            "resume my unfinished task",
        ):
            result = dispatch_phrase(self.home, nearby)
            self.assertFalse(result.handled)
            self.assertIsNone(result.action)
            self.assertEqual(file_snapshot(self.home), before)

        with patch("scripts.global_factory_setup.uninstall_factory") as uninstall_spy, patch(
            "scripts.global_factory_setup.discard_worktree"
        ) as discard_spy, patch("scripts.global_factory_setup.resume_worktree") as resume_spy:
            updated = dispatch_phrase(self.home, "Update the Factory")
            uninstall_spy.assert_not_called()
            discard_spy.assert_not_called()
            resume_spy.assert_not_called()
        self.assertTrue(updated.handled)
        self.assertEqual(updated.action, "apply_update")
        old_version = "0.1.0"
        self.assertTrue(
            (self.home / ".pinata-factory" / "releases" / old_version / "tdd" / "SKILL.md").is_file()
        )
        self.assertTrue((self.home / ".pinata-factory" / "skills" / "tdd" / "SKILL.md").is_file())
        self.assertEqual(
            json.loads((issue / "state.json").read_text(encoding="utf-8"))["status"],
            "unfinished",
        )
        self.assertEqual((custom / "SKILL.md").read_text(encoding="utf-8"), "mine\n")

        resume_home = self.extra_home()
        empty = dispatch_phrase(resume_home, "Resume my unfinished task")
        self.assertEqual(empty.action, "resume")
        self.assertEqual(empty.message, "There is nothing to resume.")
        resume_issue = resume_home / ".pinata-factory" / "worktrees" / "widget" / "8"
        resume_issue.mkdir(parents=True)
        (resume_issue / "state.json").write_text(json.dumps({"status": "unfinished"}), encoding="utf-8")
        (resume_issue / "notes.txt").write_text("still\n", encoding="utf-8")
        resumed = dispatch_phrase(resume_home, "Resume my unfinished task")
        self.assertEqual(resumed.action, "resume")
        self.assertEqual(
            json.loads((resume_issue / "state.json").read_text(encoding="utf-8"))["status"],
            "active",
        )
        self.assertEqual((resume_issue / "notes.txt").read_text(encoding="utf-8"), "still\n")

        discard_home = self.extra_home()
        discard_issue = discard_home / ".pinata-factory" / "worktrees" / "widget" / "9"
        discard_issue.mkdir(parents=True)
        (discard_issue / "state.json").write_text(json.dumps({"status": "unfinished"}), encoding="utf-8")
        kept = discard_home / ".pinata-factory" / "worktrees" / "widget" / "keep.txt"
        kept.write_text("stay\n", encoding="utf-8")
        discarded = dispatch_phrase(discard_home, "Discard my unfinished task")
        self.assertEqual(discarded.action, "discard")
        self.assertFalse(discard_issue.exists())
        self.assertEqual(kept.read_text(encoding="utf-8"), "stay\n")
        self.assertTrue((discard_home / ".pinata-factory").exists())

        uninstall_home = self.extra_home()
        self.present_engines(uninstall_home)
        install_factory(uninstall_home)
        project = uninstall_home / "checkout"
        project.mkdir()
        (project / "README.md").write_text("project\n", encoding="utf-8")
        kept_skill = uninstall_home / ".claude" / "skills" / "my-notes"
        kept_skill.mkdir()
        (kept_skill / "SKILL.md").write_text("local skill\n", encoding="utf-8")
        with patch("scripts.global_factory_setup.apply_update") as apply_spy, patch(
            "scripts.global_factory_setup.discard_worktree"
        ) as discard_spy:
            removed = dispatch_phrase(uninstall_home, "Uninstall the Factory")
            apply_spy.assert_not_called()
            discard_spy.assert_not_called()
        self.assertEqual(removed.action, "uninstall")
        self.assertFalse((uninstall_home / ".pinata-factory").exists())
        self.assertEqual((project / "README.md").read_text(encoding="utf-8"), "project\n")
        self.assertEqual((kept_skill / "SKILL.md").read_text(encoding="utf-8"), "local skill\n")

    def test_setup_links_command_and_leaves_project_untouched(self):
        self.present_engines(self.home)
        project = Path(self.temp.name) / "app"
        project.mkdir()
        (project / "keep.txt").write_text("stay\n", encoding="utf-8")
        before = file_snapshot(project)
        previous = os.getcwd()
        os.chdir(project)
        self.addCleanup(lambda: os.chdir(previous))
        bin_dir = self.home / ".local" / "bin"
        with patch.dict(os.environ, {"HOME": str(self.home), "PATH": str(bin_dir)}):
            code = main(["setup"])
        self.assertEqual(code, 0)
        self.assertEqual(file_snapshot(project), before)
        self.assertFalse((project / ".factory.yml").exists())
        link = bin_dir / "factory"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), (REPO / "scripts" / "factory").resolve())
        state = json.loads((self.home / ".pinata-factory" / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(Path(state["source_checkout"]), REPO.resolve())

    def test_update_uses_recorded_checkout_and_stops_when_dirty(self):
        project = Path(self.temp.name) / "app"
        project.mkdir()
        (project / "keep.txt").write_text("stay\n", encoding="utf-8")
        checkout = Path(self.temp.name) / "hub"
        checkout.mkdir()
        factory = self.home / ".pinata-factory"
        factory.mkdir()
        (factory / "state.json").write_text(
            json.dumps({"source_checkout": str(checkout)}),
            encoding="utf-8",
        )
        calls: list[tuple[Path, list[str]]] = []

        def clean(cwd: Path, args: list[str]):
            calls.append((Path(cwd), list(args)))
            return subprocess.CompletedProcess(args, 0, "", "")

        with patch("scripts.global_factory_setup.apply_update") as update:
            code = factory_update(self.home, runner=clean)
        self.assertEqual(code, 0)
        self.assertEqual(calls[0], (checkout, ["status", "--porcelain"]))
        self.assertEqual(calls[1], (checkout, ["pull", "--ff-only"]))
        self.assertEqual(update.call_args.kwargs["source_root"], checkout)
        self.assertEqual((project / "keep.txt").read_text(encoding="utf-8"), "stay\n")
        self.assertFalse((project / ".factory.yml").exists())

        def dirty(cwd: Path, args: list[str]):
            return subprocess.CompletedProcess(args, 0, " M README.md\n", "")

        with patch("scripts.global_factory_setup.apply_update") as update:
            stopped = factory_update(self.home, runner=dirty)
        self.assertEqual(stopped, 1)
        update.assert_not_called()

    def test_unknown_factory_command_exits(self):
        with patch.dict(os.environ, {"HOME": str(self.home)}):
            code = main(["nope"])
        self.assertEqual(code, 2)
        self.assertFalse((self.home / ".pinata-factory").exists())

    def test_link_notice_when_bin_dir_is_off_path(self):
        with patch.dict(os.environ, {"PATH": "/usr/bin"}):
            notice = link_factory_command(self.home, REPO)
        self.assertEqual(notice, 'export PATH="$HOME/.local/bin:$PATH"')
        self.assertTrue((self.home / ".local" / "bin" / "factory").is_symlink())

    def test_factory_use_registers_project_and_keeps_existing_contract(self):
        from scripts.scaffold_project import CLEAN_PRODUCT_AGENTS

        self.assertEqual(PRODUCT_AGENTS, CLEAN_PRODUCT_AGENTS)
        project = Path(self.temp.name) / "my-app"
        project.mkdir()
        (project / "package.json").write_text("{}\n", encoding="utf-8")
        code = factory_use(self.home, project)
        self.assertEqual(code, 0)
        config = yaml.safe_load((project / ".factory.yml").read_text(encoding="utf-8"))
        self.assertEqual(config["name"], "my-app")
        self.assertEqual(config["framework"], "node")
        self.assertEqual(config["verify_command"], "npm test")
        self.assertEqual((project / "AGENTS.md").read_text(encoding="utf-8"), PRODUCT_AGENTS)
        self.assertFalse((project / ".agents").exists())
        registry = json.loads(
            (self.home / ".pinata-factory" / "projects.json").read_text(encoding="utf-8")
        )
        self.assertEqual(registry["projects"][0]["path"], str(project.resolve()))

        (project / "AGENTS.md").write_text("local rules\n", encoding="utf-8")
        (project / ".factory.yml").write_text(
            "name: my-app\nframework: node\nbase_branch: main\nverify_command: npm run check\n",
            encoding="utf-8",
        )
        again = factory_use(self.home, project)
        self.assertEqual(again, 0)
        self.assertEqual((project / "AGENTS.md").read_text(encoding="utf-8"), "local rules\n")
        kept = yaml.safe_load((project / ".factory.yml").read_text(encoding="utf-8"))
        self.assertEqual(kept["verify_command"], "npm run check")
        self.assertFalse((project / ".agents").exists())


if __name__ == "__main__":
    unittest.main()
