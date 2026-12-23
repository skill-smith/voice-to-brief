"""Run: python -m unittest evals/test_brief_check.py (from the skill folder). No network, no model.

Every reference brief in cases.jsonl must pass. Each mutation below breaks one rule on purpose
and must fail with the named finding, so a check that passes everything is caught too.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "brief_check.py")
CASES = [json.loads(l) for l in open(os.path.join(HERE, "cases.jsonl"), encoding="utf-8")]
BY_ID = {c["id"]: c for c in CASES}

# (case id, broken brief, finding type that must appear)
MUTATIONS = [
    ("storyboard-correction", "Preview one frame from the existing storyboard. Change the cup. Keep the walking sequence.", "correction_dropped"),
    ("storyboard-correction", "Preview one frame from the existing storyboard. Replace only the bowl beneath the cup.", "protected_missing"),
    ("typed-number-correction", "In auth.py, fix the bug that logs users out after 5 minutes. Do not change the session table.", "superseded_used"),
    ("typed-number-correction", "In auth.py, fix the bug that logs users out after 5 minutes. Do not change the session table.", "missing"),
    ("typed-number-correction", "In auth.py, fix the bug that logs users out after 15 minutes.", "protected_missing"),
    ("typed-number-correction", "Fix the bug that logs users out after 15 minutes. Do not change the session table.", "missing"),
    ("this-from-selection", "Make the selected heading bold and move it above the $35 price.", "invented"),
    ("email-day-correction", "Write a short email to Priya saying the demo is on Friday at 4pm.", "invented"),
    ("rename-identifiers", "Rename getUserData to fetchUserData everywhere except the tests folder.", "missing"),
    ("ordered-steps-stop", "Back up the database, then run migration 0043.", "invented"),
    ("scratch-that-recipient", "Post it to #general and mention @maya.", "superseded_used"),
]


def run(said, brief, context=""):
    with tempfile.TemporaryDirectory() as d:
        paths = {}
        for name, text in (("said", said), ("brief", brief), ("context", context)):
            paths[name] = os.path.join(d, name + ".txt")
            with open(paths[name], "w", encoding="utf-8") as f:
                f.write(text)
        args = [sys.executable, "-I", SCRIPT, "--said", paths["said"], "--brief", paths["brief"]]
        if context:
            args += ["--context", paths["context"]]
        p = subprocess.run(args, capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)


class ReferenceBriefsPass(unittest.TestCase):
    def test_each_reference_brief_passes(self):
        for c in CASES:
            with self.subTest(case=c["id"]):
                code, out = run(c["said"], c["brief"], c["context"])
                self.assertEqual(out["failures"], [], out)
                self.assertEqual(code, 0)


class MutationsFail(unittest.TestCase):
    def test_each_mutation_is_caught(self):
        for cid, brief, kind in MUTATIONS:
            c = BY_ID[cid]
            with self.subTest(case=cid, expect=kind):
                code, out = run(c["said"], brief, c["context"])
                self.assertEqual(code, 10, out)
                self.assertIn(kind, {f["type"] for f in out["failures"]}, out)


class Usage(unittest.TestCase):
    def test_empty_brief_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            s = os.path.join(d, "s.txt")
            b = os.path.join(d, "b.txt")
            with open(s, "w") as f:
                f.write("do the thing")
            with open(b, "w") as f:
                f.write("  ")
            p = subprocess.run([sys.executable, "-I", SCRIPT, "--said", s, "--brief", b], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)


if __name__ == "__main__":
    unittest.main()
