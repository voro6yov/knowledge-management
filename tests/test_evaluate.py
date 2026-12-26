"""Offline evaluation must distinguish loss, uncertainty and judge decisions."""
import copy
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]/"plugins/wiki-scaffold/skills/templates/skills/evaluate"
HELPER = SKILL/"evaluate.py"
api = runpy.run_path(str(HELPER))
summarize = api["summarize"]


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SKILL/"contract.md").read_text().split("```json\n")[1].split("```")[0])
        self.case = self.data["runs"]["base"]["cases"]["T1"]
        self.grade = self.case["grades"][0]
        self.steps = self.grade["trace"]

    def detail(self):
        return summarize(self.data)["runs"]["base"]["details"]["T1"][0]

    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"example.json"
            p.write_text(json.dumps(self.data))
            cmd = [sys.executable, "-B", HELPER, p]
            report = json.loads(subprocess.check_output(cmd))
            self.assertEqual(report["runs"]["base"]["counts"]["retrieval"], 1)
            self.assertIn("Missed winter", subprocess.check_output(cmd+["--markdown"], text=True))
            self.assertEqual(list(p.parent.iterdir()), [p])

    def test_first_loss_only(self):
        for stage, expected in [("wiki", "ingest"), ("raw", "source")]:
            self.steps[stage] = dict(state="no", reason="checked scope")
            self.assertEqual(self.detail()["first_loss"], expected)
        self.steps.pop("raw")
        self.assertEqual(self.detail()["first_loss"], "unknown")
        del self.grade["trace"]
        self.assertEqual(self.detail()["first_loss"], "unchecked")

    def test_rescue_keeps_score(self):
        self.steps["answer"] = dict(state="yes", ref="answer", quote="Every day.")
        self.grade["score"] = 1
        r = self.detail()
        self.assertEqual(r["score"], 1)
        self.assertTrue(r["rescued"] and r["review"])
        self.assertEqual(r["first_loss"], "retrieval")

    def test_missing_judge_and_generation(self):
        self.steps["retrieved"] = dict(state="yes", ref="summary", quote="Check seasonal")
        self.assertEqual(self.detail()["first_loss"], "generation")
        self.grade["score"] = None
        r = summarize(self.data)["runs"]["base"]
        self.assertEqual((r["judged"], r["total"]), (0, 1))

    def test_quote_must_be_in_its_stage(self):
        self.steps["wiki"]["quote"] = "Every day."
        with self.assertRaisesRegex(ValueError, "Quote absent"):
            summarize(self.data)

    def test_mismatched_suites(self):
        self.data["runs"]["other"] = copy.deepcopy(self.data["runs"]["base"])
        self.grade["score"] = 1
        self.assertEqual(len(summarize(self.data)["disagreements"]), 1)
        self.case["grades"].clear()
        with self.assertRaisesRegex(ValueError, "Grade count"):
            summarize(self.data)
        del self.data["runs"]["base"]["cases"]["T1"]
        with self.assertRaisesRegex(ValueError, "Case mismatch"):
            summarize(self.data)

    def test_no_duplicate_ids_or_invalid_scores(self):
        with self.assertRaisesRegex(ValueError, "Duplicate key"):
            json.loads('{"x": 1, "x": 2}', object_pairs_hook=api["unique"])
        self.grade["score"] = True
        with self.assertRaisesRegex(ValueError, "Invalid judge"):
            summarize(self.data)

    def test_citation_membership_does_not_replace_judging(self):
        self.case["citations"] = ["summary", "missing", "summary"]
        r = summarize(self.data)["runs"]["base"]
        self.assertEqual(r["citations"]["T1"], {"total": 3, "unresolved": ["missing"]})
        self.assertEqual(r["points"], 0)

class LocationTests(unittest.TestCase):
    def test_nearest_complete_alternative(self):
        docs = dict(wiki={"a":"seen", "b":"near", "c":"far", "d":"other"},
                    retrieved={"a":"seen"})
        grade = dict(evidence_sets=[["a","b","c"],["d"]],
                     positions={"a":["p","one",2],"b":["p","two",4],
                                "c":["p","one",8],"d":["q","one",1]})
        location = api["evidence_location"]
        self.assertEqual(location(grade,docs,"unknown"), "same_section")
        grade["positions"]["c"][1] = "two"
        self.assertEqual(location(grade,docs,"unknown"), "same_page")
        grade["evidence_sets"] = [["d"]]
        self.assertEqual(location(grade,docs,"unknown"), "other_page")
        grade["evidence_sets"].append(["a","b"])
        self.assertEqual(location(grade,docs,"unknown"), "nearby")
        docs["retrieved"]["b"] = "near"
        self.assertEqual(location(grade,docs,"unknown"), "present")
        del grade["positions"]["b"]
        docs["retrieved"]["b"] = "truncated"
        self.assertEqual(location(grade,docs,"unknown"), "unknown")
        with self.assertRaises(ValueError):
            location(dict(evidence_sets=[["absent"]]),docs,"unknown")

    def test_literal_repeat_is_reviewed_without_rescoring(self):
        data = json.loads((SKILL/"contract.md").read_text().split("```json\n")[1].split("```")[0])
        grade = data["runs"]["base"]["cases"]["T1"]["grades"][0]
        grade["unit_text"] = grade["trace"]["wiki"]["quote"]
        row = summarize(data)["runs"]["base"]["details"]["T1"][0]
        self.assertTrue(row["verbatim_unit"] and row["review"])
        self.assertEqual(row["score"], 0)
        report = api["markdown"](summarize(data))
        self.assertIn("Wiki quote repeats", report)

    def test_no_retrieval_has_no_distance(self):
        grade = dict(evidence_sets=[["a"]], positions={"a": ["p", "one", 1]})
        docs = dict(wiki={"a": "known"}, retrieved={})
        self.assertEqual(api["evidence_location"](grade, docs, "retrieval"), "unknown")
        for loss, expected in [("source", "source_gap"), ("ingest", "source_only")]:
            self.assertEqual(api["evidence_location"]({}, docs, loss), expected)
