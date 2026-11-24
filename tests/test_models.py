import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
import yaml

from scripts.validate_models import (
    REQUIRED_ROLES,
    FORBIDDEN_PATTERNS,
    validate_models,
    get_allowed_models,
)

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODELS_FILE = os.path.join(ROOT_DIR, "models.yml")
ALLOWED_FILE = os.path.join(ROOT_DIR, "models.allowed.yml")
SETUP_SCRIPT = os.path.join(ROOT_DIR, "scripts", "setup-models.sh")


class TestModelsConfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved_models_text = Path(MODELS_FILE).read_text(encoding="utf-8") if os.path.exists(MODELS_FILE) else None
        cls.config_path = os.path.join(ROOT_DIR, ".factory", "config.json")
        cls.saved_config_text = Path(cls.config_path).read_text(encoding="utf-8") if os.path.exists(cls.config_path) else None
        cls.review_agent_path = os.path.join(ROOT_DIR, ".agents", "agents", "review.md")
        cls.saved_review_text = Path(cls.review_agent_path).read_text(encoding="utf-8") if os.path.exists(cls.review_agent_path) else None

    @classmethod
    def tearDownClass(cls):
        if cls.saved_models_text is not None:
            Path(MODELS_FILE).write_text(cls.saved_models_text, encoding="utf-8")
        if cls.saved_config_text is not None:
            Path(cls.config_path).write_text(cls.saved_config_text, encoding="utf-8")
        if cls.saved_review_text is not None:
            Path(cls.review_agent_path).write_text(cls.saved_review_text, encoding="utf-8")

    def test_allowed_models_file_exists_and_valid(self):
        self.assertTrue(os.path.exists(ALLOWED_FILE), "models.allowed.yml must exist")
        allowed = get_allowed_models(ALLOWED_FILE)
        self.assertIn("gemini-4-hydrogen-high", allowed)
        self.assertIn("gemini-4-hydrogen-medium", allowed)
        self.assertIn("gemini-4-hydrogen-low", allowed)
        self.assertIn("gemini-3.8-flash-high", allowed)
        self.assertIn("gemini-3.8-flash-medium", allowed)
        self.assertIn("gemini-3.8-flash-low", allowed)
        self.assertIn("gemini-4-neon-high", allowed)
        self.assertIn("gemini-4-neon-medium", allowed)
        self.assertIn("gemini-4-neon-low", allowed)
        for non_gemini in [
            "grok-2",
            "grok-beta",
            "gpt-4o",
            "gpt-4o-mini",
            "claude-3-5-sonnet",
            "claude-3-5-haiku",
            "cursor-small",
            "unauthorized-custom-model",
        ]:
            self.assertNotIn(non_gemini, allowed)

    def test_default_models_yml_valid(self):
        self.assertTrue(os.path.exists(MODELS_FILE), "models.yml must exist")
        data = validate_models(MODELS_FILE, ALLOWED_FILE)
        allowed = get_allowed_models(ALLOWED_FILE)
        for role in REQUIRED_ROLES:
            self.assertIn(role, data)
            self.assertIn(data[role], allowed)
        self.assertNotEqual(data["builder"], data["auditor"])

    def test_validation_rejects_auditor_equal_builder(self):
        with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
            yaml.dump(
                {
                    "builder": "gemini-4-hydrogen-high",
                    "auditor": "gemini-4-hydrogen-high",
                    "planner": "gemini-4-hydrogen-high",
                    "epic_planner": "gemini-4-hydrogen-high",
                    "subagents": "gemini-3.8-flash-low",
                    "scorer": "gemini-4-hydrogen-low",
                    "briefer": "gemini-3.8-flash-low",
                },
                f,
            )
            temp_path = f.name
        try:
            with self.assertRaises(ValueError) as ctx:
                validate_models(temp_path, ALLOWED_FILE)
            self.assertIn("Auditor model", str(ctx.exception))
            self.assertIn("must differ from builder", str(ctx.exception))
        finally:
            os.remove(temp_path)

    def test_validation_rejects_unauthorized_model(self):
        with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
            yaml.dump(
                {
                    "builder": "unauthorized-custom-model",
                    "auditor": "gemini-3.8-flash-high",
                    "planner": "gemini-3.8-flash-high",
                    "epic_planner": "gemini-3.8-flash-high",
                    "subagents": "gemini-3.8-flash-high",
                    "scorer": "gemini-3.8-flash-low",
                    "briefer": "gemini-3.8-flash-low",
                },
                f,
            )
            temp_path = f.name
        try:
            with self.assertRaises(ValueError) as ctx:
                validate_models(temp_path, ALLOWED_FILE)
            self.assertIn("unauthorized model", str(ctx.exception).lower())
        finally:
            os.remove(temp_path)

    def test_validation_rejects_unauthorized_models(self):
        for bad in ["unknown-model-foo", "random-custom-slug"]:
            with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
                yaml.dump(
                    {
                        "builder": "gemini-4-hydrogen-high",
                        "auditor": bad,
                        "planner": "gemini-4-hydrogen-high",
                        "epic_planner": "gemini-4-hydrogen-high",
                        "subagents": "gemini-3.8-flash-low",
                        "scorer": "gemini-4-hydrogen-low",
                        "briefer": "gemini-3.8-flash-low",
                    },
                    f,
                )
                temp_path = f.name
            try:
                with self.assertRaises(ValueError) as ctx:
                    validate_models(temp_path, ALLOWED_FILE)
                self.assertIn("unauthorized model", str(ctx.exception).lower())
            finally:
                os.remove(temp_path)

    def test_validation_rejects_non_gemini_models(self):
        non_gemini_samples = [
            {"builder": "gpt-4o", "auditor": "gemini-4-neon-high"},
            {"builder": "gemini-4-neon-medium", "auditor": "claude-3-5-sonnet"},
            {"builder": "grok-2", "auditor": "gemini-4-neon-high"},
            {"builder": "cursor-small", "auditor": "gemini-4-neon-high"},
        ]
        for sample in non_gemini_samples:
            full_config = {
                "builder": sample["builder"],
                "auditor": sample["auditor"],
                "planner": "gemini-4-neon-xhigh",
                "epic_planner": "gemini-4-neon-xhigh",
                "subagents": "gemini-4-neon-low",
                "scorer": "gemini-4-hydrogen-low",
                "briefer": "gemini-4-neon-low",
            }
            with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
                yaml.dump(full_config, f)
                temp_path = f.name
            try:
                with self.assertRaises(ValueError) as ctx:
                    validate_models(temp_path, ALLOWED_FILE)
                err_msg = str(ctx.exception).lower()
                self.assertTrue(
                    "unauthorized model" in err_msg or "forbidden pattern" in err_msg,
                    f"Expected rejection of non-Gemini model in {sample}, got: {err_msg}",
                )
            finally:
                os.remove(temp_path)

    def test_validation_rejects_missing_role(self):
        with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
            yaml.dump(
                {
                    "builder": "gemini-3.8-flash-high",
                    "auditor": "gemini-4-hydrogen-high",
                    # missing planner, epic_planner, subagents, scorer
                },
                f,
            )
            temp_path = f.name
        try:
            with self.assertRaises(ValueError) as ctx:
                validate_models(temp_path, ALLOWED_FILE)
            self.assertIn("Missing required role", str(ctx.exception))
        finally:
            os.remove(temp_path)

    def test_setup_script_cli(self):
        # 1. Defaults flag works
        res = subprocess.run([SETUP_SCRIPT, "--defaults"], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"setup-models.sh --defaults failed: {res.stderr}")
        data = validate_models(MODELS_FILE, ALLOWED_FILE)
        allowed = get_allowed_models(ALLOWED_FILE)
        for role in REQUIRED_ROLES:
            self.assertIn(role, data)
            self.assertIn(data[role], allowed)
        self.assertNotEqual(data["builder"], data["auditor"])

        # 2. Reject auditor == builder
        res = subprocess.run(
            [SETUP_SCRIPT, "--builder", "gemini-4-hydrogen-high", "--auditor", "gemini-4-hydrogen-high"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("must differ from builder", res.stderr + res.stdout)

        # 3. Reject invalid model
        res = subprocess.run(
            [SETUP_SCRIPT, "--builder", "unauthorized-invalid-model", "--auditor", "gemini-3.8-flash-high"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("not in allowed models list", res.stderr + res.stdout)

        # Reject invalid scorer model
        res = subprocess.run(
            [SETUP_SCRIPT, "--builder", "gemini-4-hydrogen-high", "--auditor", "gemini-3.8-flash-high", "--scorer", "unauthorized-invalid-model"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("not in allowed models list", res.stderr + res.stdout)

        # 4. Custom valid models setup
        res = subprocess.run(
            [
                SETUP_SCRIPT,
                "--builder", "gemini-4-hydrogen-low",
                "--auditor", "gemini-3.8-flash-high",
                "--subagents", "gemini-3.8-flash-low",
                "--scorer", "gemini-4-hydrogen-medium",
                "--briefer", "gemini-3.8-flash-low",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0)
        custom_data = validate_models(MODELS_FILE, ALLOWED_FILE)
        self.assertEqual(custom_data["builder"], "gemini-4-hydrogen-low")
        self.assertEqual(custom_data["auditor"], "gemini-3.8-flash-high")
        self.assertEqual(custom_data["planner"], "gemini-4-hydrogen-low")
        self.assertEqual(custom_data["epic_planner"], "gemini-4-hydrogen-low")
        self.assertEqual(custom_data["subagents"], "gemini-3.8-flash-low")
        self.assertEqual(custom_data["scorer"], "gemini-4-hydrogen-medium")
        self.assertEqual(custom_data["briefer"], "gemini-3.8-flash-low")

        # Reset back to template defaults
        subprocess.run([SETUP_SCRIPT, "--defaults"], check=True)

    def test_setup_script_interactive(self):
        import pty
        master, slave = pty.openpty()
        proc = subprocess.Popen(
            [SETUP_SCRIPT],
            stdin=slave,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            close_fds=True,
        )
        os.close(slave)
        # Choice 1 for builder (gemini-4-hydrogen-low), choice 6 for auditor (gemini-3.8-flash-high), Y for all roles
        os.write(master, b"1\n6\nY\n")
        stdout, stderr = proc.communicate(timeout=10)
        os.close(master)
        self.assertEqual(proc.returncode, 0, f"Interactive setup failed: {stderr.decode()}")
        data = validate_models(MODELS_FILE, ALLOWED_FILE)
        self.assertEqual(data["builder"], "gemini-4-hydrogen-low")
        self.assertEqual(data["auditor"], "gemini-3.8-flash-high")
        self.assertEqual(data["planner"], "gemini-4-hydrogen-low")
        self.assertEqual(data["scorer"], "gemini-4-hydrogen-low")

        # Reset back to template defaults
        subprocess.run([SETUP_SCRIPT, "--defaults"], check=True)

    def test_scan_for_hardcoded_slugs_detects_slug_with_file_and_line(self):
        from scripts.validate_models import scan_for_hardcoded_slugs
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            script_file = tmp / "scripts" / "foo.py"
            script_file.parent.mkdir(parents=True)
            script_file.write_text("# Line 1\n# Line 2\nmodel = 'gemini-4-hydrogen-high'\n", encoding="utf-8")

            with self.assertRaises(ValueError) as ctx:
                scan_for_hardcoded_slugs(root_dir=tmp)
            msg = str(ctx.exception)
            self.assertIn("scripts/foo.py:3", msg)
            self.assertIn("gemini-4-hydrogen-high", msg)

    def test_agent_frontmatter_generated_from_models_yml(self):
        from scripts.validate_models import sync_agent_models
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            models_file = tmp / "models.yml"
            models_file.write_text(
                "builder: gemini-4-hydrogen-low\n"
                "auditor: gemini-3.8-flash-high\n"
                "planner: gemini-4-hydrogen-low\n"
                "epic_planner: gemini-4-hydrogen-low\n"
                "subagents: gemini-3.8-flash-low\n"
                "scorer: gemini-4-hydrogen-low\n"
                "briefer: gemini-3.8-flash-low\n",
                encoding="utf-8",
            )
            agents_dir = tmp / ".agents" / "agents"
            agents_dir.mkdir(parents=True)
            work_md = agents_dir / "work.md"
            work_md.write_text("---\nname: work\nrole: builder\nmodel: pro\n---\nBody", encoding="utf-8")
            review_md = agents_dir / "review.md"
            review_md.write_text("---\nname: review\nrole: auditor\nmodel: pro\n---\nBody", encoding="utf-8")
            routine_md = agents_dir / "routine-maker.md"
            routine_md.write_text("---\nname: routine-maker\nrole: builder\nmodel: pro\n---\nBody", encoding="utf-8")

            sync_agent_models(root_dir=tmp)

            self.assertIn("model: flash", work_md.read_text(encoding="utf-8"))
            self.assertIn("model: flash", review_md.read_text(encoding="utf-8"))
            self.assertIn("model: flash", routine_md.read_text(encoding="utf-8"))

    def test_stage_agents_frontmatter_synced_and_exempt_from_hardcoded_slug_scan(self):
        from scripts.validate_models import scan_for_hardcoded_slugs, sync_agent_models, validate_agents_sync

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            (tmp / "models.allowed.yml").write_text(
                (Path(ROOT_DIR) / "models.allowed.yml").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            models_file = tmp / "models.yml"
            models_file.write_text(
                "builder: gemini-4-hydrogen-low\n"
                "auditor: gemini-3.8-flash-high\n"
                "planner: gemini-4-hydrogen-high\n"
                "epic_planner: gemini-4-hydrogen-high\n"
                "subagents: gemini-3.8-flash-low\n"
                "scorer: gemini-4-hydrogen-low\n"
                "briefer: gemini-3.8-flash-low\n",
                encoding="utf-8",
            )
            stage_agents_dir = tmp / ".agents" / "agents"
            stage_agents_dir.mkdir(parents=True)
            role_map = {
                "orchestrate.md": ("inherit", "coordinator"),
                "brief.md": ("old-model", "briefer"),
                "planner.md": ("old-model", "planner"),
                "work.md": ("old-model", "builder"),
                "review.md": ("old-model", "auditor"),
                "ship.md": ("old-model", "scorer"),
            }
            for fname, (m, role) in role_map.items():
                (stage_agents_dir / fname).write_text(
                    f"---\nname: {fname[:-3]}\nrole: {role}\nmodel: {m}\n---\nBody\n",
                    encoding="utf-8",
                )

            sync_agent_models(root_dir=tmp)
            validate_agents_sync(str(models_file), str(stage_agents_dir), str(tmp / "models.allowed.yml"))
            scan_for_hardcoded_slugs(root_dir=tmp)

            self.assertIn("model: flash", (stage_agents_dir / "brief.md").read_text(encoding="utf-8"))
            self.assertIn("model: pro", (stage_agents_dir / "planner.md").read_text(encoding="utf-8"))
            self.assertIn("model: flash", (stage_agents_dir / "work.md").read_text(encoding="utf-8"))
            self.assertIn("model: flash", (stage_agents_dir / "review.md").read_text(encoding="utf-8"))
            self.assertIn("model: flash", (stage_agents_dir / "ship.md").read_text(encoding="utf-8"))

    def test_stage_agents_synced_and_cursor_retired(self):
        agents_dir = os.path.join(ROOT_DIR, ".agents", "agents")
        cursor_dir = os.path.join(ROOT_DIR, ".cursor")
        self.assertFalse(os.path.exists(cursor_dir), ".cursor/ directory must be retired")
        files = set(os.listdir(agents_dir))
        for expected in ("orchestrate.md", "brief.md", "planner.md", "work.md", "review.md", "ship.md", "routine-maker.md"):
            self.assertIn(expected, files)
        for deprecated in ("builder-flash.md", "builder-grok.md", "interrogator-grok.md", "evaluator-grok.md"):
            self.assertNotIn(deprecated, files)


    def test_sync_orchestrator_models_parsing_and_fallback(self):
        from scripts.sync_orchestrator_models import extract_allowed_models_from_capabilities, sync_models_allowed_file
        
        sample_caps = {
            "providers": [
                {
                    "providerInstanceId": "codex",
                    "canRunChildTask": False,
                    "constraints": ["Provider instance is disabled."]
                },
                {
                    "providerInstanceId": "antigravity",
                    "canRunChildTask": True,
                    "constraints": [],
                    "models": [
                        {"id": "gemini-4-hydrogen", "options": [{"id": "thinking_level", "values": ["low", "medium", "high"]}]},
                        {"id": "gemini-3.8-flash", "options": [{"id": "thinking_level", "values": ["low", "medium", "high"]}]},
                        {"id": "gemini-4-argon", "options": []}  # forbidden pattern
                    ]
                },
                {
                    "providerInstanceId": "grok",
                    "canRunChildTask": True,
                    "constraints": [],
                    "models": [
                        {"id": "grok-4.7"},
                        {"id": "grok-4.6"}
                    ]
                }
            ]
        }
        extracted = extract_allowed_models_from_capabilities(sample_caps)
        self.assertIn("gemini-4-hydrogen-high", extracted)
        self.assertIn("gemini-3.8-flash-low", extracted)
        self.assertIn("grok-4.7", extracted)
        # Verify forbidden argon is excluded
        for m in extracted:
            self.assertNotIn("argon", m.lower())

        with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as f:
            f.write("models:\n  - gemini-4-hydrogen-high\n  - custom-existing\n")
            temp_path = f.name
        try:
            updated = sync_models_allowed_file(temp_path, extracted)
            self.assertIn("grok-4.7", updated)
            self.assertIn("custom-existing", updated)
        finally:
            os.remove(temp_path)


class TestHardcodedSlugScan(unittest.TestCase):
    def test_scan_for_hardcoded_slugs_excludes_docs_planning(self):
        from scripts.validate_models import scan_for_hardcoded_slugs

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            planning_doc = tmp / "docs" / "planning" / "retrospective_plan.md"
            nested_doc = tmp / "docs" / "planning" / "archive" / "old.md"
            planning_doc.parent.mkdir(parents=True)
            nested_doc.parent.mkdir(parents=True)
            planning_doc.write_text(
                "Historical note: retired claude-3-5-sonnet and gemini-4-argon.\n",
                encoding="utf-8",
            )
            nested_doc.write_text("Legacy gpt-4o reference.\n", encoding="utf-8")

            scan_for_hardcoded_slugs(root_dir=tmp)

    def test_scan_for_hardcoded_slugs_still_scans_non_planning_docs(self):
        from scripts.validate_models import scan_for_hardcoded_slugs

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            doc = tmp / "docs" / "setup.md"
            doc.parent.mkdir(parents=True)
            doc.write_text("Use gemini-4-hydrogen-high directly.\n", encoding="utf-8")

            with self.assertRaises(ValueError) as ctx:
                scan_for_hardcoded_slugs(root_dir=tmp)
            self.assertIn("docs/setup.md:1", str(ctx.exception))


class TestPotetoHardeningModelRules(unittest.TestCase):
    def test_allowed_models_contains_only_gemini(self):
        allowed = get_allowed_models(ALLOWED_FILE)
        self.assertTrue(len(allowed) > 0)
        for m in allowed:
            self.assertTrue(m.startswith("gemini-"), f"Non-Gemini model in allowlist: {m}")

    def test_work_item_schema_max_retries_is_one(self):
        schema_path = Path(ROOT_DIR) / ".factory" / "work-item.schema.json"
        self.assertTrue(schema_path.is_file())
        with open(schema_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        max_retry = data["properties"]["retryCount"]["maximum"]
        self.assertEqual(max_retry, 1, f"retryCount maximum must be 1, got {max_retry}")

    def test_run_audit_has_no_hardcoded_machine_path(self):
        run_audit_path = Path(ROOT_DIR) / "scripts" / "run_audit.py"
        self.assertTrue(run_audit_path.is_file())
        content = run_audit_path.read_text(encoding="utf-8")
        self.assertNotIn("/Users/", content)


if __name__ == "__main__":
    unittest.main()


