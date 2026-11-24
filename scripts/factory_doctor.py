#!/usr/bin/env python3
"""
scripts/factory_doctor.py — Deterministic transcript collector and scoring engine for Pinata Factory.
Scans local transcripts (.system_generated/logs/transcript.jsonl) and factory runs (.factory/runs/)
to evaluate efficiency, procedure compliance, error loops, and tool-call health without leaking raw transcripts.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class SessionMetrics:
    session_id: str
    total_steps: int = 0
    total_tool_calls: int = 0
    failed_tool_calls: int = 0
    tool_loop_count: int = 0
    plan_mode_violations: int = 0
    errors_encountered: List[str] = field(default_factory=list)
    tools_used: Counter = field(default_factory=Counter)
    compliance_score: float = 1.0  # 0.0 to 1.0
    efficiency_score: float = 1.0  # 0.0 to 1.0
    status: str = "PASS"


class TranscriptScorer:
    """Parses and scores session transcript JSONL files deterministically."""

    def __init__(self, transcript_path: Path):
        self.path = Path(transcript_path)

    def parse(self) -> SessionMetrics:
        session_id = self.path.parent.parent.parent.name if self.path.parent.name == "logs" else self.path.stem
        metrics = SessionMetrics(session_id=session_id)

        if not self.path.exists():
            return metrics

        last_tool_signature: Optional[str] = None
        consecutive_tool_count = 0
        in_plan_mode = False

        try:
            with open(self.path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        step = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    metrics.total_steps += 1
                    content = str(step.get("content", ""))
                    src = step.get("source")
                    tp = step.get("type")
                    tool_calls = step.get("tool_calls", [])

                    # Track planning mode intent (only user prompts trigger or clear plan mode)
                    is_user_turn = (
                        src in ("USER_EXPLICIT", "USER")
                        or tp == "USER_INPUT"
                        or (src is None and tp is None and not tool_calls)
                    )
                    if is_user_turn:
                        if any(cmd in content.lower() for cmd in ("/plan", "/builtinslashcommandname.plan", "$planner", "/planner", "$plan")):
                            in_plan_mode = True
                        elif in_plan_mode:
                            in_plan_mode = False

                    # Check tool calls
                    if isinstance(tool_calls, list):
                        for call in tool_calls:
                            metrics.total_tool_calls += 1
                            name = call.get("name", "unknown")
                            raw_args = call.get("args")
                            if raw_args is None:
                                raw_args = call.get("arguments", {})
                            args = raw_args if isinstance(raw_args, dict) else {}
                            metrics.tools_used[name] += 1

                            # Check plan-mode write violations
                            if in_plan_mode:
                                if name in ("write_to_file", "replace_file_content") or (
                                    name == "run_command"
                                    and any(cmd in str(args.get("CommandLine", "")) for cmd in ("git commit", "git push", "gh pr create", "gh pr merge"))
                                ):
                                    metrics.plan_mode_violations += 1

                            # Tool loop detection: repeated same call signature
                            sig = f"{name}:{json.dumps(args, sort_keys=True)}"
                            if sig == last_tool_signature:
                                consecutive_tool_count += 1
                                if consecutive_tool_count >= 2:
                                    metrics.tool_loop_count += 1
                            else:
                                last_tool_signature = sig
                                consecutive_tool_count = 1

                    # Check status errors
                    if step.get("status") == "ERROR":
                        metrics.failed_tool_calls += 1
                        metrics.errors_encountered.append(content[:120])

        except Exception as e:
            metrics.errors_encountered.append(f"Parsing error: {e}")

        # Compute deterministic scores
        # Procedure compliance: penalized by plan mode violations
        metrics.compliance_score = max(0.0, 1.0 - (metrics.plan_mode_violations * 0.3))

        # Efficiency: penalized by repeated tool loops and failed calls
        loop_penalty = metrics.tool_loop_count * 0.15
        fail_penalty = (metrics.failed_tool_calls / max(1, metrics.total_tool_calls)) * 0.4
        metrics.efficiency_score = max(0.0, 1.0 - (loop_penalty + fail_penalty))

        if metrics.compliance_score < 0.6 or metrics.efficiency_score < 0.5:
            metrics.status = "FAIL"
        elif metrics.compliance_score < 0.8 or metrics.efficiency_score < 0.7:
            metrics.status = "WARN"

        return metrics


def find_transcripts(base_dir: Path) -> List[Path]:
    """Finds available transcript JSONL files in local runtime directories without duplicates."""
    candidates: Dict[Path, Path] = {}
    for p in Path(base_dir).glob("**/transcript*.jsonl"):
        if not p.is_file():
            continue
        parent = p.parent
        if parent not in candidates:
            candidates[parent] = p
        elif p.name == "transcript.jsonl":
            candidates[parent] = p
    return sorted(candidates.values())


def format_report_markdown(metrics_list: List[SessionMetrics]) -> str:
    """Formats scored session metrics into an executive diagnostic report."""
    if not metrics_list:
        return "# Factory Doctor Report\n\nNo session transcripts found."

    total_sessions = len(metrics_list)
    avg_compliance = sum(m.compliance_score for m in metrics_list) / total_sessions
    avg_efficiency = sum(m.efficiency_score for m in metrics_list) / total_sessions
    total_violations = sum(m.plan_mode_violations for m in metrics_list)
    total_loops = sum(m.tool_loop_count for m in metrics_list)

    gpa = (avg_compliance * 0.5 + avg_efficiency * 0.5) * 4.0
    grade = "A" if gpa >= 3.6 else "B" if gpa >= 3.0 else "C" if gpa >= 2.0 else "F"

    lines = [
        "# Pinata Factory Doctor — Health Report",
        "",
        f"**Factory Health Grade**: **{grade}** (GPA: {gpa:.2f}/4.00)",
        f"- **Sessions Scanned**: {total_sessions}",
        f"- **Average Procedure Compliance**: {avg_compliance * 100:.1f}%",
        f"- **Average Execution Efficiency**: {avg_efficiency * 100:.1f}%",
        f"- **Plan-Mode Violations Detected**: {total_violations}",
        f"- **Tool-Call Loops Detected**: {total_loops}",
        "",
        "## Session Breakdown",
        "",
        "| Session ID | Status | Compliance | Efficiency | Loops | Violations |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for m in metrics_list:
        sid = m.session_id[:12]
        lines.append(
            f"| `{sid}` | **{m.status}** | {m.compliance_score * 100:.0f}% | {m.efficiency_score * 100:.0f}% | {m.tool_loop_count} | {m.plan_mode_violations} |"
        )

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Pinata Factory Doctor Deterministic Scorer")
    parser.add_argument("--transcript", type=str, help="Path to specific transcript.jsonl file")
    parser.add_argument("--scan-dir", type=str, default=".", help="Directory to scan for transcripts")
    parser.add_argument("--json", action="store_true", help="Output raw JSON metrics")
    args = parser.parse_args()

    metrics_list: List[SessionMetrics] = []

    if args.transcript:
        p = Path(args.transcript)
        if not p.exists():
            print(f"Error: File not found: {p}", file=sys.stderr)
            return 1
        scorer = TranscriptScorer(p)
        metrics_list.append(scorer.parse())
    else:
        found = find_transcripts(Path(args.scan_dir))
        for p in found:
            scorer = TranscriptScorer(p)
            metrics_list.append(scorer.parse())

    if args.json:
        out = [asdict(m) for m in metrics_list]
        for item in out:
            # Convert counter for serialization
            item["tools_used"] = dict(item["tools_used"])
        print(json.dumps(out, indent=2))
    else:
        print(format_report_markdown(metrics_list))

    return 0


if __name__ == "__main__":
    sys.exit(main())
