"""Exercise the copied skill, including scratch-only review and local schema variants."""
import json
import os
from unittest.mock import patch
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
        state = patch.dict(os.environ, XDG_STATE_HOME=str(Path(tmp.name) / "state"))
        state.start()
        self.addCleanup(state.stop)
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
        self.data = dict(mode="joint", reviews=[], concepts="ideas", source_dir="notes",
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

    def cli(self, mode, error=None, *options):
        args = [sys.executable, "-B", self.script, mode]
        if mode not in ("next", "status", "resume", "abort"):
            self.plan.write_text(json.dumps(self.data))
            args.append(self.plan)
        result = subprocess.run([*args, *options],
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

    def test_global_queue_and_incremental_filter(self):
        self.data["routes"][1][1:3] = ["heat", "page"]
        self.data["sources"][1]["checks"][0][3] = "heat"
        self.draft.write_text(concept("Storage", "Seal jars. Avoid heat.", "[[notes/a]]"))
        (self.work / "ideas/heat.md").write_text(concept("Heat", "Avoid heat.", "[[notes/b]]"))
        (self.work / "notes/b.md").write_text("# B\n\n## Coverage\n\np2\n\n## Filed into\n[[ideas/heat]]\n")
        (self.wiki / "ideas/font.md").write_text(concept("Font", "Select readable glyphs for print."))
        self.data["relations"] = []
        options = self.cli("candidates")
        self.assertEqual(set(options["candidates"]), {"jars"})
        self.assertIn(["heat", "storage"], [row[:2] for row in options["queue"]])
        self.data["routes"].reverse()
        self.data["sources"].reverse()
        self.assertEqual(self.cli("candidates")["queue"], options["queue"])
        self.data["links"] = []
        self.cli("wire", "Unreviewed")
        self.data["reviews"] = [[x, y, "reject", "No specific dependency"]
                                for x, y, *_ in options["queue"]]
        self.cli("wire")
        self.cli("check")
        self.data["reviews"].pop()
        self.cli("check", "Unreviewed")

    def test_explicit_relation_and_alias_survive(self):
        self.data["routes"][1][1:3] = ["glacier", "page"]
        self.data["sources"][1]["checks"][0][3] = "glacier"
        self.draft.write_text(concept("Storage", "Seal jars.", "[[notes/a]]"))
        (self.work / "ideas/glacier.md").write_text(concept("Glacier", "Avoid heat.", "[[notes/b]]"))
        (self.work / "notes/b.md").write_text("# B\n\n## Coverage\n\np2\n\n## Filed into\n[[ideas/glacier]]\n")
        (self.wiki / "ideas/pots.md").write_text(concept("Pots", "Vessels."))
        queue = self.cli("candidates")["queue"]
        self.assertTrue(any(a == "glacier" and b == "storage" and
                            any(r.startswith("source:") for r in reasons)
                            for a,b,reasons,*_ in queue))
        self.assertIn(["pots", "storage"], [row[:2] for row in queue])

    def test_review_required_and_disjoint(self):
        del self.data["reviews"]
        self.cli("wire", "Missing relationship review")
        self.data["reviews"] = [["heat", "storage", "reject", "wrong"]]
        self.cli("wire", "Invalid review")
        self.data["links"] = []
        self.data["reviews"] = [["heat", "storage", "keep", "missing"]]
        self.cli("wire", "No existing link")

    def test_pair_packets_preserve_global_queue(self):
        expected = self.cli("candidates")["queue"]
        for size in (230, 20000):
            raw = subprocess.check_output([sys.executable, "-B", self.script, "candidates",
                                           self.plan, "--packet-chars", str(size)],
                                          cwd=self.wiki, text=True)
            self.assertTrue(all(len(line) <= size for line in raw.splitlines()))
            actual = [[x[0], y[0], why, x[3], y[3]] for line in raw.splitlines()
                      for x, y, why in json.loads(line)]
            self.assertEqual(expected, actual)

    def test_distant_new_pages_and_zero_overlap(self):
        import runpy
        helper = runpy.run_path(str(self.script))
        docs = {}
        plan = dict(mode="joint", sources=[], routes=[], relations=[])
        rows = [("backup", "Verify backup through restoration."),
                ("z-recovery", "Test backup restoration.")]
        rows.extend((f"misc{i}", f"unique{i}") for i in range(120))
        for key, body in rows:
            docs[key] = concept(key, body)
            plan["sources"].append(dict(id=key, inventory=[["p", key, ""]],
                                        units=[[key, "p", key, body, []]],
                                        checks=[[key, "p", key, key, body]]))
            plan["routes"].append([key, key, "page", key])
        queue = helper["candidates"](plan, docs, "ideas")["queue"]
        self.assertEqual([row[:2] for row in queue], [["backup", "z-recovery"]])

    def test_check_rejects_lost_support(self):
        self.cli("wire")
        self.data["links"][0][5] = "Quote absent from the page"
        self.cli("check", "Missing link evidence")

    def test_source_schedule_is_stable_and_joint_is_opt_in(self):
        del self.data["mode"]
        self.cli("catalog", "verify one source")
        self.data = {"inputs": [["z", "1"], ["a", "1"], ["z", "2"], ["z", "1"]]}
        ready = self.cli("schedule")
        self.assertEqual(ready["total"], 2)
        first = self.cli("next")
        self.assertEqual((first["id"], first["parts"]), ("z", ["1", "2"]))
        self.assertEqual(self.cli("schedule"), first)
        self.cli("next", "Source in progress")
        self.data["inputs"].append(["a", ""])
        self.cli("schedule", "Invalid source")
        self.data = {"inputs": [["a", "1"]]}
        self.cli("schedule", "Unfinished schedule", "--restart")
        self.assertEqual(self.cli("resume"), first)
        self.cli("abort", "current --run", "--run", "stale")
        self.assertEqual(self.cli("abort", None, "--run", first["run"])["status"], "idle")

    def test_concurrent_next_and_other_plans_are_blocked(self):
        joint = self.data
        self.data = {"inputs": [["a", "1"], ["b", "1"]]}
        self.cli("schedule")
        children = [subprocess.Popen([sys.executable, "-B", self.script, "next"],
                                     cwd=self.wiki, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    for _ in range(2)]
        results = [child.communicate() for child in children]
        self.assertEqual(sorted(child.returncode for child in children), [0, 1])
        self.assertIn(b"Source in progress", b"".join(err for _, err in results))
        self.data = joint
        self.cli("catalog", "Joint plan blocked")
        self.data = {"sources": [{"id": "b", "parts": ["1"]}]}
        for step in ("catalog", "candidates", "wire", "check", "verify"):
            self.cli(step, "active source")
        self.data = {"sources": [{"id": "a", "parts": ["2"]}]}
        self.cli("catalog", "all scheduled parts")
        self.data["sources"][0]["parts"] = ["1"]
        self.cli("catalog", "active plan path")

    def test_verified_book_is_available_to_next_book(self):
        self.jar.unlink()
        self.heat.unlink()
        schedule = {"inputs": [["alpha", "1"], ["beta", "1"], ["alpha", "2"]]}
        self.data = schedule
        inputs = self.plan
        self.cli("schedule")
        for book, page, facts in [("alpha", "seal", ["Close lid.", "Inspect gasket."]),
                                  ("beta", "weather", ["Rain damages contents."])]:
            active = self.cli("next")
            self.assertEqual(active["id"], book)
            self.plan = Path(active["plan"])
            self.work = self.plan.parent
            for d in ("ideas", "notes"):
                (self.work / d).mkdir()
            source = dict(id=book, parts=active["parts"], inventory=[], units=[], checks=[])
            self.data = dict(concepts="ideas", source_dir="notes", sources=[source],
                             routes=[], relations=[], links=[], reviews=[], mirrors={"related": "related"})
            for i, fact in enumerate(facts):
                uid = book + str(i)
                source["inventory"].append([uid, fact, ""])
                source["units"].append([uid, uid, page, fact, []])
                source["checks"].append([uid, uid, fact, page, fact])
                self.data["routes"].append([uid, page, "enrich" if i else "page", fact])
            self.assertEqual(set(self.cli("catalog")), set() if book == "alpha" else {"seal"})
            (self.work / f"ideas/{page}.md").write_text(
                concept(page, " ".join(facts), f"[[notes/{book}]]"))
            (self.work / f"notes/{book}.md").write_text(
                f"# {book}\n\n## Coverage\n\nAll\n\n## Filed into\n\n[[ideas/{page}]]\n")
            self.assertEqual(self.cli("candidates")["queue"], [])
            if book == "beta":
                self.data["bridges"] = [[page, "absent", "Missing endpoint"]]
                self.cli("candidates", "Invalid synthesis bridge")
                self.data["bridges"] = [[page, "seal", "Protect contents against rain"]]
                self.assertEqual(self.cli("candidates")["queue"][0][:2], ["seal", page])
                self.cli("wire", "Unreviewed")
                self.data["links"] = [[page, "typed", "related", "seal", facts[0],
                                       "Close lid.", "Protect contents against rain"]]
            self.cli("wire")
            self.cli("verify", "differ")
            self.cli("check")
            self.cli("verify", "differ")
            self.cli("next", "Source in progress")
            for d in ("ideas", "notes"):
                shutil.copytree(self.work / d, self.wiki / d, dirs_exist_ok=True)
            draft = self.work / f"ideas/{page}.md"
            live = self.wiki / f"ideas/{page}.md"
            original = draft.read_text()
            for path in (draft, live):
                path.write_text(original + "\n")
            self.cli("verify", "exact drafts")
            for path in (draft, live):
                path.write_text(original)
            self.data["extra"] = "changed"
            self.cli("verify", "exact drafts")
            del self.data["extra"]
            self.cli("next", "Source in progress")
            self.assertTrue(self.cli("resume")["checked"])
            self.cli("verify")
            self.cli("verify", "schedule and next")
        self.assertEqual(self.cli("next")["status"], "complete")
        self.plan, self.data = inputs, schedule
        self.assertEqual(self.cli("schedule")["verified"], 2)
        self.assertEqual(self.cli("schedule", None, "--restart")["verified"], 0)
        seal = (self.wiki / "ideas/seal.md").read_text()
        self.assertIn("Inspect gasket.", seal)
        self.assertIn("[[ideas/weather]]", seal)

class SynthesisTests(unittest.TestCase):
    def test_binding_and_protected_details(self):
        import runpy
        helper = runpy.run_path(str(PAYLOAD / "ingest/ingest.py"))
        base = [["u1", "p1", "sample", "test", ""], ["u2", "p2", "exception", "test", ""]]
        para = "Try 20 samples unless the batch is smaller."
        groups = [["test", para, [0, 1]]]
        checks = helper["bind_explanations"](base, groups)
        item = dict(checks=checks, explanations=groups,
                    preserve=[[1, "limit", ["unless the batch is smaller"]]])
        helper["audit_synthesis"](item)
        self.assertEqual(checks[0][-1], checks[1][-1])
        self.assertEqual(base[0][-1], "")
        item["preserve"].append([0, "sample size", ["200 samples"]])
        with self.assertRaisesRegex(ValueError, "protected"):
            helper["audit_synthesis"](item)
        for bad in [[["test", para, [0]]], [["test", para, [0, 0]]],
                    [["other", para, [0, 1]]], [["test", "", [0, 1]]]]:
            with self.assertRaises(ValueError):
                helper["bind_explanations"](base, bad)

    def test_protected_token_boundaries_and_legacy(self):
        import runpy
        api = runpy.run_path(str(PAYLOAD / "ingest/ingest.py"))
        match = api["contains_literal"]
        for bad in ("20 samples", "12 samples", "2.5", "0.2", "2,000", "-2", "−2"):
            self.assertFalse(match(bad, "2"), bad)
        self.assertFalse(match("maxCountExtra", "maxCount"))
        self.assertTrue(match("The limit is 2.", "2"))
        self.assertTrue(match("Change: −2.5%.", "−2.5%"))
        self.assertTrue(match("GLM-5.1", "5.1"))
        self.assertTrue(match("4.9,5.7,7.6", "5.7"))
        api["audit_synthesis"]({"checks": []})
        with self.assertRaisesRegex(ValueError, "require explanations"):
            api["audit_synthesis"]({"checks": [], "preserve": [[0, "number", ["2"]]]})
