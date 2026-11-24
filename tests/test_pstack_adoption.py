"""Structural tests for Issue #280 curated pstack skill adoption and wiring."""

import os
import re
import sys
import unittest
from pathlib import Path
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from scripts import lint_factory
from scripts import validate_models

CURATED_PSTACK_SKILLS = (
    "arena",
    "in-your-own-words",
    "reframe",
    "how",
    "architect",
    "blast-radius",
    "unslop",
    "benchmark-checklist",
    "show-me-your-work",
)
EXCLUDED_COLLIDING_SKILLS = (
    "setup-pstack",
    "reflect",
    "create-skill",
    "cursor-team-kit",
)
PRESERVED_SUBZERO_SKILLS = (
    "no-comments",
    "ship",
    "orchestrate",
    "brief",
    "planner",
    "work",
    "review",
    "tdd",
    "wayfinder",
    "grill-with-docs",
    "interface-engineering",
    "poteto-mode",
    "interrogate",
)
STAGE_AGENT_EXPECTED_SKILLS = {
    "brief": {"brief", "reframe"},
    "planner": {
        "wayfinder",
        "grill-with-docs",
        "domain-modeling",
        "interface-engineering",
        "to-spec",
        "to-tickets",
        "reframe",
        "how",
        "architect",
    },
    "work": {"tdd", "poteto-mode", "blast-radius", "unslop"},
    "review": {
        "break-ui",
        "match",
        "viewports",
        "review-pr",
        "interrogate",
        "arena",
        "in-your-own-words",
    },
}


def _parse_frontmatter(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return {}
    parsed = yaml.safe_load(parts[1])
    return parsed if isinstance(parsed, dict) else {}


def _extract_catalog_skill_links(catalog_path: Path) -> set[str]:
    text = catalog_path.read_text(encoding="utf-8")
    return set(re.findall(r"\[[^\]]+\]\(\.agents/skills/([^/]+)/SKILL\.md\)", text))


def _extract_backticked_tokens(doc_path: Path) -> set[str]:
    text = doc_path.read_text(encoding="utf-8")
    return set(re.findall(r"`([a-z0-9-]+)`", text))


def _check_arena_adaptation(arena_path: Path) -> tuple[bool, bool, bool]:
    text = arena_path.read_text(encoding="utf-8")
    has_models_yml = "models.yml" in text
    has_auditor_guard = "auditor != builder" in text
    has_cursor_rules = "pstack-models.mdc" in text
    return has_models_yml, has_auditor_guard, has_cursor_rules


class TestPstackAdoption(unittest.TestCase):
    def test_curated_skills_exist_with_matching_yaml_frontmatter(self):
        skills_dir = ROOT_DIR / ".agents" / "skills"
        for name in CURATED_PSTACK_SKILLS:
            skill_md = skills_dir / name / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing {skill_md}")
            fm = _parse_frontmatter(skill_md)
            self.assertEqual(fm.get("name"), name, f"Frontmatter name mismatch in {skill_md}")
            self.assertTrue(
                isinstance(fm.get("description"), str) and len(fm["description"].strip()) > 0,
                f"Frontmatter description missing in {skill_md}",
            )

        decision_template = skills_dir / "show-me-your-work" / "references" / "decision-log-template.tsv"
        log_script = skills_dir / "show-me-your-work" / "scripts" / "log.sh"
        self.assertTrue(decision_template.is_file(), f"Missing {decision_template}")
        self.assertTrue(log_script.is_file(), f"Missing {log_script}")
        self.assertTrue(os.access(log_script, os.X_OK), f"{log_script} must be executable")

    def test_excluded_colliding_skills_absent_and_subzero_skills_preserved(self):
        skills_dir = ROOT_DIR / ".agents" / "skills"
        for excluded in EXCLUDED_COLLIDING_SKILLS:
            self.assertFalse(
                (skills_dir / excluded).exists(),
                f"Colliding pstack skill '{excluded}' must not be installed",
            )
        for preserved in PRESERVED_SUBZERO_SKILLS:
            self.assertTrue(
                (skills_dir / preserved / "SKILL.md").is_file(),
                f"Preserved Subzero skill '{preserved}/SKILL.md' missing",
            )

    def test_stage_agents_wire_curated_skills_and_thin_runners_under_5kb(self):
        agents_dir = ROOT_DIR / ".agents" / "agents"
        skills_dir = ROOT_DIR / ".agents" / "skills"
        for agent_name, expected_skills in STAGE_AGENT_EXPECTED_SKILLS.items():
            agent_file = agents_dir / f"{agent_name}.md"
            self.assertTrue(agent_file.is_file(), f"Missing {agent_file}")
            fm = _parse_frontmatter(agent_file)
            declared_skills = set(fm.get("skills") or [])
            missing = expected_skills - declared_skills
            self.assertEqual(
                missing,
                set(),
                f".agents/agents/{agent_name}.md missing skills in frontmatter: {sorted(missing)}",
            )

            runner_file = skills_dir / agent_name / "SKILL.md"
            self.assertTrue(runner_file.is_file(), f"Missing {runner_file}")
            self.assertLess(
                runner_file.stat().st_size,
                5120,
                f"{runner_file} must stay under 5 KB",
            )
            runner_tokens = _extract_backticked_tokens(runner_file)
            if agent_name == "brief":
                missing_refs = {"reframe"} - runner_tokens
            elif agent_name == "planner":
                missing_refs = {"reframe", "how", "architect"} - runner_tokens
            elif agent_name == "work":
                missing_refs = {"blast-radius", "unslop"} - runner_tokens
            else:
                missing_refs = {"arena", "in-your-own-words", "interrogate"} - runner_tokens
            self.assertEqual(
                missing_refs,
                set(),
                f"{runner_file} missing documented sub-skills: {sorted(missing_refs)}",
            )

    def test_catalogs_include_all_curated_pstack_skills(self):
        skills_links = _extract_catalog_skill_links(ROOT_DIR / "SKILLS.md")
        missing_in_catalog = set(CURATED_PSTACK_SKILLS) - skills_links
        self.assertEqual(
            missing_in_catalog,
            set(),
            f"SKILLS.md missing SKILL.md links for: {sorted(missing_in_catalog)}",
        )

        index_tokens = _extract_backticked_tokens(ROOT_DIR / "SKILL-INDEX.md")
        missing_in_index = set(CURATED_PSTACK_SKILLS) - index_tokens
        self.assertEqual(
            missing_in_index,
            set(),
            f"SKILL-INDEX.md missing entries for: {sorted(missing_in_index)}",
        )

    def test_arena_adapted_and_factory_linters_pass(self):
        arena_path = ROOT_DIR / ".agents" / "skills" / "arena" / "SKILL.md"
        self.assertTrue(arena_path.is_file(), f"Missing {arena_path}")
        has_models_yml, has_auditor_guard, has_cursor_rules = _check_arena_adaptation(arena_path)
        self.assertTrue(has_models_yml, "arena/SKILL.md must resolve roles via models.yml")
        self.assertTrue(has_auditor_guard, "arena/SKILL.md must enforce auditor != builder")
        self.assertFalse(has_cursor_rules, "arena/SKILL.md must not reference pstack-models.mdc")

        model_and_drift_violations = lint_factory.run_lint(
            ROOT_DIR,
            ["SUBZERO001", "SUBZERO008"],
            [ROOT_DIR / ".agents", ROOT_DIR / "SKILLS.md", ROOT_DIR / "SKILL-INDEX.md"],
        )
        self.assertEqual(
            [v.format() for v in model_and_drift_violations],
            [],
            "lint_factory SUBZERO001/008 failed on .agents, SKILLS.md, or SKILL-INDEX.md",
        )

        link_and_path_targets = [
            ROOT_DIR / ".agents" / "agents",
            ROOT_DIR / "SKILLS.md",
            ROOT_DIR / "SKILL-INDEX.md",
            *[ROOT_DIR / ".agents" / "skills" / name for name in CURATED_PSTACK_SKILLS],
            *[ROOT_DIR / ".agents" / "skills" / name for name in ("brief", "planner", "work", "review")],
        ]
        subzero006_violations = lint_factory.run_lint(
            ROOT_DIR,
            ["SUBZERO006"],
            link_and_path_targets,
        )
        self.assertEqual(
            [v.format() for v in subzero006_violations],
            [],
            "lint_factory SUBZERO006 failed on adopted/modified agent & skill docs",
        )

        test_hygiene_violations = lint_factory.run_lint(
            ROOT_DIR,
            ["SUBZERO004", "SUBZERO007"],
            [
                ROOT_DIR / "tests" / "test_init_skills_pinning.py",
                ROOT_DIR / "tests" / "test_pstack_adoption.py",
            ],
        )
        self.assertEqual(
            [v.format() for v in test_hygiene_violations],
            [],
            "lint_factory SUBZERO004/007 failed on Issue #280 test files",
        )
        validate_models.scan_for_hardcoded_slugs(ROOT_DIR)


if __name__ == "__main__":
    unittest.main()
