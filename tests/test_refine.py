"""The query helper accounts for final context, including passage IDs."""
from pathlib import Path
import runpy
import unittest

helper = Path(__file__).resolve().parents[1]/"plugins/wiki-scaffold/skills/templates/skills/query/refine.py"
refine = runpy.run_path(str(helper))["refine"]


class RefinementTests(unittest.TestCase):
    def test_budget_and_protection(self):
        base = {"a": "only support", "b":"less useful", "c":"other data"}
        pool = {"x":"condition", "y":"example"}
        args = base, pool, 10, ["a"]
        swap = dict(gap="condition", add=["x"], drop=["b"])
        result = refine(*args, [swap])
        self.assertEqual(result["words"], 8)
        self.assertEqual(result["displaced"], ["b"])
        self.assertEqual(list(result["packet"]), ["a","c","x"])
        self.assertEqual(refine(*args, [])["packet"], base)
        for change in (dict(drop=["a"]), dict(add=["x","y"]), dict(drop=[]),
                       dict(add=["missing"]), dict(drop=["b","b"]), dict(gap="")):
            with self.assertRaises(ValueError):
                refine(*args, [{**swap, **change}])
        with self.assertRaises(ValueError):
            refine(*args, [swap,swap])
