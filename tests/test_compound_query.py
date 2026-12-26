import runpy
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins/wiki-scaffold/skills/templates/skills"
query = runpy.run_path(str(SKILLS / "query/search.py"))
companions = runpy.run_path(str(SKILLS / "ingest/companions.py"))["companions"]
evaluate = runpy.run_path(str(SKILLS / "evaluate/evaluate.py"))
blocks = {"a@1": "Definition\nsplit_text accepts a length",
          "b@1": "Example\nUse split_text(10) in this example",
          "c@2": "Isolation\nThe example calls split_text(20)",
          "d@1": "Rates\nThe model estimates cost",
          "e@1": "Rates\nThe model reported lower cost",
          "f@1": "Rules\nRecords must retain dates",
          "g@1": "Exception\nRecords without dates require review"}


class CompoundTests(unittest.TestCase):
    def test_proposals(self):
        links = companions(blocks, {k: ["two" if k == "c@2" else "one"] for k in blocks})
        self.assertEqual(links["a@1"][0]["target"], "b@1")
        self.assertNotIn("c@2", links)
        self.assertIn("method/measurement", links["d@1"][0]["roles"])
        self.assertIn("rule/exception", links["f@1"][0]["roles"])
        with self.assertRaises(ValueError):
            companions(blocks, {"bad": ["source"]})

    def test_separate_pages_and_pool(self):
        index = query["Search"](blocks)
        result = index.candidates("dates", ["length", "rates"], ["g@1"], {"a@1": ["b@1"]}, 100)
        self.assertEqual(result["pages"][0][0], "a")
        self.assertIn("d", result["pages"][1])
        self.assertIn("b@1", result["pool"])
        self.assertEqual(len(result["pool"]), len(set(result["pool"])))
        self.assertLessEqual(index.candidates("dates", ["example"], [], limit=6)["words"], 6)

    def test_budget_and_gaps(self):
        assemble = query["assemble"]
        group = [["a@1"], ""]
        packet = assemble(blocks, list(blocks), [group, group, [[], "missing"], [["b@1", "c@2"], ""]], 6)
        self.assertEqual(packet["words"], 6)
        self.assertEqual(list(packet["packet"]), ["a@1"])
        self.assertEqual([g[0] for g in packet["gaps"]], [2, 3])
        for bad in [[[], ""], [["x"], ""], [["a@1", "a@1"], ""]]:
            with self.assertRaises(ValueError):
                assemble(blocks, list(blocks), [bad], 90)

    def test_diagnostic_scores(self):
        dims = dict(basis="reviewer", accuracy="consistent", coverage="full", attribution="clear")
        g = dict(score=0, reason="Stricter rubric", dimensions=dims)
        row = dict(answer="answer", retrieved={"a": "test"}, grades=[g])
        bundle = dict(cases={"id": dict(question="Why?", criteria=["criterion"])},
                      runs={"new": dict(cases={"id": row})})
        run = evaluate["summarize"](bundle)["runs"]["new"]
        self.assertEqual(run["points"], 0)
        self.assertEqual(run["counts"]["review"], 1)
        self.assertEqual(run["diagnostics"]["basis=reviewer"], 1)
        dims["basis"] = "invented"
        with self.assertRaises(ValueError):
            evaluate["summarize"](bundle)

    def test_f_requires_explicit_cli_opt_in(self):
        import json
        import subprocess
        import sys
        import tempfile
        script = SKILLS / "ingest/companions.py"
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "input.json"
            path.write_text(json.dumps(dict(blocks=blocks, sources={k:["book"] for k in blocks})))
            disabled = subprocess.run([sys.executable, script, path], text=True, capture_output=True)
            self.assertNotEqual(disabled.returncode, 0)
            self.assertIn("--experimental-f", disabled.stderr)
            self.assertEqual(disabled.stdout, "")
            enabled = subprocess.check_output([sys.executable, script, "--experimental-f", path])
            self.assertIn("a@1", json.loads(enabled))
        self.assertEqual(query["Search"](blocks).candidates("dates", ["rates"], [])["linked"], [])
