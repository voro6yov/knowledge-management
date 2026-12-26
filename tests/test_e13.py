"""Regression tests for the public query helper and synthesis boundary."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

QUERY = Path(__file__).resolve().parents[1] / "plugins/wiki-scaffold/skills/templates/skills/query"
SCRIPT = QUERY / "search.py"
api = runpy.run_path(str(SCRIPT))
BLOCKS = {"a@1": "Price\nOne ticket costs 3 euros.",
          "b@1": "Access\nChildren travel free.",
          "c@1": "Route\nThe train runs daily."}


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.spec = dict(question="Compare ticket costs for adults and children.",
                         needs=["price of ticket", "children travel private_alias"],
                         blocks=BLOCKS, baseline=["c@1", "a@1"], budget=12)
        self.rows = [[["a@1"], "private_gap"], [["b@1"], ""]]

    def test_cli_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "packet.json"

            def step(name, spec):
                path.write_text(json.dumps(spec))
                return json.loads(subprocess.check_output([sys.executable, SCRIPT, name, path]))

            prepared = step("prepare", self.spec)
            self.assertEqual(set(prepared["pool"]), set(BLOCKS))
            result = step("handoff", dict(prepared, reviews=self.rows))
            self.assertEqual(result, {"question": self.spec["question"],
                                      "evidence": {key: BLOCKS[key] for key in ("a@1", "b@1")}})

    def test_budget_and_review_integrity(self):
        prepared = api["prepare"](**self.spec)
        for bad in (self.rows[:1], [self.rows[0], [[], ""]], [self.rows[0], [["missing"], ""]]):
            with self.assertRaises(ValueError):
                api["handoff"](**prepared, reviews=bad)
        prepared["budget"] = 7
        result = api["handoff"](**prepared, reviews=self.rows)
        self.assertEqual(list(result["evidence"]), ["a@1"])

    def test_defaults(self):
        del self.spec["baseline"], self.spec["budget"]
        prepared = api["prepare"](**self.spec)
        self.assertEqual(prepared["budget"], 2400)
        self.assertIn("b@1", prepared["baseline"])
        prepared = api["prepare"](**self.spec, limit=5)
        self.assertLessEqual(sum(1 + len(s.split()) for s in prepared["blocks"].values()), 5)
        with self.assertRaises(ValueError):
            api["prepare"](**dict(self.spec, needs=["only one"]))

    def test_no_evidence(self):
        prepared = api["prepare"](**dict(self.spec, baseline=[], blocks={}))
        result = api["handoff"](**prepared, reviews=[[[], "price missing"], [[], "fare missing"]])
        self.assertEqual(result["evidence"], {})
