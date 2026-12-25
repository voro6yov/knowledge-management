import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / "plugins/wiki-scaffold"
SCRIPT = WIKI / "scripts/wiki_layout.py"
TEMPLATES = WIKI / "skills/templates/skills"


class MarketplaceTests(unittest.TestCase):
    def test_same_plugins_and_versions(self):
        claude = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        codex = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        self.assertEqual(claude["name"], codex["name"])
        self.assertEqual({p["name"]: p["source"] for p in claude["plugins"]},
                         {p["name"]: p["source"]["path"] for p in codex["plugins"]})
        for item in claude["plugins"]:
            plugin = ROOT / item["source"]
            native = json.loads((plugin / ".claude-plugin/plugin.json").read_text())
            other = json.loads((plugin / ".codex-plugin/plugin.json").read_text())
            self.assertEqual(other.pop("skills"), "./skills/")
            self.assertEqual(native, other)
            self.assertEqual(native["name"], item["name"])
            for agent in (plugin / "agents").glob("*.md"):
                workflow = plugin / "workflows" / agent.name
                self.assertTrue(workflow.is_file())
                self.assertIn("workflows/" + agent.name, agent.read_text())
            for skill in (plugin / "skills").rglob("SKILL.md"):
                self.assertEqual(skill.parent.parent, plugin / "skills")
                self.assertIn("name: " + skill.parent.name + "\n", skill.read_text())


class WikiTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="wiki test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.skills = self.root / ".agents/skills"
        self.links = self.root / ".claude/skills"
        self.claude = self.root / "CLAUDE.md"
        self.agents = self.root / "AGENTS.md"

    def run_layout(self, command, success=True):
        result = subprocess.run([sys.executable, SCRIPT, command, self.root],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        if success:
            return json.loads(result.stdout)

    def prepare(self, *optional):
        self.agents.write_text("# Registry")
        for name in ("ingest", "query", "conventions", *optional):
            path = self.skills / name
            shutil.copytree(TEMPLATES / name, path)
            (path / "index.md").rename(path / "SKILL.md")

    def test_shared(self):
        self.prepare("lint", "unify", "evaluate")
        self.run_layout("link")
        self.assertEqual(self.claude.read_text(), "@AGENTS.md\n")
        self.assertEqual(self.run_layout("inspect"),
                         {"schema": "AGENTS.md", "skills": ".agents/skills"})
        for path in self.skills.iterdir():
            link = self.links / path.name
            self.assertFalse(os.path.isabs(os.readlink(link)))
            self.assertTrue((link / "SKILL.md").samefile(path / "SKILL.md"))
        self.assertTrue((self.links / "conventions/kinds/index.md").is_file())
        self.assertTrue((self.links / "unify/concept-unifier.md").is_file())
        self.assertTrue((self.links / "evaluate/evaluate.py").is_file())
        self.run_layout("link", False)

    def test_minimal(self):
        self.prepare()
        self.run_layout("link")
        self.assertEqual(sorted(p.name for p in self.links.iterdir()),
                         ["conventions", "ingest", "query"])

    def test_legacy_unchanged(self):
        self.claude.write_text("# Local schema")
        custom = self.links / "ingest/SKILL.md"
        custom.parent.mkdir(parents=True)
        custom.write_text("custom rules")
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(self.run_layout("inspect"),
                         {"schema": "CLAUDE.md", "skills": ".claude/skills"})
        self.run_layout("link", False)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        self.assertFalse(self.skills.parent.exists())

    def test_ambiguous(self):
        self.prepare()
        self.claude.write_text("custom")
        self.run_layout("inspect", False)
        self.run_layout("link", False)
        self.assertEqual(self.claude.read_text(), "custom")

    def test_missing_schema_or_dangling_import(self):
        self.run_layout("inspect", False)
        self.claude.write_text("@AGENTS.md")
        self.run_layout("inspect", False)

    def test_existing_links_directory(self):
        self.prepare()
        self.links.mkdir(parents=True)
        self.run_layout("link", False)
        self.assertFalse(self.claude.exists())

    def test_linked_destination(self):
        self.prepare()
        self.links.parent.symlink_to(self.skills.parent, target_is_directory=True)
        self.run_layout("link", False)
        self.assertFalse(self.claude.exists())
