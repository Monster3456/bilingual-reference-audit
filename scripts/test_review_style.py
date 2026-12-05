"""Check the two generic audit routes without a school or journal template."""

from datetime import date
import json
from pathlib import Path
import subprocess
import sys
import unittest

from evidence_ledger import validate_row
from reference_review import DATA, TEMPLATE


ROOT = Path(__file__).resolve().parents[1]
ENTRYPOINTS = (
    ("manuscript_refs.py", "scripts/fixtures/manual/handwritten.tex", "--count", "3"),
    ("reference_review.py", "--bib", "examples/ieee-hit/common.bib"),
)


def run_cli(entry, action, *opts):
    script, *args = entry
    return subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / script), action, *args, *opts],
                          cwd=ROOT, capture_output=True, encoding="utf-8")


def audit_data(html):
    match = DATA.search(html)
    if match is None:
        raise AssertionError("Missing audit-data")
    return json.loads(html[match.end(1):match.start(2)])


class AuditStyleProfiles(unittest.TestCase):
    def test_both_profiles_reach_plan_and_report_without_a_template(self):
        for entry in ENTRYPOINTS:
            keys = set()
            for profile, label in (("zh-thesis", "GB/T 7714—2025"), ("en-paper", "IEEE")):
                with self.subTest(script=entry[0], profile=profile):
                    opts = ("--profile", profile)
                    plan = run_cli(entry, "plan", *opts)
                    report = run_cli(entry, "report", *opts)
                    self.assertEqual(plan.returncode, 0, plan.stderr)
                    self.assertEqual(report.returncode, 0, report.stderr)
                    d = json.loads(plan.stdout)
                    result = audit_data(report.stdout)
                    self.assertIn(label, d["style"])
                    self.assertIn("通用核查", d["style"])
                    self.assertEqual(d["style"], result["standard"])
                    self.assertFalse(result["example"])
                    self.assertTrue(result["rows"])
                    self.assertTrue(all(r["facts"] == "待证" for r in result["rows"]))
                    keys.add(d["style_key"])
            self.assertEqual(len(keys), 2)

    def test_explicit_style_and_unknown_style_remain_supported(self):
        for entry in ENTRYPOINTS:
            with self.subTest(script=entry[0]):
                explicit = run_cli(entry, "plan", "--style", "APA 7")
                self.assertEqual(explicit.returncode, 0, explicit.stderr)
                self.assertEqual(json.loads(explicit.stdout)["style"], "APA 7")
                unknown = run_cli(entry, "plan")
                self.assertEqual(unknown.returncode, 0, unknown.stderr)
                self.assertIn(json.loads(unknown.stdout)["style"], ("样式未指定", "未指定样式"))
                conflict = run_cli(entry, "plan", "--profile", "zh-thesis", "--style", "APA 7")
                self.assertEqual(conflict.returncode, 2)

    def test_demo_separates_format_problem_and_wrong_doi(self):
        demo = audit_data(TEMPLATE.read_text(encoding="utf-8"))
        self.assertTrue(demo["example"])
        self.assertEqual(demo["expected"], len(demo["rows"]))
        rows = {r["number"]: r for r in demo["rows"]}
        self.assertEqual((rows["1"]["facts"], rows["1"]["style"]), ("已核验·DOI", "符合"))
        self.assertEqual((rows["2"]["facts"], rows["2"]["style"]), ("已核验·非DOI", "须改"))
        self.assertEqual(rows["3"]["facts"], "冲突")
        self.assertTrue(all(r["input_text"] and r["sources"] and "outputs" not in r for r in rows.values()))

    def test_style_source_cannot_verify_work(self):
        date_checked = date(2026, 12, 5)
        row = {"id": "paper", "fingerprint": "entry", "blockers": [], "fields": {}}
        decision = {
            "id": "paper", "fingerprint": "entry", "style_key": "style", "checked_on": date_checked.isoformat(),
            "facts": "已核验·非DOI", "style": "符合", "identity": "a work", "checks": [],
            "sources": [{"kind": "格式依据", "label": "Guide", "where": "Ch. 7", "url": ""}],
        }
        with self.assertRaisesRegex(ValueError, "已读正式来源"):
            validate_row(decision, row, "style", True, date_checked)
