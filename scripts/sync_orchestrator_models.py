#!/usr/bin/env python3
"""Sync allowed models in models.allowed.yml from orchestrator capabilities.

Extracts available models from enabled providers (e.g. Antigravity, Grok, Cursor)
and merges them into models.allowed.yml.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Set
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
ALLOWED_FILE = ROOT_DIR / "models.allowed.yml"

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("sync_orchestrator_models")

FORBIDDEN_PATTERNS = ["argon"]


def query_orchestrator_capabilities() -> Dict[str, Any]:
    """Query live orchestrator capabilities using ACP CLI if available."""
    node_bin = os.environ.get("T3_ACP_MCP_NODE")
    entrypoint = os.environ.get("T3_ACP_MCP_ENTRYPOINT")
    if not node_bin:
        raise RuntimeError("T3_ACP_MCP_NODE environment variable not set.")

    cmd = [node_bin]
    if entrypoint:
        cmd.append(entrypoint)
    cmd.extend(["acp-mcp-call", "orchestrator_capabilities", "{}"])

    env = os.environ.copy()
    env["ELECTRON_RUN_AS_NODE"] = "1"

    res = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=10)
    if res.returncode != 0:
        raise RuntimeError(f"Failed to query orchestrator capabilities: {res.stderr.strip()}")

    return json.loads(res.stdout)


def extract_allowed_models_from_capabilities(caps: Dict[str, Any]) -> List[str]:
    """Extract model slugs from orchestrator capabilities for enabled providers."""
    providers = caps.get("providers", [])
    models_set: Set[str] = set()

    for provider in providers:
        # Check if provider can run tasks
        if not provider.get("canRunChildTask", False):
            continue
        constraints = provider.get("constraints", [])
        if any("disabled" in str(c).lower() for c in constraints):
            continue

        provider_id = provider.get("providerInstanceId", "")
        models = provider.get("models", [])

        for model_entry in models:
            model_id = str(model_entry.get("id", "")).strip()
            if not model_id or model_id == "default":
                continue

            # Check forbidden patterns
            if any(forbidden in model_id.lower() for forbidden in FORBIDDEN_PATTERNS):
                continue

            # Check if this model has effort / thinking levels
            options = model_entry.get("options", [])
            effort_option = None
            for opt in options:
                opt_id = opt.get("id", "")
                if opt_id in ("thinking_level", "reasoning_effort", "effort"):
                    effort_option = opt
                    break

            if effort_option and "values" in effort_option:
                values = effort_option["values"]
                # Only expand standard low/medium/high/xhigh levels
                for val in values:
                    if val in ("low", "medium", "high", "xhigh"):
                        slug = f"{model_id}-{val}"
                        if not any(f in slug.lower() for f in FORBIDDEN_PATTERNS):
                            models_set.add(slug)
                # Also include base model id
                models_set.add(model_id)
            else:
                models_set.add(model_id)

    # Return sorted list
    return sorted(models_set)


def sync_models_allowed_file(filepath: Path | str, new_models: List[str]) -> List[str]:
    """Merge new models into models.allowed.yml preserving existing ones."""
    p = Path(filepath)
    existing_models: List[str] = []
    if p.exists():
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if isinstance(data, dict):
                    existing_models = data.get("models", [])
                elif isinstance(data, list):
                    existing_models = data
        except Exception as e:
            logger.warning("Could not read existing %s: %s", p, e)

    merged: List[str] = []
    seen: Set[str] = set()

    for m in existing_models:
        m_str = str(m).strip()
        if m_str and m_str not in seen:
            merged.append(m_str)
            seen.add(m_str)

    for m in new_models:
        m_str = str(m).strip()
        if m_str and m_str not in seen:
            merged.append(m_str)
            seen.add(m_str)

    output_data = {"models": merged}
    with open(p, "w", encoding="utf-8") as f:
        f.write("# Allowed models for Grok Bot Agent Factory\n")
        f.write("# Only models listed here may be used in models.yml.\n")
        yaml.dump(output_data, f, sort_keys=False, default_flow_style=False)

    return merged


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync allowed models from orchestrator capabilities.")
    parser.add_argument("--input-json", help="Path to capabilities JSON or '-' for stdin.")
    parser.add_argument("--sync", action="store_true", help="Sync models directly into models.allowed.yml.")
    parser.add_argument("--allowed-file", default=str(ALLOWED_FILE), help="Path to models.allowed.yml")
    args = parser.parse_args()

    caps: Dict[str, Any] = {}
    if args.input_json:
        if args.input_json == "-":
            caps = json.load(sys.stdin)
        else:
            with open(args.input_json, "r", encoding="utf-8") as f:
                caps = json.load(f)
    else:
        try:
            caps = query_orchestrator_capabilities()
        except Exception as e:
            logger.warning("Could not query live orchestrator capabilities (%s). Using existing models.", e)
            return 0

    extracted = extract_allowed_models_from_capabilities(caps)
    if not extracted:
        logger.info("No new models extracted.")
        return 0

    if args.sync:
        merged = sync_models_allowed_file(args.allowed_file, extracted)
        logger.info("Synced %d allowed models to %s", len(merged), args.allowed_file)
    else:
        for m in extracted:
            print(m)

    return 0


if __name__ == "__main__":
    sys.exit(main())
