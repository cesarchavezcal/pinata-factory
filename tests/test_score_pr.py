import os
import subprocess
import sys
import unittest
from pathlib import Path

from scripts.score_pr import (
    ScorerConfigError,
    ScorerModelUnavailableError,
    check_scorer_availability,
    format_pr_score_markdown,
    get_configured_scorer_model,
    score_pr_diff,
)


class TestScorePR(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parent.parent

    def test_default_scorer_model_is_gemini_flash_low(self):
        model = get_configured_scorer_model()
        self.assertEqual(model, "gemini-4-hydrogen-low")

    def test_check_scorer_availability_success(self):
        model = check_scorer_availability("gemini-4-hydrogen-low")
        self.assertEqual(model, "gemini-4-hydrogen-low")

    def test_check_scorer_availability_halts_on_unavailability(self):
        os.environ["SCORER_MODEL_UNAVAILABLE"] = "1"
        try:
            with self.assertRaises(ScorerModelUnavailableError) as ctx:
                check_scorer_availability("gemini-4-hydrogen-low")
            self.assertIn("unavailable", str(ctx.exception).lower())
            self.assertIn("no fallback", str(ctx.exception).lower())
        finally:
            os.environ.pop("SCORER_MODEL_UNAVAILABLE", None)

    def test_forbidden_models_rejected(self):
        for forbidden in ["unauthorized-custom-model", "gemini-4-argon", "openai-o1"]:
            with self.assertRaises(ScorerConfigError):
                check_scorer_availability(forbidden)

    def test_score_pr_diff_clean_slice(self):
        clean_diff = """diff --git a/scripts/feature.py b/scripts/feature.py
new file mode 100644
index 0000000..1234567
--- /dev/null
+++ b/scripts/feature.py
@@ -0,0 +1,20 @@
+def feature():
+    return True
diff --git a/tests/test_feature.py b/tests/test_feature.py
new file mode 100644
index 0000000..7654321
--- /dev/null
+++ b/tests/test_feature.py
@@ -0,0 +1,15 @@
+import unittest
+class TestFeature(unittest.TestCase):
+    def test_ok(self):
+        self.assertTrue(True)
"""
        result = score_pr_diff(clean_diff, summary="feat: sample tracer-bullet\n\nCloses #42")
        self.assertGreaterEqual(result["score"], 9.0)
        self.assertEqual(result["model"], "gemini-4-hydrogen-low")
        self.assertIn("tracer-bullet", result["reason"].lower())
        self.assertIn("test coverage", result["reason"].lower())

    def test_score_pr_diff_large_and_missing_tests(self):
        # 400 lines without tests
        large_diff = "diff --git a/app.py b/app.py\n" + "\n".join(f"+line {i}" for i in range(400))
        result = score_pr_diff(large_diff, summary="feat: massive diff")
        self.assertLess(result["score"], 8.0)
        self.assertIn("large diff", result["reason"].lower())
        self.assertIn("no new unit tests", result["reason"].lower())

    def test_format_pr_score_markdown(self):
        result = {
            "score": 9.5,
            "reason": "Concise tracer-bullet slice, comprehensive unit test coverage included",
            "model": "gemini-4-hydrogen-low",
        }
        md = format_pr_score_markdown(result)
        self.assertIn("- **PR Score**: 9.5/10", md)
        self.assertIn("gemini-4-hydrogen-low", md)

    def test_score_pr_cli_check_model(self):
        cmd = [sys.executable, str(self.repo_root / "scripts" / "score_pr.py"), "--check-model"]
        res = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0)
        self.assertIn("valid and available", res.stdout)

    def test_score_pr_cli_unavailable_halt(self):
        cmd = [sys.executable, str(self.repo_root / "scripts" / "score_pr.py"), "--check-model"]
        env = dict(os.environ, SCORER_MODEL_UNAVAILABLE="1")
        res = subprocess.run(cmd, env=env, capture_output=True, text=True)
        self.assertEqual(res.returncode, 2)
        self.assertIn("FATAL", res.stderr)
        self.assertIn("unavailable", res.stderr.lower())

    def test_score_pr_diff_allows_cursor_plugins_source_and_rejects_forbidden_models(self):
        allowed_diff = """diff --git a/scripts/init.sh b/scripts/init.sh
--- a/scripts/init.sh
+++ b/scripts/init.sh
@@ -68,0 +69,1 @@
+  npm_config_cache="$NPM_CACHE_DIR" npx -y skills add https://github.com/cursor/plugins/tree/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack --skill reframe -y
diff --git a/skills-lock.json b/skills-lock.json
--- a/skills-lock.json
+++ b/skills-lock.json
@@ -40,0 +41,6 @@
+    "reframe": {
+      "source": "cursor/plugins",
+      "ref": "9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc",
+      "sourceType": "github",
+      "skillPath": "pstack/skills/reframe/SKILL.md",
+      "computedHash": "bd984cd86420a4b8ec8561d43767f99bfb3b1818f8ab823b264030c17daf31ef"
+    },
diff --git a/tests/test_pstack_adoption.py b/tests/test_pstack_adoption.py
--- a/tests/test_pstack_adoption.py
+++ b/tests/test_pstack_adoption.py
@@ -1,0 +1,1 @@
+assert True
"""
        result = score_pr_diff(allowed_diff, summary="feat: pin curated pstack skills\n\nCloses #280")
        self.assertGreaterEqual(result["score"], 9.0)

        cursor_small_slug = "cursor" + "-small"
        cursor_fast_slug = "cursor" + "-fast"
        claude_slug = "claude" + "-3-5-sonnet"
        gpt_slug = "gpt" + "-4o"
        argon_slug = "gemini" + "-4-argon"
        forbidden_diffs = [
            f"diff --git a/scripts/run.py b/scripts/run.py\n+MODEL = '{cursor_small_slug}'\n",
            f"diff --git a/scripts/run.py b/scripts/run.py\n+MODEL = '{cursor_fast_slug}'\n",
            "diff --git a/scripts/run.py b/scripts/run.py\n+MODEL = 'cursor'\n",
            f"diff --git a/scripts/run.py b/scripts/run.py\n+MODEL = '{claude_slug}'\n",
            f"diff --git a/scripts/run.py b/scripts/run.py\n+MODEL = '{gpt_slug}'\n",
            f"diff --git a/scripts/run.py b/scripts/run.py\n+MODEL = '{argon_slug}'\n",
            f"diff --git a/scripts/init.sh b/scripts/init.sh\n+npx -y skills add https://github.com/cursor/plugins/tree/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack --model {cursor_small_slug}\n",
            f'diff --git a/skills-lock.json b/skills-lock.json\n+      "source": "cursor/plugins", "model": "{cursor_fast_slug}",\n',
        ]
        for bad_diff in forbidden_diffs:
            with self.subTest(bad_diff=bad_diff):
                with self.assertRaises(ScorerConfigError):
                    score_pr_diff(bad_diff, summary="feat: forbidden model test")

    def test_score_pr_diff_rejects_cursor_plugins_url_and_token_merge_bypasses(self):
        valid_diff = """diff --git a/scripts/init.sh b/scripts/init.sh
--- a/scripts/init.sh
+++ b/scripts/init.sh
@@ -68,0 +69,2 @@
+  npm_config_cache="$NPM_CACHE_DIR" npx -y skills add https://github.com/cursor/plugins/tree/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack --skill reframe -y
+  npx -y skills add https://github.com/cursor/plugins/tree/0f77cd5dab1e006de02d6ad221d5620de026473a/pstack
diff --git a/skills-lock.json b/skills-lock.json
--- a/skills-lock.json
+++ b/skills-lock.json
@@ -40,0 +41,3 @@
+    "reframe": {
+      "source": "cursor/plugins",
+    },
diff --git a/tests/test_score_pr.py b/tests/test_score_pr.py
--- a/tests/test_score_pr.py
+++ b/tests/test_score_pr.py
@@ -1,0 +1,1 @@
+assert True
"""
        result = score_pr_diff(valid_diff, summary="feat: valid pinned skill sources\n\nCloses #280")
        self.assertGreaterEqual(result["score"], 9.0)

        cursor_small_slug = "cursor" + "-small"
        gpt_slug = "gpt" + "-4o"
        argon_slug = "gemini" + "-4-argon"
        bypass_cases = [
            (
                "init_semicolon_cursor_small",
                f"diff --git a/scripts/init.sh b/scripts/init.sh\n+  npx -y skills add https://github.com/cursor/plugins/tree/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack;MODEL={cursor_small_slug}\n",
            ),
            (
                "init_and_chain_claude",
                "diff --git a/scripts/init.sh b/scripts/init.sh\n+  npx -y skills add https://github.com/cursor/plugins/x&&claude\n",
            ),
            (
                "init_subshell_gpt4o",
                f"diff --git a/scripts/init.sh b/scripts/init.sh\n+  echo https://github.com/cursor/plugins/$({gpt_slug})\n",
            ),
            (
                "init_query_main_argon",
                f"diff --git a/scripts/init.sh b/scripts/init.sh\n+  echo https://github.com/cursor/plugins/tree/main?model={argon_slug}\n",
            ),
            (
                "init_path_segment_claude",
                "diff --git a/scripts/init.sh b/scripts/init.sh\n+  npx -y skills add https://github.com/cursor/plugins/claude/pstack\n",
            ),
            (
                "skills_lock_adjacent_token_merge",
                'diff --git a/skills-lock.json b/skills-lock.json\n+      "claude"source": "cursor/plugins"x\n',
            ),
        ]
        for case_name, bad_diff in bypass_cases:
            with self.subTest(case=case_name):
                with self.assertRaises(ScorerConfigError):
                    score_pr_diff(bad_diff, summary="feat: bypass check")

    def test_grok_4_7_scorer_accepted_while_unlisted_and_legacy_grok_rejected(self):
        grok_low = "grok" + "-4.7-low"
        grok_unlisted = "grok" + "-4.6"
        grok_two = "grok" + "-2"
        grok_beta = "grok" + "-beta"

        self.assertEqual(check_scorer_availability(grok_low), grok_low)
        diff = (
            "diff --git a/models.templates.yml b/models.templates.yml\n"
            f"+      scorer: {grok_low}\n"
            "diff --git a/tests/test_feature.py b/tests/test_feature.py\n"
            "+assert True\n"
        )
        scored = score_pr_diff(
            diff,
            summary="feat: support grok and gemini-grok templates\n\nCloses #296",
            scorer_model=grok_low,
        )
        self.assertEqual(scored["model"], grok_low)
        self.assertGreaterEqual(scored["score"], 9.0)

        for rejected in [grok_unlisted, grok_two, grok_beta, "claude" + "-3-5-sonnet", "gpt" + "-4o", "cursor" + "-small", "gemini" + "-4-argon"]:
            with self.subTest(rejected=rejected):
                with self.assertRaises(ScorerConfigError):
                    check_scorer_availability(rejected)

        for bad_legacy in [grok_two, grok_beta]:
            with self.subTest(bad_legacy=bad_legacy):
                with self.assertRaises(ScorerConfigError):
                    score_pr_diff(
                        f"diff --git a/scripts/run.py b/scripts/run.py\n+MODEL = '{bad_legacy}'\n",
                        summary="feat: bad legacy",
                    )

    def test_score_pr_diff_accepts_lint_factory_and_review_pr_forbidden_lines(self):
        lint_lines = (self.repo_root / "scripts" / "lint_factory.py").read_text(encoding="utf-8").splitlines()
        grok_two_lines = [line for line in lint_lines if '"grok" + "-2"' in line]
        grok_beta_lines = [line for line in lint_lines if f'"{"grok" + "-beta"}"' in line]
        self.assertEqual(len(grok_two_lines), 1)
        self.assertEqual(len(grok_beta_lines), 1)

        review_lines = (self.repo_root / "scripts" / "review_pr.py").read_text(encoding="utf-8").splitlines()
        prohibited_lines = [line for line in review_lines if "are strictly prohibited." in line]
        self.assertEqual(len(prohibited_lines), 1)

        diff = (
            "diff --git a/scripts/lint_factory.py b/scripts/lint_factory.py\n"
            f"+{grok_two_lines[0]}\n"
            f"+{grok_beta_lines[0]}\n"
            "diff --git a/scripts/review_pr.py b/scripts/review_pr.py\n"
            f"+{prohibited_lines[0]}\n"
            "diff --git a/tests/test_score_pr.py b/tests/test_score_pr.py\n"
            "+assert True\n"
        )
        scored = score_pr_diff(diff, summary="feat: add switchable model templates\n\nCloses #296")
        self.assertGreaterEqual(scored["score"], 9.0)

    def test_score_pr_cli_base_and_head(self):
        cmd = [sys.executable, str(self.repo_root / "scripts" / "score_pr.py"), "--base", "HEAD~1", "--head", "HEAD", "--json"]
        res = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0)
        self.assertIn('"score"', res.stdout)
        self.assertIn("gemini-4-hydrogen-low", res.stdout)


if __name__ == "__main__":
    unittest.main()
