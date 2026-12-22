"""Run: python -m unittest discover -s paper/Skills/review-response/scripts"""
import contextlib
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import review_triage as T  # noqa: E402

REPORT = """# Reviewer 1
### R1-M1 [statistics]
**Severity** Major
**Blocking** Yes
**Concern** The split is
not described.
**Why it matters** x

**R1-m1 [clarity]**

**Severity** Minor
**Issue** Typo.
Roll-up: R1-M1 is blocking.
"""
OK = dict(issue="I1", title="Split", core_effect="core", validity="correct", disclosed_at="", headline_ok="", improves="yes", decision="new_analysis", evidence="code", action="rerun")


class Triage(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.run_dir = Path(t.name); (self.run_dir / "reports").mkdir()
        self.report = self.run_dir / "reports/reviewer1.md"; self.report.write_text(REPORT, encoding="utf-8")
        o = contextlib.redirect_stdout(io.StringIO()); o.__enter__(); self.addCleanup(o.__exit__, None, None, None)

    def fill(self, issue_of=("I1", "I1"), **change):
        d = self.run_dir / "triage"; con = T.read(d / "concerns.csv")
        for c, i in zip(con, issue_of):
            c["issue"] = i
        for name, cols, rows in (("concerns.csv", T.CONCERN, con), ("issues.csv", T.ISSUE, [{**OK, **change}])):
            with open(d / name, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
        return T.problems(self.run_dir)[0]

    def test_extract(self):
        a, b = T.extract(REPORT)
        self.assertEqual((a["id"], a["blocking"], a["concern"]), ("R1-M1", "yes", "The split is not described."))
        self.assertEqual((b["id"], b["severity"], b["blocking"]), ("R1-m1", "minor", "no"))

    def test_valid_and_missing(self):
        T.init(self.run_dir); self.assertEqual(self.fill(), []); self.assertEqual(T.check(self.run_dir), 0); T.summary(self.run_dir)
        self.assertIn("R1-M1*", (self.run_dir / "triage/summary.md").read_text(encoding="utf-8")); self.assertTrue(self.fill(issue_of=("I1", "")))

    def test_rules(self):
        T.init(self.run_dir)
        for bad in (dict(decision="rebut"), dict(decision="decline"), dict(decision="open"), dict(validity="unverified"), dict(evidence=""), dict(action=""), dict(decision="x"),
                    dict(core_effect="side", decision="disclose", headline_ok="yes"), dict(core_effect="side", decision="disclose", disclosed_at="Sec. 3", headline_ok="no")):
            self.assertTrue(self.fill(**bad), bad)
        for good in (dict(validity="incorrect", decision="rebut"), dict(core_effect="side", decision="disclose", disclosed_at="Sec. 3", headline_ok="yes")):
            self.assertEqual(self.fill(**good), [], good)

    def test_no_overwrite_and_bad_reports(self):
        T.init(self.run_dir); self.assertRaises(SystemExit, T.init, self.run_dir)
        (self.run_dir / "reports/reviewer2.md").write_text("", encoding="utf-8"); self.assertRaises(SystemExit, T.reports, self.run_dir)
        (self.run_dir / "reports/reviewer2.md").write_text(REPORT, encoding="utf-8"); self.assertRaises(SystemExit, T.reports, self.run_dir)

    def test_followup(self):
        T.init(self.run_dir); self.fill(); new = self.run_dir / "next"; (new / "reports").mkdir(parents=True); (new / "reports/r.md").write_text(REPORT.replace("R1-", "R2-"), encoding="utf-8")
        go = lambda: T.followup(new, self.run_dir); path = new / "triage/followup.csv"

        def status(**change):
            rows = [{**r, **change} for r in T.read(path)]
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, T.FOLLOW); w.writeheader(); w.writerows(rows)
            return go()
        self.assertEqual(go(), 0); self.assertEqual(go(), 1)                                            # created, then status missing
        self.assertEqual(status(status="partly", location="Sec. 3", comment="no seed", raised_again_by="R2-M1"), 0)
        text = (new / "triage/followup.md").read_text(encoding="utf-8"); self.assertIn("(1 of 2)", text); self.assertIn("- R2-m1 (minor)", text)
        for bad in (dict(status="done"), dict(location=""), dict(comment=""), dict(raised_again_by="R9-M9"), dict(status="rebuttal_accepted")):
            keep = T.read(path)[0]; self.assertEqual(status(**bad), 1, bad); status(**{k: keep[k] for k in bad})


if __name__ == "__main__":
    unittest.main()
