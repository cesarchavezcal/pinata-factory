#!/usr/bin/env python3
"""Tests for Issue-Anchor Hard Gate (Rule 0) on orchestrator intake."""

import unittest
from pathlib import Path
import re


def parse_issue_identifier(arg: str) -> int | None:
    """Extracts numeric issue identifier from string, or returns None if un-anchored."""
    if not arg or not isinstance(arg, str):
        return None
    cleaned = arg.strip()
    # Match #123, 123, or issue/123
    match = re.match(r"^(?:#|issue/)?(\d+)$", cleaned, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def validate_orchestrate_input(prompt: str) -> dict:
    """Validates orchestrator input against Rule 0 (Issue-Anchor Hard Gate)."""
    issue_id = parse_issue_identifier(prompt)
    if issue_id is not None:
        return {"status": "ANCHORED", "issue_id": issue_id}
    return {
        "status": "HALT_UNANCHORED",
        "action": "gh issue create",
        "reason": "Rule 0: Every $orchestrate run must be bound to an explicit issue identifier (#<N>).",
    }


class TestOrchestrateGate(unittest.TestCase):
    def test_numeric_issue_passes(self):
        res = validate_orchestrate_input("259")
        self.assertEqual(res["status"], "ANCHORED")
        self.assertEqual(res["issue_id"], 259)

    def test_hash_prefix_issue_passes(self):
        res = validate_orchestrate_input("#259")
        self.assertEqual(res["status"], "ANCHORED")
        self.assertEqual(res["issue_id"], 259)

    def test_issue_slash_prefix_passes(self):
        res = validate_orchestrate_input("issue/259")
        self.assertEqual(res["status"], "ANCHORED")
        self.assertEqual(res["issue_id"], 259)

    def test_freeform_prompt_triggers_halt_and_issue_creation(self):
        res = validate_orchestrate_input("the brief")
        self.assertEqual(res["status"], "HALT_UNANCHORED")
        self.assertEqual(res["action"], "gh issue create")

    def test_empty_prompt_triggers_halt(self):
        res = validate_orchestrate_input("")
        self.assertEqual(res["status"], "HALT_UNANCHORED")

    def test_descriptive_idea_triggers_halt(self):
        res = validate_orchestrate_input("integrate ui-sdk into interface-engineering")
        self.assertEqual(res["status"], "HALT_UNANCHORED")
        self.assertIn("Rule 0", res["reason"])


if __name__ == "__main__":
    unittest.main()
