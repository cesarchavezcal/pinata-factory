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


def classify_factory_entry(prompt: str) -> dict:
    """Classifies factory entry: anchored, mint-and-anchor, or exploratory chat."""
    issue_id = parse_issue_identifier(prompt)
    if issue_id is not None:
        return {"status": "ANCHORED", "issue_id": issue_id}

    folded = prompt.strip().lower() if isinstance(prompt, str) else ""
    planner_or_work = (
        folded in {"$planner", "$work", "ready to build"}
        or folded.startswith("$planner")
        or folded.startswith("$work")
    )
    if planner_or_work:
        embedded = re.search(r"(?:#|issue/)(\d+)\b", folded)
        if embedded:
            return {"status": "ANCHORED", "issue_id": int(embedded.group(1))}
        return {
            "status": "MINT_AND_ANCHOR",
            "action": "scripts/create_issue.py",
            "application_edits": False,
            "reason": (
                "Entering $planner or $work without #N mints a canonical #219 issue "
                "via scripts/create_issue.py and refuses application edits until "
                "artifacts/<id>/plan.md is approved."
            ),
        }

    return {
        "status": "EXPLORATORY",
        "action": None,
        "reason": "Exploratory chat mints nothing and edits no application code.",
    }


def validate_orchestrate_input(prompt: str) -> dict:
    """Validates orchestrator input against Rule 0."""
    return classify_factory_entry(prompt)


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

    def test_freeform_prompt_is_exploratory(self):
        res = validate_orchestrate_input("the brief")
        self.assertEqual(res["status"], "EXPLORATORY")
        self.assertNotEqual(res.get("action"), "gh issue create")

    def test_empty_prompt_is_exploratory(self):
        res = validate_orchestrate_input("")
        self.assertEqual(res["status"], "EXPLORATORY")
        self.assertNotEqual(res.get("action"), "gh issue create")

    def test_descriptive_idea_is_exploratory(self):
        res = validate_orchestrate_input("integrate ui-sdk into interface-engineering")
        self.assertEqual(res["status"], "EXPLORATORY")
        self.assertNotEqual(res.get("action"), "gh issue create")

    def test_ready_to_build_mints_and_anchors_before_edits(self):
        res = validate_orchestrate_input("ready to build")
        self.assertEqual(res["status"], "MINT_AND_ANCHOR")
        self.assertEqual(res["action"], "scripts/create_issue.py")
        self.assertFalse(res["application_edits"])


if __name__ == "__main__":
    unittest.main()
