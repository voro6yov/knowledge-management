"""Exercise the copied skill, including scratch-only review and local schema variants."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/wiki-scaffold"
PAYLOAD = PLUGIN / "skills/templates/skills"


def concept(title, body, refs="", edges=""):
    return (f"---\nkind: practice\n---\n# {title}\n\n{title} definition.\n\n"
            f"## What it is\n\n{body}\n\n## Relationships\n\n{edges}\n\n"
            f"## Across sources\n\n{refs}\n")


class IngestTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="wiki ingest ")
        self.addCleanup(tmp.cleanup)
        self.wiki = Path(tmp.name) / "live"
        self.work = Path(tmp.name) / "scratch"
        self.skill = self.wiki / ".agents/skills/ingest"
        shutil.copytree(PAYLOAD / "ingest", self.skill)
        (self.skill / "index.md").rename(self.skill / "SKILL.md")
        self.script = self.skill / "ingest.py"
        self.plan = self.work / "plan.json"
        for parent in (self.wiki, self.work):
            for d in ("ideas", "notes"):
                (parent / d).mkdir(parents=True)
        self.draft = self.work / "ideas/storage.md"
        self.draft.write_text(concept("Storage", "Seal jars.\n\n### Cooling\n\nAvoid heat.",
                                      "- [[notes/a|Field notes]]\n- [[notes/b]]"))
        for slug in ("a", "b"):
            (self.work / f"notes/{slug}.md").write_text(
                f"# {slug}\n\n## Coverage\n\nChapter 1\n\n## Filed into\n\n[[ideas/storage]]\n")
        self.jar = self.wiki / "ideas/jars.md"
        self.jar.write_text(concept("Jars", "Glass jars store food."))
        self.heat = self.wiki / "ideas/heat.md"
        self.heat.write_text(concept("Heat", "Heat exposure limits shelf life."))
        self.data = dict(concepts="ideas", source_dir="notes",
                         sources=[dict(id="a", inventory=[["p1", "seal", ""]],
                                       units=[["a1", "p1", "Storage", "Seal jars.", ["vessels"]]],
                                       checks=[["a1", "p1", "seal", "storage", "Seal jars."]]),
                                  dict(id="b", inventory=[["p2", "heat", ""]],
                                       units=[["b1", "p2", "Cooling", "Avoid heat.", []]],
                                       checks=[["b1", "p2", "heat", "storage", "Avoid heat."]])],
                         relations=[["a1", "complements", "b1", "p1 and p2"]],
                         routes=[["a1", "storage", "page", "How to store?"],
                                 ["b1", "storage", "section", "Cooling"]],
                         mirrors={"protects": "protected by", "protected by": "protects",
                                  "overlaps": "overlaps"},
                         links=[["storage", "typed", "protects", "jars", "Seal jars.", "Glass jars", "seal"],
                                ["storage", "context", "", "heat", "Avoid heat", "Heat exposure", "caution"]])

    def cli(self, mode, error=None):
        self.plan.write_text(json.dumps(self.data))
        result = subprocess.run([sys.executable, "-B", self.script, mode, self.plan],
                                cwd=self.wiki, text=True, capture_output=True)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

    def test_batch_review_then_apply(self):
        original = self.jar.read_bytes()
        self.assertTrue(self.cli("catalog")["jars"])
        options = self.cli("candidates")
        self.assertEqual(options["relations"][0][5], "internal")
        self.assertEqual(set(options["candidates"]), {"jars", "heat"})
        self.assertEqual(self.cli("wire")["wired"], ["jars", "storage"])
        self.assertEqual(self.jar.read_bytes(), original)
        self.assertFalse((self.wiki / "ideas/storage.md").exists())
        self.assertIn("protected by :: [[ideas/storage]]", (self.work / "ideas/jars.md").read_text())
        self.assertIn("[[ideas/heat|Avoid heat]].", self.draft.read_text())
        self.assertFalse((self.work / "ideas/heat.md").exists())
        self.cli("check")
        self.cli("verify", "differ")
        for d in ("ideas", "notes"):
            shutil.copytree(self.work / d, self.wiki / d, dirs_exist_ok=True)
        self.cli("verify")
        self.cli("wire", "duplicate pair")

    def test_inventory_detects_loss_before_and_after_synthesis(self):
        item = self.data["sources"][0]
        item["inventory"].extend([["p1", "rate", ""], ["p1", "zero time", ""]])
        self.cli("catalog", "Unchecked inventory")
        item["units"].append(["a2", "p1", "Rate", "Jars per hour", []])
        self.data["routes"].append(["a2", "storage", "section", "Calculate rate"])
        item["checks"].extend([
            ["a2", "p1", "rate", "storage", "Rate = jars / hours."],
            ["a2", "p1", "zero time", "storage", "Requires positive hours."]])
        self.cli("catalog")
        self.draft.write_text(self.draft.read_text().replace(
            "Seal jars.", "Seal jars. Rate = jars / hours."))
        self.cli("candidates", "Unverified check")
        self.draft.write_text(self.draft.read_text().replace(
            "hours.", "hours. Requires positive hours."))
        self.cli("candidates")

    def test_excluded_figure_requires_disclosure(self):
        item = self.data["sources"][0]
        item["inventory"].append(["fig. 2", "scale", "unreadable axis"])
        self.cli("candidates", "Undisclosed exclusion")
        source = self.work / "notes/a.md"
        source.write_text(source.read_text().replace(
            "Chapter 1", "Chapter 1\n- fig. 2 — unreadable axis"))
        self.cli("candidates")
        item["inventory"][0][2] = "out of scope"
        self.cli("catalog", "Unexpected checks")

    def test_inventory_requires_specific_unique_details(self):
        item = self.data["sources"][0]
        item["inventory"] = []
        self.cli("catalog", "Missing inventory")
        item["inventory"] = [["p1", "seal", " "]]
        self.cli("catalog", "Incomplete inventory")
        item["inventory"] = [["p1", "seal", ""], ["p1", " seal", "skip"]]
        self.cli("catalog", "Duplicate inventory")

    def test_missing_or_misplaced_knowledge(self):
        self.data["sources"][1]["checks"][0][-1] = "Never heat."
        self.cli("candidates", "Unverified check")
        self.data["routes"].pop()
        self.cli("wire", "Unrouted")
        self.data["routes"].append(self.data["routes"][0])
        self.cli("wire", "Bad route")

    def test_no_partial_wire_on_invalid_pair(self):
        old = self.draft.read_bytes()
        self.data["links"][1][4] = "Cooling"
        self.cli("wire", "markup")
        self.assertEqual(old, self.draft.read_bytes())
        self.assertFalse((self.work / "ideas/jars.md").exists())
        self.data["links"][0][2] = "requires"
        self.cli("wire", "Unregistered relation")

    def test_symmetric_and_mirror_recheck(self):
        self.data["links"][0][2] = "overlaps"
        self.cli("wire")
        mirror = self.work / "ideas/jars.md"
        self.assertIn("overlaps :: [[ideas/storage]]", mirror.read_text())
        mirror.write_text(self.jar.read_text())
        self.cli("check", "mirror")

    def test_empty_catalog_and_source_only(self):
        self.jar.unlink()
        self.heat.unlink()
        self.assertEqual(self.cli("catalog"), {})
        self.data["links"] = []
        self.data["routes"][1] = ["b1", "b", "review", "uncertain"]
        self.data["sources"][1]["checks"][0][-2] = "@source"
        (self.work / "notes/b.md").write_text("# B\n\nAvoid heat.\n\n## Coverage\n\np2\n\n## Filed into\n")
        self.assertEqual(self.cli("candidates")["relations"][0][5], "unresolved")
        self.cli("wire")
        self.cli("check")

    def test_duplicate_source_or_bad_relation(self):
        self.data["sources"][1]["id"] = "a"
        self.cli("catalog", "Duplicate source")
        self.data["sources"][1]["id"] = "b"
        self.data["relations"][0][2] = "missing"
        self.cli("catalog", "Invalid KIR")

    def test_no_linked_draft_writes(self):
        original = self.jar.read_bytes()
        (self.work / "ideas/jars.md").symlink_to(self.jar)
        self.cli("wire", "relative")
        self.assertEqual(original, self.jar.read_bytes())
        self.data["concepts"] = "../live"
        self.cli("wire", "relative")

    def test_template_files_are_portable(self):
        for name in ("contract.md", "review.md", "ingest.py"):
            self.assertTrue((self.skill / name).is_file())
        self.assertIn("ingest/SKILL.md", (PLUGIN / "skills/new-wiki/SKILL.md").read_text())
        self.assertNotIn("5–15", (PAYLOAD / "conventions/concept/index.md").read_text())

    def test_chapter_must_keep_prior_filing(self):
        (self.wiki / "notes/a.md").write_text(
            "# A\n\n## Coverage\n\nChapter 0\n\n## Filed into\n\n[[ideas/jars]]\n")
        self.cli("wire")
        self.cli("check", "Lost earlier filing")
        note = self.work / "notes/a.md"
        note.write_text(note.read_text().replace("Chapter 1", "Chapters 0–1") + "[[ideas/jars]]\n")
        self.cli("check")

    def test_preserve_prior_provenance(self):
        (self.wiki / "ideas/storage.md").write_text(concept("Storage", "Seal jars.", "[[notes/earlier]]"))
        self.cli("wire")
        self.cli("check", "Lost provenance")

    def test_no_links_inside_code(self):
        self.draft.write_text(self.draft.read_text().replace("Avoid heat.", "```\nAvoid heat.\n```"))
        self.cli("wire", "markup")

    def test_two_context_links_in_a_sentence(self):
        self.draft.write_text(self.draft.read_text().replace("Seal jars.", "Seal jars. Protect lids."))
        self.data["links"][0] = ["storage", "context", "", "jars", "Seal jars", "Glass jars", "seal"]
        self.data["links"][1][4] = "Protect lids"
        self.cli("wire")
        self.cli("check")
        self.assertIn("[[ideas/jars|Seal jars]]. [[ideas/heat|Protect lids]].", self.draft.read_text())
