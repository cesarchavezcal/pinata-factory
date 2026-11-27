#!/usr/bin/env python3
"""Tests for scripts/projects_registry.py."""

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch, MagicMock

import sys
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.projects_registry import (
    validate_registry_dict,
    load_registry,
    save_registry,
    add_project,
    remove_project,
    list_projects,
    set_active_project,
    get_active_project,
    discover_fallback_projects,
    RegistryValidationError,
)


class TestProjectsRegistry(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.registry_file = Path(self.test_dir) / "projects.json"

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_validate_registry_dict(self):
        valid = {
            "projects": [
                {
                    "id": "proj-1",
                    "name": "Project 1",
                    "path": "/path/to/proj1",
                    "repo_url": "https://github.com/org/proj1.git",
                    "repo_slug": "org/proj1",
                    "framework": "node",
                    "verify_command": "npm test",
                    "default": False,
                    "tags": ["web"],
                }
            ],
            "active_project_id": "proj-1",
        }
        self.assertTrue(validate_registry_dict(valid))

        invalid = {"projects": "not-a-list"}
        with self.assertRaises(RegistryValidationError):
            validate_registry_dict(invalid)

    def test_load_and_save_registry(self):
        # Empty file initially loads default
        data = load_registry(self.registry_file)
        self.assertEqual(data["projects"], [])
        self.assertIsNone(data["active_project_id"])

        # Save and reload
        data["projects"].append({
            "id": "test-p",
            "name": "Test Project",
            "path": self.test_dir,
            "repo_url": None,
            "repo_slug": None,
            "framework": "custom",
            "verify_command": None,
            "default": False,
            "tags": [],
        })
        save_registry(data, self.registry_file)

        reloaded = load_registry(self.registry_file)
        self.assertEqual(len(reloaded["projects"]), 1)
        self.assertEqual(reloaded["projects"][0]["name"], "Test Project")

    def test_add_and_remove_project(self):
        # Create a mock node project
        mock_proj = Path(self.test_dir) / "my-app"
        mock_proj.mkdir()
        (mock_proj / "package.json").write_text('{"name": "my-app"}', encoding="utf-8")

        added = add_project(mock_proj, registry_path=self.registry_file, name="Custom Name")
        self.assertEqual(added["name"], "Custom Name")
        self.assertEqual(added["framework"], "node")
        self.assertEqual(added["verify_command"], "npm test")

        reg = load_registry(self.registry_file)
        self.assertEqual(len(reg["projects"]), 1)

        # Adding same path again updates or deduplicates
        add_project(mock_proj, registry_path=self.registry_file, name="Updated Name")
        reg2 = load_registry(self.registry_file)
        self.assertEqual(len(reg2["projects"]), 1)
        self.assertEqual(reg2["projects"][0]["name"], "Updated Name")

        # Remove project
        removed = remove_project("Updated Name", registry_path=self.registry_file)
        self.assertTrue(removed)
        reg3 = load_registry(self.registry_file)
        self.assertEqual(len(reg3["projects"]), 0)

    def test_set_and_get_active_project(self):
        mock_proj = Path(self.test_dir) / "node-proj"
        mock_proj.mkdir()
        (mock_proj / "package.json").write_text('{}', encoding="utf-8")
        p = add_project(mock_proj, registry_path=self.registry_file)

        set_active_project(p["id"], registry_path=self.registry_file)
        active = get_active_project(registry_path=self.registry_file)
        self.assertIsNotNone(active)
        self.assertEqual(active["id"], p["id"])
        snapshot = Path(self.test_dir) / "active_project.json"
        self.assertTrue(snapshot.is_file())
        self.assertEqual(json.loads(snapshot.read_text(encoding="utf-8"))["id"], p["id"])

    def test_discover_fallback_projects(self):
        # Mock discovery directories
        search_dir = Path(self.test_dir) / "workspace"
        search_dir.mkdir()
        proj1 = search_dir / "proj-alpha"
        proj1.mkdir()
        (proj1 / "Cargo.toml").write_text('[package]\nname = "proj-alpha"', encoding="utf-8")

        discovered = discover_fallback_projects(search_dirs=[search_dir])
        self.assertTrue(any(d["name"] == "proj-alpha" for d in discovered))
        alpha = next(d for d in discovered if d["name"] == "proj-alpha")
        self.assertEqual(alpha["framework"], "rust")

    def test_list_projects_with_fallback_merging(self):
        # Configured project in registry
        p1 = Path(self.test_dir) / "p1"
        p1.mkdir()
        (p1 / "pyproject.toml").write_text("", encoding="utf-8")
        add_project(p1, registry_path=self.registry_file, name="Configured-Py")

        # Fallback project
        search_dir = Path(self.test_dir) / "search"
        search_dir.mkdir()
        p2 = search_dir / "discovered-go"
        p2.mkdir()
        (p2 / "go.mod").write_text("module test", encoding="utf-8")

        all_projects = list_projects(
            registry_path=self.registry_file,
            discover_fallback=True,
            search_dirs=[search_dir],
        )

        names = [p["name"] for p in all_projects]
        self.assertIn("Configured-Py", names)
        self.assertIn("discovered-go", names)

    def test_root_registry_and_configs_use_pinata_factory_identity(self):
        factory_dir = ROOT_DIR / ".factory"
        projects_data = json.loads((factory_dir / "projects.json").read_text(encoding="utf-8"))
        self.assertTrue(validate_registry_dict(projects_data))
        hub_entry = projects_data["projects"][0]
        self.assertEqual(hub_entry["id"], "cesarchavezcal-pinata-factory")
        self.assertEqual(hub_entry["name"], "Pinata Factory")
        self.assertTrue(hub_entry["path"].endswith("/pinata-factory"))
        self.assertEqual(hub_entry["repo_url"], "https://github.com/cesarchavezcal/pinata-factory.git")
        self.assertEqual(hub_entry["repo_slug"], "cesarchavezcal/pinata-factory")

        config_data = json.loads((factory_dir / "config.json").read_text(encoding="utf-8"))
        self.assertNotIn("templateRepo", config_data["repository"])
        self.assertEqual(config_data["repository"]["workingRepoVisibility"], "public")

        sync_data = json.loads((factory_dir / "template-sync.json").read_text(encoding="utf-8"))
        self.assertEqual(sync_data["templateRepo"], "cesarchavezcal/pinata-factory")

        schemas_dir = factory_dir / "schemas"
        for schema_name, expected_id in (
            ("lesson.schema.json", "https://github.com/cesarchavezcal/pinata-factory/schemas/memory/lesson.schema.json"),
            ("patterns.schema.json", "https://github.com/cesarchavezcal/pinata-factory/schemas/memory/patterns.schema.json"),
            ("run.schema.json", "https://github.com/cesarchavezcal/pinata-factory/schemas/runs/run.schema.json"),
        ):
            schema_data = json.loads((schemas_dir / schema_name).read_text(encoding="utf-8"))
            self.assertEqual(schema_data["$id"], expected_id)

        registry_schema = json.loads((schemas_dir / "projects-registry.schema.json").read_text(encoding="utf-8"))
        self.assertIn("Pinata Factory", registry_schema["description"])
        self.assertNotIn("subzero", registry_schema["description"].lower())


if __name__ == "__main__":
    unittest.main()
