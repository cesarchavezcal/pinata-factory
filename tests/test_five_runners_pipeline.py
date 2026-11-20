import json
import os
import re
import tempfile
import unittest
from pathlib import Path
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent

class TestFiveRunnersPipeline(unittest.TestCase):
    def setUp(self):
        self.skills_dir = ROOT_DIR / ".agents" / "skills"
        self.runners = ["brief", "planner", "work", "review", "ship"]

    def test_all_five_runners_exist_and_under_5kb(self):
        for runner in self.runners:
            skill_path = self.skills_dir / runner / "SKILL.md"
            self.assertTrue(skill_path.is_file(), f"Runner skill {runner}/SKILL.md must exist")
            size_bytes = skill_path.stat().st_size
            self.assertLess(size_bytes, 5120, f"Runner {runner}/SKILL.md must be under 5 KB, got {size_bytes} bytes")

    def test_orchestrator_exists_and_under_6kb(self):
        orch_path = self.skills_dir / "orchestrate" / "SKILL.md"
        self.assertTrue(orch_path.is_file(), "orchestrate/SKILL.md must exist")
        size_bytes = orch_path.stat().st_size
        self.assertLess(size_bytes, 6144, f"orchestrate/SKILL.md must be under 6 KB, got {size_bytes} bytes")

    def test_runners_role_mapping_against_models_yml(self):
        models_path = ROOT_DIR / "models.yml"
        self.assertTrue(models_path.is_file(), "models.yml must exist at repo root")
        with open(models_path, "r", encoding="utf-8") as f:
            models_config = yaml.safe_load(f)

        expected_roles = {
            "brief": "briefer",
            "planner": "planner",
            "work": "builder",
            "review": "auditor",
            "ship": "scorer",
        }

        for runner, role in expected_roles.items():
            self.assertIn(role, models_config, f"models.yml must define canonical role '{role}' for {runner}")
            skill_path = self.skills_dir / runner / "SKILL.md"
            content = skill_path.read_text(encoding="utf-8")
            self.assertIn(role, content, f"{runner}/SKILL.md must reference its canonical role '{role}'")
            self.assertIn("models.yml", content, f"{runner}/SKILL.md must resolve roles from models.yml")

    def test_standalone_invocations_documented(self):
        for runner in self.runners:
            skill_path = self.skills_dir / runner / "SKILL.md"
            content = skill_path.read_text(encoding="utf-8")
            self.assertIn(f"${runner}", content, f"{runner}/SKILL.md must document standalone '${runner}' command")

    def test_pipeline_sequential_order_in_orchestrator(self):
        orch_path = self.skills_dir / "orchestrate" / "SKILL.md"
        content = orch_path.read_text(encoding="utf-8")
        indices = [content.find(f"${r}") for r in self.runners]
        for r, idx in zip(self.runners, indices):
            self.assertNotEqual(idx, -1, f"orchestrate must reference '${r}'")
        self.assertEqual(indices, sorted(indices), "orchestrate must reference runners in sequence: brief -> planner -> work -> review -> ship")

    def test_handoff_files_contract_simulation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            issue_id = "999"

            # 1. Brief handoff
            briefs_dir = tmp / ".factory" / "briefs"
            briefs_dir.mkdir(parents=True, exist_ok=True)
            brief_file = briefs_dir / f"{issue_id}.md"
            brief_file.write_text("# Brief for 999\n\n## Goal\nTest\n", encoding="utf-8")
            self.assertTrue(brief_file.is_file())

            # 2. Plan handoffs
            art_dir = tmp / "artifacts" / issue_id
            art_dir.mkdir(parents=True, exist_ok=True)
            plan_file = art_dir / "plan.md"
            context_file = art_dir / "context.md"
            plan_file.write_text("# Plan 999\n", encoding="utf-8")
            context_file.write_text("# Context 999\n", encoding="utf-8")
            self.assertTrue(plan_file.is_file())
            self.assertTrue(context_file.is_file())

            # 3. Work handoff
            evidence_file = art_dir / "test-evidence.txt"
            evidence_file.write_text("Ran 5 tests in 0.01s\nOK\n", encoding="utf-8")
            self.assertTrue(evidence_file.is_file())

            # 4. Review handoffs
            verify_file = art_dir / "verify.md"
            audit_file = art_dir / "audit.json"
            verify_file.write_text("# Verify 999\n", encoding="utf-8")
            audit_file.write_text(json.dumps({
                "status": "RUN",
                "model": "gemini-3.8-flash-high",
                "builder": "gemini-4-hydrogen-high",
                "verdict": "PASS",
                "summary": "no verified findings",
                "reviewers": [{"model": "gemini-3.8-flash-high", "thread_id": "t", "commands": [], "findings": []}],
                "findings": []
            }), encoding="utf-8")
            self.assertTrue(verify_file.is_file())
            self.assertTrue(audit_file.is_file())

            # 5. Ship handoff
            merge_risk_file = art_dir / "merge-risk.json"
            merge_risk_file.write_text(json.dumps({
                "issue": issue_id,
                "rating": "low",
                "categories": {
                    "alignment": {"verdict": "good"},
                    "impact": {"verdict": "small"},
                    "verification": {"verdict": "good"},
                    "rollback": {"verdict": "low"},
                    "error_detection": {"verdict": "good"}
                }
            }), encoding="utf-8")
            self.assertTrue(merge_risk_file.is_file())

    def test_merge_risk_fails_gracefully_when_audit_missing(self):
        import sys
        sys.path.insert(0, str(ROOT_DIR / "scripts"))
        from merge_risk import evaluate_merge_risk

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            issue_id = "888"
            art_dir = tmp / "artifacts" / issue_id
            art_dir.mkdir(parents=True, exist_ok=True)
            # No audit.json
            res = evaluate_merge_risk(issue_id=issue_id, artifacts_dir=art_dir)
            # Verification should fail or be poor when audit.json is missing
            self.assertEqual(res["categories"]["verification"]["verdict"], "poor")
            self.assertIn("missing", res["categories"]["verification"]["reasons"][0].lower())

    def test_stage_agents_exist_with_roles_and_orchestrator_delegates(self):
        agents_dir = ROOT_DIR / ".agents" / "agents"
        expected_roles = {
            "orchestrate": "coordinator",
            "brief": "briefer",
            "planner": "planner",
            "work": "builder",
            "review": "auditor",
            "ship": "scorer",
        }
        for name, role in expected_roles.items():
            agent_file = agents_dir / f"{name}.md"
            self.assertTrue(agent_file.is_file(), f"Stage agent .agents/agents/{name}.md must exist")
            text = agent_file.read_text(encoding="utf-8")
            fm = yaml.safe_load(text.split("---", 2)[1])
            self.assertEqual(fm.get("name"), name)
            self.assertEqual(fm.get("role"), role)
            self.assertIs(fm.get("mainAgent"), True)
            self.assertIs(fm.get("subagent"), True)
            self.assertIn(fm.get("model"), {"inherit", "flash", "flash_lite", "pro"})
            self.assertIsInstance(fm.get("tools"), list)
            self.assertGreater(len(fm.get("tools")), 0)
            self.assertIsInstance(fm.get("skills"), list)
            self.assertGreater(len(fm.get("skills")), 0)

        orch_skill = (self.skills_dir / "orchestrate" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(".agents/agents/", orch_skill)


if __name__ == "__main__":
    unittest.main()
