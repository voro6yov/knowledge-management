import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


PLUGIN = Path(__file__).resolve().parents[1] / "plugins/wiki-scaffold"
PAYLOAD = PLUGIN / "skills/templates/skills"


class WikiRulesTests(unittest.TestCase):
    def setUp(self):
        self.spec = {
            "operations": ["ingest", "query", "lint", "unify"],
            "relationships": [{"verb": "mitigates", "inverse": "mitigated-by"},
                              {"verb": "pairs with", "symmetric": True}],
            "frontmatter": {"concept": ["kind", "maturity"],
                            "source": ["type", "medium", "title", "date", "tags"]},
        }

    def render(self, valid=True):
        result = subprocess.run([sys.executable, PLUGIN / "scripts/wiki_rules.py"],
                                input=json.dumps(self.spec), capture_output=True, text=True)
        if valid:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(result.stderr.startswith("ERROR:"), result.stderr)
            self.assertFalse(result.stdout)
        return result.stdout

    def test_both_directions_and_symmetric(self):
        rules = self.render()
        self.assertIn("`mitigates` → `mitigated-by`", rules)
        self.assertIn("`mitigated-by` → `mitigates`", rules)
        self.assertEqual(rules.count("`pairs with` → `pairs with`"), 1)
        self.assertNotIn("specializes", rules)

    def test_invalid_or_conflicting_mirrors(self):
        for row in [{"verb": "mitigated-by", "symmetric": True},
                    {"verb": "other", "inverse": "pairs with"},
                    {"verb": "x", "inverse": "x"},
                    {"verb": "x", "symmetric": True, "inverse": "y"},
                    {"verb": "x", "symmetric": False}, {"verb": "x"}]:
            with self.subTest(row=row):
                self.spec["relationships"] = self.spec["relationships"][:2] + [row]
                self.render(False)

    def test_source_fields(self):
        self.assertIn("- `source`: `type`, `medium`, `title`, `date`, `tags`", self.render())
        self.spec["frontmatter"]["source"] = ["title", "edition"]
        rules = self.render()
        self.assertIn("- `source`: `title`, `edition`", rules)
        for key in ("rating", "consumed", "authors", "year", "medium"):
            self.assertNotIn(f"`{key}`", rules)

    def test_default_and_custom_maturity(self):
        default = self.render()
        self.assertIn("Initial: `seedling`", default)
        self.assertIn("Unify: `growing`, `evergreen`", default)
        self.spec["maturity_scheme"] = ["proposed", "accepted", "superseded"]
        self.assertIn("Unify: confirm", self.render())
        self.spec["unify_maturities"] = ["accepted"]
        custom = self.render()
        self.assertIn("Initial: `proposed`", custom)
        self.assertIn("Unify: `accepted`\n", custom)
        self.assertNotIn("seedling", custom)

    def test_invalid_maturity(self):
        for values in ([], ["x", "x"], [" "], "published"):
            self.spec["maturity_scheme"] = values
            self.render(False)
        self.spec["maturity_scheme"] = ["draft", "published"]
        for values in ([], ["unknown"], None):
            self.spec["unify_maturities"] = values
            self.render(False)
        self.spec["operations"].remove("unify")
        self.spec["unify_maturities"] = ["published"]
        self.render(False)

    def test_adopt_without_seeds(self):
        self.spec.update(seed_concepts=[], examples=[])
        with tempfile.TemporaryDirectory() as tmp:
            wiki = Path(tmp)
            note = wiki / "existing.md"
            note.write_text("original note")
            (wiki / "AGENTS.md").write_text(self.render())
            for name in ["conventions", *self.spec["operations"]]:
                folder = wiki / ".agents/skills" / name
                shutil.copytree(PAYLOAD / name, folder)
                (folder / "index.md").rename(folder / "SKILL.md")
            shutil.copytree(PLUGIN / "skills/templates/agents", wiki / ".claude/agents")
            subprocess.run([sys.executable, PLUGIN / "scripts/wiki_layout.py", "link", wiki],
                           capture_output=True, check=True)
            self.assertEqual(note.read_text(), "original note")
            self.assertFalse((wiki / "concepts").exists())
            for path in wiki.rglob("*.md"):
                self.assertNotIn("{{", path.read_text(), str(path))

    def test_skills_consult_active_schema(self):
        for theme in ["conventions/relationships", "conventions/source",
                      "conventions/concept", "ingest", "lint", "query", "unify"]:
            text = (PAYLOAD / theme / "index.md").read_text()
            self.assertIn("AGENTS.md", text, theme)
            for obsolete in ["exactly these five", "seedling", "evergreen",
                             "missing `medium` or `consumed`", "rating: 5"]:
                self.assertNotIn(obsolete, text, theme)
