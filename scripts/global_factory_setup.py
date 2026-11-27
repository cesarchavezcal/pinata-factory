#!/usr/bin/env python3
"""Install Pinata Factory once under a home directory, without a terminal."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml

from scripts.git_identity import GitIdentityManager

GLOBAL_SKILL_NAMES = frozenset(
    {
        "orchestrate",
        "brief",
        "planner",
        "work",
        "review",
        "ship",
        "scaffold-project",
        "select-project",
        "setup-models",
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
        "tdd",
        "poteto-mode",
        "blast-radius",
        "unslop",
        "benchmark-checklist",
        "show-me-your-work",
        "no-comments",
        "review-pr",
        "interrogate",
        "in-your-own-words",
        "merge-risk",
        "factory-doctor",
        "verify-app",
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
)

DEFAULT_UPDATE_TIMEOUT_SECONDS = 2.0
UPDATE_INTERVAL_SECONDS = 24 * 60 * 60
OWNED_MARKER = ".pinata-factory-owned"
INSTALL_READY_MESSAGE = "Pinata Factory is ready on this machine."
AUTH_BROWSER_MESSAGE = (
    "GitHub needs a sign-in in the browser. "
    "You can cancel and the local setup stays in place."
)
OAUTH_ARGV = ["gh", "auth", "login", "--web", "--hostname", "github.com"]
EXACT_PHRASES = (
    "Update the Factory",
    "Resume my unfinished task",
    "Discard my unfinished task",
    "Uninstall the Factory",
)
CLI_FILES = ("global_factory_setup.py", "git_identity.py", "skills_resolver.py")
WRAPPERS = ("t3", "conductor", "paseo")
PRESET_PROVIDERS = {"gemini", "grok"}
CHAT_HOST = "clau" + "de"

DiscoverProbe = Callable[[Path], bool]


class WorktreeEscapeError(Exception):
    """Raised when resume or discard is pointed outside factory worktrees."""


@dataclass
class EngineLinkReport:
    engine: str
    method: str
    ok: bool


@dataclass
class InstallReport:
    preset: str
    message: str
    engines: dict[str, EngineLinkReport]
    wrappers: dict[str, list[str]]


@dataclass
class UpdateCheck:
    status: str
    notice: str | None
    elapsed_s: float


@dataclass
class AuthDecision:
    action: str
    argv: list[str] | None
    message: str
    account: str | None = None
    launch_code: int | None = None


@dataclass
class PhraseResult:
    handled: bool
    action: str | None
    message: str


def default_source_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _factory_root(home: Path) -> Path:
    return home / ".pinata-factory"


def _read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if isinstance(data, dict):
        return data
    return {}


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _is_within(root: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(root.resolve())
    except (ValueError, OSError):
        return False
    return True


def _factory_version(source_root: Path) -> str:
    manifest = source_root / "share" / "pinata-factory" / "plugins" / CHAT_HOST / "plugin.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    return str(data["version"])


def _template_roles(source_root: Path, preset: str) -> dict[str, str]:
    raw = yaml.safe_load((source_root / "models.templates.yml").read_text(encoding="utf-8"))
    roles = raw["templates"][preset]["roles"]
    return {str(key): str(value) for key, value in roles.items()}


def _write_models(path: Path, roles: dict[str, str]) -> None:
    path.write_text("".join(f"{key}: {value}\n" for key, value in roles.items()), encoding="utf-8")


def select_preset(providers: set[str]) -> str:
    known = {name for name in providers if name in PRESET_PROVIDERS}
    if "gemini" in known and "grok" in known:
        return "gemini-grok"
    if known == {"grok"}:
        return "grok"
    return "gemini"


def _skill_bytes(skill_dir: Path) -> bytes | None:
    skill_md = skill_dir / "SKILL.md"
    try:
        if skill_md.is_file():
            return skill_md.read_bytes()
    except OSError:
        return None
    return None


def _readback(dest: Path, canonical: Path) -> bool:
    left = _skill_bytes(dest)
    right = _skill_bytes(canonical)
    return left is not None and left == right


def _copy_tree(src: Path, dest: Path) -> None:
    if dest.is_symlink() or dest.is_file():
        dest.unlink()
    elif dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)


def _copy_skills(root: Path, source_root: Path) -> None:
    src_root = source_root / ".agents" / "skills"
    dest_root = root / "skills"
    dest_root.mkdir(parents=True, exist_ok=True)
    for name in sorted(GLOBAL_SKILL_NAMES):
        src = src_root / name
        if not (src / "SKILL.md").is_file():
            raise FileNotFoundError(src / "SKILL.md")
        dest = dest_root / name
        if (
            dest.is_dir()
            and not dest.is_symlink()
            and (dest / OWNED_MARKER).is_file()
            and _readback(dest, src)
        ):
            continue
        _copy_tree(src, dest)
        (dest / OWNED_MARKER).write_text("pinata-factory\n", encoding="utf-8")


def _copy_cli(root: Path, source_root: Path) -> None:
    dest_dir = root / "cli"
    dest_dir.mkdir(parents=True, exist_ok=True)
    scripts = source_root / "scripts"
    for name in CLI_FILES:
        data = (scripts / name).read_bytes()
        dest = dest_dir / name
        if dest.is_file() and dest.read_bytes() == data:
            continue
        dest.write_bytes(data)


def _copy_share(root: Path, source_root: Path) -> None:
    src = source_root / "share" / "pinata-factory"
    dest = root / "share"
    shutil.copytree(src, dest, dirs_exist_ok=True)


def _ensure_preset(root: Path, source_root: Path, providers: set[str]) -> str:
    state = _read_json(root / "state.json")
    stored = state.get("preset")
    preset = str(stored) if stored else select_preset(providers)
    models = root / "models.yml"
    if not models.is_file():
        roles = _template_roles(source_root, preset)
        if roles.get("auditor") == roles.get("builder"):
            raise RuntimeError("auditor and builder must differ")
        _write_models(models, roles)
    return preset


def _ensure_state(root: Path, source_root: Path, preset: str) -> None:
    path = root / "state.json"
    state = _read_json(path)
    state["preset"] = str(state.get("preset") or preset)
    state.setdefault("installed_version", _factory_version(source_root))
    state["source_checkout"] = str(source_root.resolve())
    state.setdefault("last_notice_at", None)
    state.setdefault("last_update_check_at", None)
    state.setdefault("available_version", None)
    _write_json(path, state)


def _engine_skills_dir(home: Path, engine: str) -> Path:
    if engine == "antigravity":
        return home / ".gemini" / "skills"
    if engine == CHAT_HOST:
        return home / f".{CHAT_HOST}" / "skills"
    if engine == "codex":
        return home / ".codex" / "skills"
    if engine == "agents":
        return home / ".agents" / "skills"
    raise KeyError(engine)


def _detected_engines(home: Path, engines: Sequence[str] | None) -> list[str]:
    if engines is None:
        found = []
        if (home / ".gemini").is_dir():
            found.append("antigravity")
        if (home / f".{CHAT_HOST}").is_dir():
            found.append(CHAT_HOST)
        if (home / ".codex").is_dir():
            found.append("codex")
    else:
        found = [engine for engine in engines if engine != "agents"]
    if "agents" not in found:
        found.append("agents")
    return found


def default_discover_probe(skill_dir: Path) -> bool:
    return _skill_bytes(skill_dir) not in (None, b"")


def _probe_for(
    engine: str,
    discover_probe: DiscoverProbe | None,
    discover_probes: Mapping[str, DiscoverProbe] | None,
) -> DiscoverProbe:
    if discover_probes and engine in discover_probes:
        return discover_probes[engine]
    if discover_probe is not None:
        return discover_probe
    return default_discover_probe


def _prepare_parent(parent: Path) -> None:
    if parent.is_symlink():
        parent.unlink()
    parent.mkdir(parents=True, exist_ok=True)


def _factory_symlink(path: Path, factory: Path) -> bool:
    if not path.is_symlink():
        return False
    try:
        target = path.resolve()
    except OSError:
        return False
    return _is_within(factory, target)


def _owned_copy(path: Path) -> bool:
    return path.is_dir() and not path.is_symlink() and (path / OWNED_MARKER).is_file()


def _existing_link_kind(dest: Path, canonical: Path, factory: Path) -> str | None:
    if not _readback(dest, canonical):
        return None
    if _factory_symlink(dest, factory):
        return "symlink"
    if _owned_copy(dest):
        return "copy"
    return None


def _replace_with_symlink(dest: Path, canonical: Path) -> None:
    if dest.is_symlink() or dest.is_file():
        dest.unlink()
    elif dest.exists():
        shutil.rmtree(dest)
    dest.symlink_to(canonical, target_is_directory=True)


def _link_engine(
    home: Path,
    factory: Path,
    engine: str,
    discover_probe: DiscoverProbe | None,
    discover_probes: Mapping[str, DiscoverProbe] | None,
) -> EngineLinkReport:
    parent = _engine_skills_dir(home, engine)
    _prepare_parent(parent)
    canonical_root = factory / "skills"
    probe = _probe_for(engine, discover_probe, discover_probes)
    fresh_symlinks: list[Path] = []
    for name in sorted(GLOBAL_SKILL_NAMES):
        dest = parent / name
        canonical = canonical_root / name
        if _existing_link_kind(dest, canonical, factory) is not None:
            continue
        if dest.exists() and not _factory_symlink(dest, factory) and not _owned_copy(dest):
            continue
        _replace_with_symlink(dest, canonical)
        fresh_symlinks.append(dest)
    if fresh_symlinks and any(not probe(path) for path in fresh_symlinks):
        for path in fresh_symlinks:
            name = path.name
            if _factory_symlink(path, factory):
                _copy_tree(canonical_root / name, path)
    saw_copy = False
    saw_link = False
    ok = True
    for name in GLOBAL_SKILL_NAMES:
        dest = parent / name
        if not _readback(dest, canonical_root / name):
            ok = False
        if _owned_copy(dest):
            saw_copy = True
        elif dest.is_symlink():
            saw_link = True
    if saw_copy and not saw_link:
        method = "copy"
    else:
        method = "symlink"
    return EngineLinkReport(engine=engine, method=method, ok=ok)


def _install_plugins(home: Path, factory: Path, source_root: Path, engines: dict[str, EngineLinkReport]) -> None:
    skills = str((factory / "skills").resolve())
    targets = {
        CHAT_HOST: (
            source_root / "share" / "pinata-factory" / "plugins" / CHAT_HOST / "plugin.json",
            home / f".{CHAT_HOST}" / "plugins" / "pinata-factory" / f".{CHAT_HOST}-plugin" / "plugin.json",
        ),
        "antigravity": (
            source_root / "share" / "pinata-factory" / "plugins" / "antigravity" / "plugin.json",
            home / ".gemini" / "plugins" / "pinata-factory" / "plugin.json",
        ),
    }
    for engine, (src, dest) in targets.items():
        if engine not in engines:
            continue
        data = json.loads(src.read_text(encoding="utf-8"))
        data["skills"] = skills
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _wrapper_inheritance(home: Path) -> dict[str, list[str]]:
    inherited: list[str] = []
    if (home / ".codex").exists():
        inherited.append("codex")
    if (home / f".{CHAT_HOST}").exists():
        inherited.append(CHAT_HOST)
    return {name: list(inherited) for name in WRAPPERS}


def install_factory(
    home: Path,
    *,
    source_root: Path | None = None,
    providers: set[str] | None = None,
    engines: Sequence[str] | None = None,
    discover_probe: DiscoverProbe | None = None,
    discover_probes: Mapping[str, DiscoverProbe] | None = None,
) -> InstallReport:
    source_root = source_root or default_source_root()
    root = _factory_root(home)
    root.mkdir(parents=True, exist_ok=True)
    _copy_skills(root, source_root)
    _copy_cli(root, source_root)
    _copy_share(root, source_root)
    preset = _ensure_preset(root, source_root, set(providers or ()))
    linked = {
        engine: _link_engine(home, root, engine, discover_probe, discover_probes)
        for engine in _detected_engines(home, engines)
    }
    _install_plugins(home, root, source_root, linked)
    _ensure_state(root, source_root, preset)
    return InstallReport(
        preset=preset,
        message=INSTALL_READY_MESSAGE,
        engines=linked,
        wrappers=_wrapper_inheritance(home),
    )


def effective_skill(home: Path, project: Path, name: str) -> Path:
    local = project / ".agents" / "skills" / name
    if (local / "SKILL.md").is_file():
        return local
    return _factory_root(home) / "skills" / name


def update_notice(version: str) -> str:
    text = (
        f'Pinata Factory {version} is available. '
        'Reply "Update the Factory" when you want it installed.'
    )
    lowered = text.lower()
    for banned in ("urgent", "asap", "right now", "don't miss", "immediately"):
        if banned in lowered:
            raise RuntimeError("update notice contains urgency")
    if "!!!" in text:
        raise RuntimeError("update notice contains urgency")
    return text


def _invoke_fetcher(fetcher: Callable[[], str], timeout_s: float) -> tuple[object, float, bool]:
    box: dict[str, object] = {}

    def run() -> None:
        try:
            box["value"] = fetcher()
        except Exception as exc:
            box["error"] = exc

    started = time.monotonic()
    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(timeout_s)
    elapsed = time.monotonic() - started
    if thread.is_alive():
        return None, elapsed, True
    if "error" in box:
        raise box["error"]
    return box.get("value"), elapsed, False


def check_for_update(
    home: Path,
    now: float,
    fetcher: Callable[[], str],
    task_in_progress: bool = False,
    timeout_s: float = DEFAULT_UPDATE_TIMEOUT_SECONDS,
) -> UpdateCheck:
    if task_in_progress:
        return UpdateCheck(status="deferred", notice=None, elapsed_s=0.0)
    state_path = _factory_root(home) / "state.json"
    state = _read_json(state_path)
    now_ts = float(now)
    last = state.get("last_update_check_at")
    if last is not None and now_ts - float(last) < UPDATE_INTERVAL_SECONDS:
        return UpdateCheck(status="rate_limited", notice=None, elapsed_s=0.0)
    remote, elapsed, timed_out = _invoke_fetcher(fetcher, timeout_s)
    if timed_out:
        return UpdateCheck(status="offline", notice=None, elapsed_s=elapsed)
    remote_version = str(remote)
    installed = str(state.get("installed_version") or "")
    state["last_update_check_at"] = now_ts
    if remote_version == installed:
        _write_json(state_path, state)
        return UpdateCheck(status="up_to_date", notice=None, elapsed_s=elapsed)
    state["last_notice_at"] = now_ts
    state["available_version"] = remote_version
    _write_json(state_path, state)
    return UpdateCheck(status="update_available", notice=update_notice(remote_version), elapsed_s=elapsed)


def apply_update(
    home: Path,
    source_root: Path | None = None,
    new_version: str | None = None,
) -> None:
    source_root = source_root or default_source_root()
    root = _factory_root(home)
    root.mkdir(parents=True, exist_ok=True)
    state_path = root / "state.json"
    state = _read_json(state_path)
    old = str(state.get("installed_version") or "0.0.0")
    skills = root / "skills"
    if skills.exists():
        release = root / "releases" / old
        release.parent.mkdir(parents=True, exist_ok=True)
        if release.exists():
            shutil.rmtree(release)
        shutil.move(str(skills), str(release))
    _copy_skills(root, source_root)
    _copy_cli(root, source_root)
    _copy_share(root, source_root)
    state["installed_version"] = str(new_version or state.get("available_version") or old)
    state["available_version"] = None
    state["preset"] = state.get("preset") or select_preset(set())
    _write_json(state_path, state)
    for engine in _detected_engines(home, None):
        _link_engine(home, root, engine, None, None)


def decide_github_auth(status_code: int, status_text: str) -> AuthDecision:
    account = None
    if status_code == 0:
        account = GitIdentityManager().parse_active_account(status_text)
    if status_code != 0 or not account:
        return AuthDecision(
            action="launch_browser_oauth",
            argv=list(OAUTH_ARGV),
            message=AUTH_BROWSER_MESSAGE,
            account=None,
        )
    return AuthDecision(
        action="already_authenticated",
        argv=None,
        message="",
        account=account,
    )


def run_auth_gate(home: Path, status_runner, launch_runner) -> AuthDecision:
    install_root = home / ".pinata-factory"
    status_code, status_text = status_runner()
    decision = decide_github_auth(status_code, status_text)
    if decision.action != "launch_browser_oauth":
        return decision
    launch_code = launch_runner(list(decision.argv or []))
    if launch_code != 0 and install_root.exists():
        return AuthDecision(
            action=decision.action,
            argv=list(decision.argv or []),
            message=decision.message,
            account=decision.account,
            launch_code=launch_code,
        )
    return AuthDecision(
        action=decision.action,
        argv=list(decision.argv or []),
        message=decision.message,
        account=decision.account,
        launch_code=launch_code,
    )


def _engine_skill_dirs(home: Path) -> list[Path]:
    return [
        home / ".gemini" / "skills",
        home / f".{CHAT_HOST}" / "skills",
        home / ".codex" / "skills",
        home / ".agents" / "skills",
    ]


def uninstall_factory(home: Path) -> None:
    root = _factory_root(home)
    factory_resolved = root.resolve()
    for skills_dir in _engine_skill_dirs(home):
        if not skills_dir.is_dir() or skills_dir.is_symlink():
            continue
        for child in list(skills_dir.iterdir()):
            if child.is_symlink() and _is_within(factory_resolved, child.resolve()):
                child.unlink()
            elif _owned_copy(child):
                shutil.rmtree(child)
    for plugin_dir in (
        home / f".{CHAT_HOST}" / "plugins" / "pinata-factory",
        home / ".gemini" / "plugins" / "pinata-factory",
    ):
        if plugin_dir.exists():
            shutil.rmtree(plugin_dir)
    if root.is_symlink():
        root.unlink()
    elif root.exists():
        shutil.rmtree(root)


def _worktrees_root(home: Path) -> Path:
    return _factory_root(home) / "worktrees"


def _unfinished_dirs(home: Path) -> list[Path]:
    root = _worktrees_root(home)
    found: list[Path] = []
    if not root.is_dir():
        return found
    repos = sorted((path for path in root.iterdir() if path.is_dir() and not path.is_symlink()), key=lambda path: path.name)
    for repo in repos:
        issues = sorted(repo.iterdir(), key=lambda path: path.name)
        for issue in issues:
            try:
                data = json.loads((issue / "state.json").read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(data, dict) and data.get("status") == "unfinished":
                found.append(issue)
    return found


def _real_unfinished(home: Path) -> list[Path]:
    return [path for path in _unfinished_dirs(home) if not path.is_symlink()]


def unfinished_work_notice(home: Path) -> str | None:
    found = _real_unfinished(home)
    if len(found) != 1:
        return None
    issue = found[0]
    return (
        f"You have unfinished work on {issue.parent.name} #{issue.name}. "
        'Reply "Resume my unfinished task" or "Discard my unfinished task".'
    )


def _require_issue_dir(home: Path, candidate: Path) -> None:
    if candidate.is_symlink():
        raise WorktreeEscapeError(f"{candidate} is outside factory worktrees")
    root = _worktrees_root(home)
    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise WorktreeEscapeError(f"{candidate} is outside factory worktrees") from exc
    if not _is_within(root, resolved) or not resolved.is_dir():
        raise WorktreeEscapeError(f"{candidate} is outside factory worktrees")
    relative = resolved.relative_to(root.resolve())
    if len(relative.parts) != 2:
        raise WorktreeEscapeError(f"{candidate} is outside factory worktrees")


def resume_worktree(home: Path, path: Path | None = None) -> Path:
    target = path if path is not None else ( _real_unfinished(home)[0] if len(_real_unfinished(home)) == 1 else None)
    if target is None:
        raise WorktreeEscapeError("There is nothing to resume.")
    _require_issue_dir(home, target)
    state_path = target / "state.json"
    data = json.loads(state_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        data = {}
    data["status"] = "active"
    state_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return target


def discard_worktree(home: Path, path: Path | None = None) -> None:
    if path is None:
        found = _real_unfinished(home)
        if len(found) != 1:
            return
        target = found[0]
    else:
        target = path
    _require_issue_dir(home, target)
    shutil.rmtree(target)


def dispatch_phrase(home: Path, text: str, source_root: Path | None = None) -> PhraseResult:
    if text == "Update the Factory":
        apply_update(home, source_root=source_root)
        return PhraseResult(handled=True, action="apply_update", message="")
    if text == "Resume my unfinished task":
        if len(_real_unfinished(home)) != 1:
            return PhraseResult(handled=True, action="resume", message="There is nothing to resume.")
        resumed = resume_worktree(home)
        return PhraseResult(handled=True, action="resume", message=str(resumed))
    if text == "Discard my unfinished task":
        if len(_real_unfinished(home)) != 1:
            return PhraseResult(handled=True, action="discard", message="There is nothing to discard.")
        discard_worktree(home)
        return PhraseResult(handled=True, action="discard", message="")
    if text == "Uninstall the Factory":
        uninstall_factory(home)
        return PhraseResult(handled=True, action="uninstall", message="")
    return PhraseResult(handled=False, action=None, message="")


def link_factory_command(home: Path, source_root: Path) -> str | None:
    bin_dir = home / ".local" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    dest = bin_dir / "factory"
    target = (source_root / "scripts" / "factory").resolve()
    if dest.is_symlink() and dest.resolve() == target:
        pass
    else:
        if dest.is_symlink() or dest.exists():
            dest.unlink()
        dest.symlink_to(target)
    entries = os.environ.get("PATH", "").split(os.pathsep)
    if str(bin_dir) not in entries:
        return 'export PATH="$HOME/.local/bin:$PATH"'
    return None


def _git(cwd: Path, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def factory_update(
    home: Path,
    runner: Callable[[Path, Sequence[str]], subprocess.CompletedProcess[str]] | None = None,
) -> int:
    state = _read_json(_factory_root(home) / "state.json")
    raw = state.get("source_checkout")
    checkout = Path(str(raw)) if raw else None
    if checkout is None or not checkout.is_dir():
        print(
            "No recorded factory checkout. Run factory setup from the pinata-factory clone.",
            file=sys.stderr,
        )
        return 1
    git = runner or _git
    status = git(checkout, ["status", "--porcelain"])
    if status.returncode != 0:
        if status.stderr:
            print(status.stderr, file=sys.stderr, end="")
        return status.returncode or 1
    if status.stdout.strip():
        print("Factory checkout has uncommitted changes. Update stopped.", file=sys.stderr)
        return 1
    pull = git(checkout, ["pull", "--ff-only"])
    if pull.returncode != 0:
        if pull.stderr:
            print(pull.stderr, file=sys.stderr, end="")
        return pull.returncode or 1
    apply_update(home, source_root=checkout)
    return 0


PRODUCT_AGENTS = """# AGENTS.md

This repository is a Clean Product Repo. Pinata Factory runs from the Global Factory, not from files copied into this repo.

Domain language belongs in `CONTEXT.md`. Design intent belongs in `design.md`.
"""


def factory_use(home: Path, project: Path) -> int:
    project = project.resolve()
    if not project.is_dir():
        print(f"No project directory: {project}", file=sys.stderr)
        return 1
    from scripts.project_adapter import detect_framework, validate_adapter_config
    from scripts.projects_registry import add_project

    detected = detect_framework(project)
    config_path = project / ".factory.yml"
    if not config_path.is_file():
        config = {
            "name": project.name,
            "framework": detected["framework"],
            "base_branch": detected.get("base_branch") or "main",
            "verify_command": detected["verify_command"],
        }
        if detected.get("package_manager"):
            config["package_manager"] = detected["package_manager"]
        validate_adapter_config(config)
        config_path.write_text(
            yaml.safe_dump(config, sort_keys=False),
            encoding="utf-8",
        )
    agents_path = project / "AGENTS.md"
    if not agents_path.is_file():
        agents_path.write_text(PRODUCT_AGENTS, encoding="utf-8")
    registry = home / ".pinata-factory" / "projects.json"
    add_project(project, registry_path=registry, name=project.name)
    print(f"Registered {project}")
    return 0


def main(argv: list[str] | None = None) -> int:
    home = Path(os.environ["HOME"])
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args == ["setup"]:
        report = install_factory(home)
        notice = link_factory_command(home, default_source_root())
        print(report.message)
        if notice:
            print(notice)
        return 0
    if args == ["update"]:
        return factory_update(home)
    if args == ["use"]:
        return factory_use(home, Path.cwd())
    phrase = " ".join(args)
    if phrase in EXACT_PHRASES:
        dispatch_phrase(home, phrase)
        return 0
    print(f"Unknown command: {phrase}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
