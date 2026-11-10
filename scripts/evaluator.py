#!/usr/bin/env python3
"""Outer Loop Evaluator for Grok Bot Agent Factory.

Inspects completed work-item runs and artifacts to extract structured Lesson
records against the four Quality Rubrics, recording them to the Memory Store.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from scripts.memory_store import record_lesson, resolve_memory_dir


def evaluate_work_item(
    work_item: Dict[str, Any],
    *,
    audit_log: Optional[str] = None,
    diff_text: Optional[str] = None,
    mem_dir: Optional[Path] = None,
    threshold: int = 3,
) -> List[Dict[str, Any]]:
    """Evaluates a completed work-item against the Quality Rubrics and records lessons."""
    work_item_id = work_item.get("id", "unknown")
    target_skill = work_item.get("primarySkill") or work_item.get("builder", "poteto-mode")
    pr_url = work_item.get("prUrl")
    recorded_lessons = []

    # 1. Rubric: rework_frequency
    retry_count = work_item.get("retryCount", 0)
    if retry_count > 0:
        evidence = f"Work-item required {retry_count} rework retry attempts."
        if audit_log:
            evidence += f" Interrogation critique: {audit_log[:500]}"
        res = record_lesson(
            work_item_id=work_item_id,
            target_skill=target_skill,
            failure_class="audit_interrogation_failure",
            rubric_violated="rework_frequency",
            evidence_summary=evidence,
            pr_url=pr_url,
            threshold=threshold,
            mem_dir=mem_dir,
        )
        recorded_lessons.append(res)

    # 2. Rubric: reproduction_failure / blockers
    blockers = work_item.get("blockers", [])
    for blocker in blockers:
        if "reproduc" in blocker.lower() or "cannot reproduce" in blocker.lower():
            res = record_lesson(
                work_item_id=work_item_id,
                target_skill=target_skill,
                failure_class="reproduction_failure",
                rubric_violated="plan_then_build",
                evidence_summary=f"Reproduction blocker recorded: {blocker}",
                pr_url=pr_url,
                threshold=threshold,
                mem_dir=mem_dir,
            )
            recorded_lessons.append(res)

    # 3. Rubric: diff_economy
    if diff_text:
        lines = diff_text.strip().splitlines()
        added_lines = [l for l in lines if l.startswith("+") and not l.startswith("+++")]
        if len(added_lines) > 500:
            res = record_lesson(
                work_item_id=work_item_id,
                target_skill=target_skill,
                failure_class="excessive_churn",
                rubric_violated="diff_economy",
                evidence_summary=f"Diff exceeded economy threshold: {len(added_lines)} added lines.",
                pr_url=pr_url,
                threshold=threshold,
                mem_dir=mem_dir,
            )
            recorded_lessons.append(res)

    # 4. Rubric: template_integrity / missing scaffold templates
    project_path_str = work_item.get("projectPath")
    if project_path_str:
        project_path = Path(project_path_str)
        scaffold_lessons = evaluate_project_templates(
            project_path,
            work_item_id=work_item_id,
            mem_dir=mem_dir,
            threshold=threshold,
        )
        recorded_lessons.extend(scaffold_lessons)

    # 5. Rubric: plan_then_build / task_card_schema_drift
    issue_body = work_item.get("issueBody")
    if issue_body:
        schema_lessons = evaluate_task_card_schema(
            issue_body,
            work_item_id=work_item_id,
            target_skill=target_skill if target_skill != "poteto-mode" else "plan-epic",
            pr_url=pr_url,
            mem_dir=mem_dir,
            threshold=threshold,
        )
        recorded_lessons.extend(schema_lessons)

    return recorded_lessons


def evaluate_project_templates(
    project_path: Path,
    *,
    work_item_id: str = "scaffold-eval",
    mem_dir: Optional[Path] = None,
    threshold: int = 3,
) -> List[Dict[str, Any]]:
    """Evaluates whether a client project possesses intact GitHub workflows and issue/PR templates."""
    missing = []
    issue_template_dir = project_path / ".github" / "ISSUE_TEMPLATE"
    required_templates = ["task-card.yml", "bug.yml", "feature.md", "config.yml"]
    if not issue_template_dir.exists():
        missing.append(".github/ISSUE_TEMPLATE/")
    else:
        for tmpl in required_templates:
            if not (issue_template_dir / tmpl).exists():
                missing.append(f".github/ISSUE_TEMPLATE/{tmpl}")

    pr_template = project_path / ".github" / "PULL_REQUEST_TEMPLATE.md"
    if not pr_template.exists():
        missing.append(".github/PULL_REQUEST_TEMPLATE.md")

    recorded_lessons = []
    if missing:
        res = record_lesson(
            work_item_id=work_item_id,
            target_skill="scaffold-project",
            failure_class="missing_scaffold_templates",
            rubric_violated="template_integrity",
            evidence_summary=f"Project at {project_path} is missing templates: {', '.join(missing)}",
            threshold=threshold,
            mem_dir=mem_dir,
        )
        recorded_lessons.append(res)

    return recorded_lessons


def evaluate_task_card_schema(
    issue_body: str,
    *,
    work_item_id: str = "task-card-eval",
    target_skill: str = "plan-epic",
    pr_url: Optional[str] = None,
    mem_dir: Optional[Path] = None,
    threshold: int = 3,
) -> List[Dict[str, Any]]:
    """Evaluates whether an issue description conforms to the mandatory Task Card schema."""
    required_sections = ["## Goal", "## Done when", "## Don't touch"]
    missing = [sec for sec in required_sections if sec not in issue_body]
    recorded_lessons = []
    if missing:
        res = record_lesson(
            work_item_id=work_item_id,
            target_skill=target_skill,
            failure_class="task_card_schema_drift",
            rubric_violated="plan_then_build",
            evidence_summary=f"Issue task card violates schema: missing sections {', '.join(missing)}",
            pr_url=pr_url,
            threshold=threshold,
            mem_dir=mem_dir,
        )
        recorded_lessons.append(res)
    return recorded_lessons


def evaluate_work_item_file(
    file_path: Path,
    mem_dir: Optional[Path] = None,
    threshold: int = 3,
) -> List[Dict[str, Any]]:
    """Loads a work-item JSON file and evaluates it."""
    with open(file_path, "r", encoding="utf-8") as f:
        work_item = json.load(f)

    work_item_id = work_item.get("id", file_path.stem)
    audit_path = file_path.parent.parent / "artifacts" / work_item_id / "audit.log"
    audit_log = None
    if audit_path.exists():
        with open(audit_path, "r", encoding="utf-8") as af:
            audit_log = af.read()

    return evaluate_work_item(
        work_item,
        audit_log=audit_log,
        mem_dir=mem_dir,
        threshold=threshold,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate factory run artifacts and record lessons.")
    parser.add_argument("--work-item", type=str, help="Path to work-item JSON file")
    parser.add_argument("--project-path", type=str, help="Path to client project repository to verify templates")
    parser.add_argument("--threshold", type=int, default=3, help="Repetition threshold")
    args = parser.parse_args()

    if args.work_item:
        results = evaluate_work_item_file(Path(args.work_item), threshold=args.threshold)
        print(f"Recorded {len(results)} lesson(s) for {args.work_item}")
    elif args.project_path:
        results = evaluate_project_templates(Path(args.project_path), threshold=args.threshold)
        print(f"Recorded {len(results)} lesson(s) for project templates at {args.project_path}")
    else:
        print("Usage: evaluator.py [--work-item <path-to-work-item.json> | --project-path <path>]")
        sys.exit(1)


if __name__ == "__main__":
    main()
