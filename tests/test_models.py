import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
import yaml

from scripts.validate_models import (
    REQUIRED_ROLES,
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
        agents_dir = Path(ROOT_DIR) / ".agents" / "agents"
        cls.saved_agent_texts = (
            {p: p.read_text(encoding="utf-8") for p in agents_dir.glob("*.md")}
            if agents_dir.is_dir()
            else {}
        )

    @classmethod
    def tearDownClass(cls):
        if cls.saved_models_text is not None:
            Path(MODELS_FILE).write_text(cls.saved_models_text, encoding="utf-8")
        if cls.saved_config_text is not None:
            Path(cls.config_path).write_text(cls.saved_config_text, encoding="utf-8")
        for p, text in cls.saved_agent_texts.items():
            p.write_text(text, encoding="utf-8")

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
        self.assertIn("grok-4.7-low", allowed)
        self.assertIn("grok-4.7-high", allowed)
        self.assertIn("claude-haiku-4-5", allowed)
        self.assertIn("claude-sonnet-4-5", allowed)
        self.assertIn("claude-opus-4-5", allowed)
        self.assertIn("codex-low", allowed)
        self.assertIn("codex-medium", allowed)
        self.assertIn("codex-high", allowed)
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

    def test_templates_registry_sync_manifest_and_high_risk(self):
        from scripts.classify_pr_risk import classify_file_stats

        templates_path = Path(ROOT_DIR) / "models.templates.yml"
        self.assertTrue(templates_path.is_file(), "models.templates.yml must exist")
        tpl_data = yaml.safe_load(templates_path.read_text(encoding="utf-8"))
        self.assertEqual(tpl_data.get("default_template"), "gemini")
        templates = tpl_data.get("templates", {})
        self.assertEqual(set(templates.keys()), {"gemini", "claude", "codex", "hybrid"})
        self.assertEqual(templates["gemini"]["roles"]["builder"], "gemini-4-neon-medium")
        self.assertNotIn("extra_review", templates["gemini"]["roles"])
        self.assertEqual(templates["claude"]["roles"]["builder"], "claude-sonnet-4-5")
        self.assertEqual(templates["claude"]["roles"]["auditor"], "claude-opus-4-5")
        self.assertNotEqual(templates["claude"]["roles"]["builder"], templates["claude"]["roles"]["auditor"])
        self.assertEqual(templates["codex"]["roles"]["builder"], "codex-medium")
        self.assertEqual(templates["codex"]["roles"]["auditor"], "codex-high")
        self.assertNotEqual(templates["codex"]["roles"]["builder"], templates["codex"]["roles"]["auditor"])
        self.assertEqual(templates["hybrid"]["roles"]["builder"], "gemini-4-neon-medium")
        self.assertEqual(templates["hybrid"]["roles"]["auditor"], "claude-opus-4-5")
        self.assertEqual(templates["hybrid"]["roles"]["extra_review"], "grok-4.7-high")
        self.assertNotEqual(templates["hybrid"]["roles"]["builder"], templates["hybrid"]["roles"]["auditor"])

        sync_manifest = json.loads((Path(ROOT_DIR) / ".factory" / "template-sync.json").read_text(encoding="utf-8"))
        self.assertIn("models.templates.yml", sync_manifest["managedPaths"])
        self.assertIn("models.yml", sync_manifest["preserveLocalPaths"])

        risk = classify_file_stats([{"path": "models.templates.yml", "additions": 10, "deletions": 0}])
        self.assertEqual(risk["risk_tier"], "high-risk")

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

    def test_validation_rejects_forbidden_and_legacy_models(self):
        forbidden_samples = [
            {"builder": "gpt-4o", "auditor": "gemini-4-neon-high"},
            {"builder": "gemini-4-neon-medium", "auditor": "claude-3-5-sonnet"},
            {"builder": "grok-2", "auditor": "gemini-4-neon-high"},
            {"builder": "grok-beta", "auditor": "gemini-4-neon-high"},
            {"builder": "cursor-small", "auditor": "gemini-4-neon-high"},
        ]
        for sample in forbidden_samples:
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
                    "unauthorized model" in err_msg or "forbidden" in err_msg,
                    f"Expected rejection of forbidden/legacy model in {sample}, got: {err_msg}",
                )
            finally:
                os.remove(temp_path)

    def test_validation_accepts_grok_4_7_and_extra_review_but_rejects_extra_review_conflicts(self):
        from scripts.validate_models import OPTIONAL_ROLES

        self.assertEqual(OPTIONAL_ROLES, ["extra_review"])
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            valid_path = tmp / "models_valid.yml"
            valid_path.write_text(
                "builder: grok-4.7-low\n"
                "auditor: grok-4.7-high\n"
                "planner: grok-4.7-high\n"
                "epic_planner: grok-4.7-high\n"
                "subagents: grok-4.7-low\n"
                "scorer: grok-4.7-low\n"
                "briefer: grok-4.7-low\n"
                "extra_review: gemini-4-neon-high\n",
                encoding="utf-8",
            )
            parsed = validate_models(str(valid_path), ALLOWED_FILE)
            self.assertEqual(parsed["extra_review"], "gemini-4-neon-high")

            blank_extra = tmp / "models_blank_extra.yml"
            blank_extra.write_text(
                "builder: gemini-4-neon-medium\n"
                "auditor: gemini-4-neon-high\n"
                "planner: gemini-4-neon-xhigh\n"
                "epic_planner: gemini-4-neon-xhigh\n"
                "subagents: gemini-4-neon-low\n"
                "scorer: gemini-4-hydrogen-low\n"
                "briefer: gemini-4-neon-low\n"
                "extra_review:\n",
                encoding="utf-8",
            )
            validate_models(str(blank_extra), ALLOWED_FILE)

            same_extra = tmp / "models_same_extra.yml"
            same_extra.write_text(
                "builder: gemini-4-neon-medium\n"
                "auditor: gemini-4-neon-high\n"
                "planner: gemini-4-neon-xhigh\n"
                "epic_planner: gemini-4-neon-xhigh\n"
                "subagents: gemini-4-neon-low\n"
                "scorer: gemini-4-hydrogen-low\n"
                "briefer: gemini-4-neon-low\n"
                "extra_review: GEMINI-4-NEON-MEDIUM\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                validate_models(str(same_extra), ALLOWED_FILE)

            unlisted_extra = tmp / "models_unlisted_extra.yml"
            unlisted_extra.write_text(
                "builder: gemini-4-neon-medium\n"
                "auditor: gemini-4-neon-high\n"
                "planner: gemini-4-neon-xhigh\n"
                "epic_planner: gemini-4-neon-xhigh\n"
                "subagents: gemini-4-neon-low\n"
                "scorer: gemini-4-hydrogen-low\n"
                "briefer: gemini-4-neon-low\n"
                "extra_review: grok-4.6\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                validate_models(str(unlisted_extra), ALLOWED_FILE)

    def test_validate_templates_and_config_sync_extra_review(self):
        from scripts.validate_models import validate_config_sync, validate_templates, scan_for_hardcoded_slugs

        templates_file = os.path.join(ROOT_DIR, "models.templates.yml")
        validate_templates(templates_file, ALLOWED_FILE)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            base_tpl = yaml.safe_load(Path(templates_file).read_text(encoding="utf-8"))

            bad_unknown_role = json.loads(json.dumps(base_tpl))
            bad_unknown_role["templates"]["codex"]["roles"]["mystery_role"] = "codex-low"
            p1 = tmp / "unknown_role.yml"
            p1.write_text(yaml.dump(bad_unknown_role), encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_templates(str(p1), ALLOWED_FILE)

            bad_unlisted = json.loads(json.dumps(base_tpl))
            bad_unlisted["templates"]["codex"]["roles"]["scorer"] = "grok-4.6"
            p2 = tmp / "unlisted.yml"
            p2.write_text(yaml.dump(bad_unlisted), encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_templates(str(p2), ALLOWED_FILE)

            bad_auditor = json.loads(json.dumps(base_tpl))
            bad_auditor["templates"]["codex"]["roles"]["auditor"] = "codex-medium"
            p3 = tmp / "auditor_eq.yml"
            p3.write_text(yaml.dump(bad_auditor), encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_templates(str(p3), ALLOWED_FILE)

            bad_extra = json.loads(json.dumps(base_tpl))
            bad_extra["templates"]["hybrid"]["roles"]["extra_review"] = "gemini-4-neon-medium"
            p4 = tmp / "extra_eq.yml"
            p4.write_text(yaml.dump(bad_extra), encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_templates(str(p4), ALLOWED_FILE)

            bad_epic = json.loads(json.dumps(base_tpl))
            bad_epic["templates"]["codex"]["roles"]["epic_planner"] = "codex-low"
            p5 = tmp / "epic_mismatch.yml"
            p5.write_text(yaml.dump(bad_epic), encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_templates(str(p5), ALLOWED_FILE)

            m_with_extra = tmp / "models_extra.yml"
            m_with_extra.write_text(
                "builder: gemini-4-neon-medium\n"
                "auditor: gemini-4-neon-high\n"
                "planner: gemini-4-neon-xhigh\n"
                "epic_planner: gemini-4-neon-xhigh\n"
                "subagents: grok-4.7-low\n"
                "scorer: grok-4.7-low\n"
                "briefer: grok-4.7-low\n"
                "extra_review: grok-4.7-high\n",
                encoding="utf-8",
            )
            cfg_good = tmp / "config_good.json"
            cfg_good.write_text(
                json.dumps(
                    {
                        "models": {
                            "builderStandard": {"model": "gemini-4-neon-medium"},
                            "interrogator": {"model": "gemini-4-neon-high"},
                            "planner": {"model": "gemini-4-neon-xhigh"},
                            "extraReview": {"model": "grok-4.7-high"},
                        }
                    }
                ),
                encoding="utf-8",
            )
            validate_config_sync(str(m_with_extra), str(cfg_good))

            m_no_extra = tmp / "models_no_extra.yml"
            m_no_extra.write_text(
                "builder: gemini-4-neon-medium\n"
                "auditor: gemini-4-neon-high\n"
                "planner: gemini-4-neon-xhigh\n"
                "epic_planner: gemini-4-neon-xhigh\n"
                "subagents: gemini-4-neon-low\n"
                "scorer: gemini-4-hydrogen-low\n"
                "briefer: gemini-4-neon-low\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                validate_config_sync(str(m_no_extra), str(cfg_good))

            cfg_missing_extra = tmp / "config_missing_extra.json"
            cfg_missing_extra.write_text(
                json.dumps(
                    {
                        "models": {
                            "builderStandard": {"model": "gemini-4-neon-medium"},
                            "interrogator": {"model": "gemini-4-neon-high"},
                            "planner": {"model": "gemini-4-neon-xhigh"},
                        }
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                validate_config_sync(str(m_with_extra), str(cfg_missing_extra))

            scan_root = tmp / "scan_repo"
            (scan_root / "models.templates.yml").parent.mkdir(parents=True, exist_ok=True)
            (scan_root / "models.templates.yml").write_text("templates:\n  grok:\n    roles:\n      builder: grok-4.7-low\n", encoding="utf-8")
            scan_for_hardcoded_slugs(root_dir=scan_root)
            (scan_root / "scripts").mkdir()
            (scan_root / "scripts" / "hardcoded.py").write_text("MODEL = 'grok-4.7-low'\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                scan_for_hardcoded_slugs(root_dir=scan_root)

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

    def test_setup_script_templates_and_extra_review(self):
        cfg_file = Path(ROOT_DIR) / ".factory" / "config.json"
        work_md = Path(ROOT_DIR) / ".agents" / "agents" / "work.md"
        review_md = Path(ROOT_DIR) / ".agents" / "agents" / "review.md"

        try:
            help_res = subprocess.run([SETUP_SCRIPT, "--help"], capture_output=True, text=True)
            self.assertEqual(help_res.returncode, 0)
            self.assertIn("--list-templates", help_res.stdout)
            self.assertIn("--template", help_res.stdout)
            self.assertIn("--extra-review", help_res.stdout)

            res_def = subprocess.run([SETUP_SCRIPT, "--defaults"], capture_output=True, text=True)
            self.assertEqual(res_def.returncode, 0, res_def.stderr)

            list_gem = subprocess.run([SETUP_SCRIPT, "--list-templates"], capture_output=True, text=True)
            self.assertEqual(list_gem.returncode, 0, list_gem.stderr)
            self.assertIn("gemini", list_gem.stdout)
            self.assertIn("(default)", list_gem.stdout)
            self.assertIn("(active)", list_gem.stdout)
            self.assertIn("claude", list_gem.stdout)
            self.assertIn("codex", list_gem.stdout)
            self.assertIn("hybrid", list_gem.stdout)

            res_claude = subprocess.run([SETUP_SCRIPT, "--template", "claude"], capture_output=True, text=True)
            self.assertEqual(res_claude.returncode, 0, res_claude.stderr)
            list_claude = subprocess.run([SETUP_SCRIPT, "--list-templates"], capture_output=True, text=True)
            self.assertEqual(list_claude.returncode, 0)
            self.assertIn("claude (active)", list_claude.stdout)
            self.assertNotIn("gemini (default) (active)", list_claude.stdout)
            claude_text = Path(MODELS_FILE).read_text(encoding="utf-8")
            self.assertIn("# Template: claude", claude_text)
            claude_data = validate_models(MODELS_FILE, ALLOWED_FILE)
            self.assertEqual(claude_data["builder"], "claude-sonnet-4-5")
            self.assertEqual(claude_data["auditor"], "claude-opus-4-5")
            self.assertNotEqual(claude_data["builder"], claude_data["auditor"])
            self.assertNotIn("extra_review", claude_data)
            self.assertIn("model: pro", work_md.read_text(encoding="utf-8"))
            self.assertIn("model: pro", review_md.read_text(encoding="utf-8"))

            res_hybrid = subprocess.run([SETUP_SCRIPT, "--template", "hybrid"], capture_output=True, text=True)
            self.assertEqual(res_hybrid.returncode, 0, res_hybrid.stderr)
            list_hybrid = subprocess.run([SETUP_SCRIPT, "--list-templates"], capture_output=True, text=True)
            self.assertEqual(list_hybrid.returncode, 0)
            self.assertIn("hybrid (active)", list_hybrid.stdout)
            hybrid_text = Path(MODELS_FILE).read_text(encoding="utf-8")
            self.assertIn("# Template: hybrid", hybrid_text)
            hybrid_data = validate_models(MODELS_FILE, ALLOWED_FILE)
            self.assertEqual(hybrid_data["extra_review"], "grok-4.7-high")
            self.assertNotEqual(hybrid_data["builder"], hybrid_data["auditor"])
            hybrid_cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
            self.assertEqual(hybrid_cfg["models"]["extraReview"]["model"], "grok-4.7-high")

            res_override = subprocess.run(
                [SETUP_SCRIPT, "--template", "codex", "--extra-review", "gemini-4-neon-high"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_override.returncode, 0, res_override.stderr)
            override_data = validate_models(MODELS_FILE, ALLOWED_FILE)
            self.assertEqual(override_data["extra_review"], "gemini-4-neon-high")
            override_cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
            self.assertEqual(override_cfg["models"]["extraReview"]["model"], "gemini-4-neon-high")

            before_bad_models = Path(MODELS_FILE).read_text(encoding="utf-8")
            before_bad_cfg = cfg_file.read_text(encoding="utf-8")
            res_bad_tpl = subprocess.run([SETUP_SCRIPT, "--template", "nope"], capture_output=True, text=True)
            self.assertNotEqual(res_bad_tpl.returncode, 0)
            self.assertEqual(Path(MODELS_FILE).read_text(encoding="utf-8"), before_bad_models)
            self.assertEqual(cfg_file.read_text(encoding="utf-8"), before_bad_cfg)

            res_bad_extra = subprocess.run(
                [SETUP_SCRIPT, "--template", "hybrid", "--extra-review", "gemini-4-neon-medium"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res_bad_extra.returncode, 0)

            res_clear = subprocess.run(
                [SETUP_SCRIPT, "--template", "hybrid", "--extra-review", ""],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_clear.returncode, 0, res_clear.stderr)
            clear_data = validate_models(MODELS_FILE, ALLOWED_FILE)
            self.assertNotIn("extra_review", clear_data)
            clear_cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
            self.assertNotIn("extraReview", clear_cfg["models"])

            subprocess.run([SETUP_SCRIPT, "--template", "hybrid"], check=True, capture_output=True, text=True)
            res_restore = subprocess.run([SETUP_SCRIPT, "--template", "gemini"], capture_output=True, text=True)
            self.assertEqual(res_restore.returncode, 0, res_restore.stderr)
            restored_text = Path(MODELS_FILE).read_text(encoding="utf-8")
            self.assertIn("# Template: gemini", restored_text)
            restored_data = validate_models(MODELS_FILE, ALLOWED_FILE)
            self.assertNotIn("extra_review", restored_data)
            restored_cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
            self.assertNotIn("extraReview", restored_cfg["models"])
        finally:
            subprocess.run([SETUP_SCRIPT, "--template", "gemini"], check=False, capture_output=True, text=True)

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

    def test_provider_presets_reject_same_builder_and_auditor(self):
        from scripts.validate_models import validate_templates

        validate_templates(os.path.join(ROOT_DIR, "models.templates.yml"), ALLOWED_FILE)
        with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as handle:
            yaml.dump(
                {
                    "builder": "claude-sonnet-4-5",
                    "auditor": "claude-sonnet-4-5",
                    "planner": "claude-opus-4-5",
                    "epic_planner": "claude-opus-4-5",
                    "subagents": "claude-haiku-4-5",
                    "scorer": "claude-haiku-4-5",
                    "briefer": "claude-haiku-4-5",
                },
                handle,
            )
            temp_path = handle.name
        try:
            with self.assertRaises(ValueError) as ctx:
                validate_models(temp_path, ALLOWED_FILE)
            self.assertIn("must differ from builder", str(ctx.exception))
        finally:
            os.remove(temp_path)

    def test_unavailable_model_stops_without_fallback_or_write(self):
        from scripts.model_policy import assert_configured_models_available

        with self.assertRaises(ValueError) as ctx:
            assert_configured_models_available(
                {"auditor": "claude-opus-4-5", "builder": "claude-sonnet-4-5"},
                unavailable=["claude-opus-4-5"],
            )
        self.assertIn("unavailable", str(ctx.exception).lower())
        self.assertIn("no fallback", str(ctx.exception).lower())

        before_models = Path(MODELS_FILE).read_text(encoding="utf-8")
        env = os.environ.copy()
        env["FACTORY_UNAVAILABLE_MODELS"] = "claude-opus-4-5"
        result = subprocess.run(
            [SETUP_SCRIPT, "--template", "claude"],
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unavailable", result.stderr.lower())
        self.assertIn("no fallback", result.stderr.lower())
        self.assertEqual(Path(MODELS_FILE).read_text(encoding="utf-8"), before_models)

    def test_detect_uses_session_directories_and_ignores_api_keys(self):
        before_models = Path(MODELS_FILE).read_text(encoding="utf-8")
        try:
            with tempfile.TemporaryDirectory(dir=ROOT_DIR) as home:
                env = os.environ.copy()
                env["HOME"] = home
                env["FACTORY_SESSION_ROOT"] = home
                env["ANTHROPIC_API_KEY"] = "paid-key-must-not-count"
                env["OPENAI_API_KEY"] = "paid-key-must-not-count"
                env.pop("FACTORY_UNAVAILABLE_MODELS", None)
                missing = subprocess.run(
                    [SETUP_SCRIPT, "--detect"],
                    capture_output=True,
                    text=True,
                    env=env,
                )
                self.assertNotEqual(missing.returncode, 0)
                self.assertIn("no fallback", missing.stderr.lower())
                self.assertEqual(Path(MODELS_FILE).read_text(encoding="utf-8"), before_models)

                (Path(home) / "claude").mkdir()
                detected = subprocess.run(
                    [SETUP_SCRIPT, "--detect"],
                    capture_output=True,
                    text=True,
                    env=env,
                )
                self.assertEqual(detected.returncode, 0, detected.stderr)
                self.assertIn("# Template: claude", Path(MODELS_FILE).read_text(encoding="utf-8"))
                (Path(home) / "codex").mkdir()
                hybrid = subprocess.run(
                    [SETUP_SCRIPT, "--detect"],
                    capture_output=True,
                    text=True,
                    env=env,
                )
                self.assertEqual(hybrid.returncode, 0, hybrid.stderr)
                self.assertIn("# Template: hybrid", Path(MODELS_FILE).read_text(encoding="utf-8"))
        finally:
            subprocess.run([SETUP_SCRIPT, "--template", "gemini"], check=False, capture_output=True, text=True)


class TestPotetoHardeningModelRules(unittest.TestCase):
    def test_allowed_models_contains_only_gemini(self):
        allowed = get_allowed_models(ALLOWED_FILE)
        self.assertTrue(len(allowed) > 0)
        for m in allowed:
            self.assertTrue(
                m.startswith("gemini-")
                or m.startswith("grok-4.7-")
                or m.startswith("claude-")
                or m.startswith("codex-"),
                f"Unauthorized provider model in allowlist: {m}",
            )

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


