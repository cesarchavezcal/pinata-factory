#!/usr/bin/env python3
"""
scripts/record_retro.py — Atomic retro memory store and pattern indexer for Pinata Factory.
Appends atomic friction lessons to .factory/memory/lessons.jsonl and computes the pattern index
in .factory/memory/patterns.json with POSIX fcntl.flock concurrency locking.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class Lesson:
    id: str
    timestamp: str
    failure_class: str
    target_skill: str
    summary: str
    session_id: Optional[str] = None
    rework_cause: Optional[str] = None


class RetroStore:
    def __init__(self, memory_dir: Optional[Path] = None):
        if memory_dir:
            self.memory_dir = Path(memory_dir)
        else:
            self.memory_dir = Path(".factory/memory")
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.lock_file = self.memory_dir / ".memory.lock"
        self.lessons_file = self.memory_dir / "lessons.jsonl"
        self.patterns_file = self.memory_dir / "patterns.json"

    def record_lesson(
        self,
        failure_class: str,
        target_skill: str,
        summary: str,
        session_id: Optional[str] = None,
        rework_cause: Optional[str] = None,
    ) -> Lesson:
        """Appends a new lesson atomically with fcntl lock."""
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        lesson_id = f"lesson-{int(time.time() * 1000)}"

        lesson = Lesson(
            id=lesson_id,
            timestamp=ts,
            failure_class=failure_class.strip(),
            target_skill=target_skill.strip(),
            summary=summary.strip(),
            session_id=session_id,
            rework_cause=rework_cause,
        )

        with open(self.lock_file, "w") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                # 1. Append to lessons.jsonl
                with open(self.lessons_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(asdict(lesson)) + "\n")

                # 2. Recompute patterns.json
                self._recompute_patterns()
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

        return lesson

    def _recompute_patterns(self) -> Dict[str, Any]:
        """Recomputes composite pattern frequencies from all lessons."""
        lessons = self.list_lessons()
        patterns: Dict[str, Dict[str, Any]] = {}

        for l in lessons:
            key = f"{l.failure_class}::{l.target_skill}"
            if key not in patterns:
                patterns[key] = {
                    "pattern_key": key,
                    "failure_class": l.failure_class,
                    "target_skill": l.target_skill,
                    "count": 0,
                    "threshold_met": False,
                    "recent_summaries": [],
                    "last_seen": l.timestamp,
                }
            patterns[key]["count"] += 1
            patterns[key]["recent_summaries"].append(l.summary)
            patterns[key]["threshold_met"] = patterns[key]["count"] >= 3
            patterns[key]["last_seen"] = l.timestamp

        with open(self.patterns_file, "w", encoding="utf-8") as f:
            json.dump(patterns, f, indent=2)

        return patterns

    def list_lessons(self) -> List[Lesson]:
        lessons: List[Lesson] = []
        if not self.lessons_file.exists():
            return lessons

        with open(self.lessons_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    data = json.loads(line)
                    lessons.append(Lesson(**data))
        return lessons

    def list_patterns(self) -> Dict[str, Any]:
        if not self.patterns_file.exists():
            return {}
        with open(self.patterns_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def check_thresholds(self, threshold: int = 3) -> List[Dict[str, Any]]:
        """Returns patterns that have met or exceeded the repetition threshold."""
        patterns = self.list_patterns()
        graduated: List[Dict[str, Any]] = []
        for key, p in patterns.items():
            if p.get("count", 0) >= threshold:
                graduated.append(p)
        return graduated


def main() -> int:
    parser = argparse.ArgumentParser(description="Pinata Factory Retro Memory Store")
    parser.add_argument("--record-retro", action="store_true", help="Record a new friction lesson")
    parser.add_argument("--failure-class", type=str, help="Failure category (e.g. procedure_violation, template_inertia)")
    parser.add_argument("--target-skill", type=str, help="Target skill or operating rule (e.g. orchestrate, plan-epic)")
    parser.add_argument("--summary", type=str, help="Concise summary of the friction point")
    parser.add_argument("--session-id", type=str, help="Optional session or thread ID")
    parser.add_argument("--list-patterns", action="store_true", help="List recurring patterns")
    parser.add_argument("--check-thresholds", action="store_true", help="List patterns ready for skill improvement PR")
    args = parser.parse_args()

    store = RetroStore()

    if args.record_retro:
        if not (args.failure_class and args.target_skill and args.summary):
            print("Error: --failure-class, --target-skill, and --summary are required to record a retro.", file=sys.stderr)
            return 1
        lesson = store.record_lesson(
            failure_class=args.failure_class,
            target_skill=args.target_skill,
            summary=args.summary,
            session_id=args.session_id,
        )
        print(f"Recorded lesson {lesson.id} -> Pattern {lesson.failure_class}::{lesson.target_skill}")
        return 0

    if args.list_patterns:
        patterns = store.list_patterns()
        print(json.dumps(patterns, indent=2))
        return 0

    if args.check_thresholds:
        graduated = store.check_thresholds()
        if not graduated:
            print("No patterns currently meet the repetition threshold (>= 3).")
        else:
            print(f"Found {len(graduated)} pattern(s) ready for improvement:")
            for p in graduated:
                print(f"- {p['pattern_key']} (Count: {p['count']})")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
