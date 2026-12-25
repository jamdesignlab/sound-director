"""Checks for the public recount, without network access or generation."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
sys.path.insert(0, str(EVIDENCE))
import score


class EvidenceTests(unittest.TestCase):
    def test_one_detection_cannot_match_two_marks(self):
        c = score.counts([0.01, 0.05], [0.03], 0.05)
        self.assertEqual((c["tp"], c["fp"], c["fn"]), (1, 0, 1))
        self.assertEqual(score.metrics(c), (1, 0.5, 2/3))
        self.assertEqual(score.counts([0], [0.05], 0.05)["tp"], 0)
        self.assertEqual(score.counts([0], [0.05], 0.05, True)["tp"], 1)
        self.assertEqual(score.metrics(score.counts([], [], 0.05)), (0, 0, 0))

    def test_sources_bind_to_timing_table(self):
        data = json.loads((EVIDENCE / "timing.json").read_text())
        manifest = json.loads((EVIDENCE / "sources/manifest.json").read_text())
        self.assertEqual(len(data), len(manifest))
        self.assertEqual(set(manifest), {r["source"] for r in data})
        for r in data:
            item = manifest[r["source"]]
            self.assertEqual(r["targets"], item["targets"])
            source = EVIDENCE / "sources" / (r["source"] + ".flac")
            self.assertEqual(source.resolve().parent, EVIDENCE / "sources")
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), item["file_sha256"])
            for detector in ("primary", "flux"):
                self.assertEqual(set(r[detector]), set(score.ARMS))

    def test_nondecisions_and_majorities(self):
        for votes, result in [
            ([2, 2, 0, 0], "split"), ([0, 0, 4, 0], "tie"), ([0, 0, 0, 4], "missing"),
            ([1, 0, 0, 2], "missing"), ([2, 0, 0, 1], "skill"), ([1, 3, 0, 0], "standard"),
        ]:
            self.assertEqual(score.majority(dict(zip(score.DECISIONS, votes))), result)
        self.assertEqual(score.sign_p(0, 0), "n/a")
        self.assertEqual(score.sign_p(10, 2), "0.0386")
        self.assertEqual(score.sign_p(2, 10), score.sign_p(10, 2))

    def test_complete_blind_comparisons(self):
        with (EVIDENCE / "listening.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        groups = {}
        for row in rows:
            key = row["study"], row["film"], row["question"]
            self.assertIn(row["question"], ("taste", "fit"))
            self.assertIn(sum(int(row[k]) for k in score.DECISIONS), (3, 4))
            groups.setdefault(key, []).append(int(row["attempt"]))
        self.assertTrue(groups)
        for (study, film, q), attempts in groups.items():
            self.assertEqual(sorted(attempts), [1, 2, 3])
            self.assertIn((study, film, "taste" if q == "fit" else "fit"), groups)
