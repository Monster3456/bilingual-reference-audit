"""Check the two generic audit routes without a school or journal template."""

from datetime import date
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import unittest

from evidence_ledger import record, reconcile, saved, validate_row
from manuscript_refs import plan as manuscript_plan, report_payload
from project_input import load_project
from reference_review import DATA, TEMPLATE
from review_style import PROFILES, format_review_gap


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
        self.assertIn("[J/OL]", rows["1"]["input_text"])
        self.assertIn("010301", rows["1"]["input_text"])
        self.assertTrue(all(r["input_text"] and r["sources"] and "outputs" not in r for r in rows.values()))
        self.assertFalse(any(format_review_gap(r, demo["standard"]) for r in rows.values()))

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

    def test_generic_profiles_require_clause_and_actual_rendered_entry(self):
        today = date(2026, 12, 5)
        for profile in PROFILES.values():
            with self.subTest(profile=profile):
                p = manuscript_plan(ROOT / ENTRYPOINTS[0][1], profile, 3, "auto")
                row = p["rows"][2]
                decision = {
                    "id": row["id"], "fingerprint": row["fingerprint"],
                    "style_key": p["style_key"], "checked_on": today.isoformat(),
                    "facts": "已核验·非DOI", "style": "符合", "identity": "Conference version", "checks": [],
                    "sources": [{"kind": "正式来源", "label": "Synthetic work source", "where": "Title and authors"}],
                    "verified_record": {"type": "inproceedings", "fields": {
                        "author": "Joshua Achiam and David Held and Aviv Tamar and Pieter Abbeel",
                        "title": "Constrained Policy Optimization", "booktitle": "ICML", "year": "2017",
                    }},
                }
                with self.assertRaisesRegex(ValueError, "格式依据与条款"):
                    report_payload(p, {"example": False, "rows": [decision]}, today)
                decision["sources"].append({"kind": "格式依据", "label": "Synthetic guide", "where": "Ch. 7"})
                decision["style_review"] = {"medium": "source", "where": "Fixture, raw source only"}
                with self.assertRaisesRegex(ValueError, "未看到成稿"):
                    report_payload(p, {"example": False, "rows": [decision]}, today)
                decision["style_review"] = {"medium": "pdf", "where": "Synthetic rendered fixture, p. 9, [3]"}
                actual = report_payload(p, {"example": False, "rows": [decision]}, today)["rows"][2]
                self.assertEqual(actual["style"], "符合")
                self.assertEqual(actual["style_review"], decision["style_review"])
                decision["checks"] = [{"group": "样式", "field": "定位形式", "input": "旧写法",
                                       "evidence": "按规则改", "action": "修订格式"}]
                with self.assertRaisesRegex(ValueError, "不能同时标格式符合"):
                    report_payload(p, {"example": False, "rows": [decision]}, today)
                decision["style"] = "须改"
                actual = report_payload(p, {"example": False, "rows": [decision]}, today)["rows"][2]
                self.assertEqual((actual["facts"], actual["style"]), ("已核验·非DOI", "须改"))

    def test_old_profile_verdict_loses_style_not_verified_metadata(self):
        p = load_project(bib=ROOT / "examples/ieee-hit/common.bib", style=PROFILES["en-paper"])
        row = next(r for r in p["rows"] if r["key"] == "achiam2017constrained")
        today = date(2026, 12, 5)
        decision = {
            "id": row["id"], "fingerprint": row["fingerprint"], "style_key": p["style_key"],
            "checked_on": today.isoformat(), "facts": "已核验·非DOI", "style": "未审",
            "identity": "Synthetic test, conference version", "checks": [],
            "sources": [{"kind": "正式来源", "label": "Fixture", "where": "Fixture page"}],
            "verified_record": {"type": row["kind"], "fields": row["fields"]},
        }
        with sqlite3.connect(":memory:") as db:
            self.addCleanup(db.close)
            record(db, p, {"example": False, "rows": [decision]}, today)
            old = saved(db, p)
            old[row["id"]].update(style="符合")
            _, current, reason = next(item for item in reconcile(p, old, today) if item[0]["id"] == row["id"])
            self.assertEqual((current["facts"], current["style"], reason), ("已核验·非DOI", "未审", "样式待确认"))
            self.assertEqual(current["verified_record"], old[row["id"]]["verified_record"])
