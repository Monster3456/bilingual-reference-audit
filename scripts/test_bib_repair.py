"""Offline end-to-end preview regressions; no manuscript or bibliography writes."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
import hashlib
from io import StringIO
import json
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch

from bib_input import BibReader
from bib_repair import apply_in_memory, plan_fields, read_preview
from evidence_ledger import record, reconcile, saved
from project_input import load_project
import reference_review


FIXTURE = Path(__file__).parent/"fixtures"/"repair"/"preview.bib"
TODAY = date(2026,12,4)
FORMAL = {"kind":"正式来源","label":"Synthetic formal fixture","url":"https://example.invalid/pub","where":"Synthetic page 1"}


class RepairPreviewTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.p = load_project(bib=FIXTURE)
        self.rows = {r["key"]:r for r in self.p["rows"]}

    def d(self, key, values, *, fact="须更正"):
        row = self.rows[key]
        f = row["fields"] | values
        sources = [FORMAL]
        if f.get("doi"):
            sources.append({"kind":"注册记录","label":"Synthetic registry",
                            "url":"https://api.crossref.org/works/"+f["doi"],"where":"Synthetic exact DOI"})
        return {"id":key,"facts":fact,"style":"未审","doi":f.get("doi"),"identity":"Synthetic same version",
                "fingerprint":row["fingerprint"],"bib_sha256":row["bib_sha256"],"style_key":self.p["style_key"],
                "checked_on":TODAY.isoformat(),"sources":sources,
                "verified_record":{"type":row["kind"],"fields":f},"fix_fields":list(values),
                "checks":[{"group":"署名" if k=="author" else "书目信息","field":k,
                           "input":row["fields"].get(k,""),"evidence":v,"action":"Use verified literal."}
                          for k,v in values.items()]}

    def store(self, *decisions):
        return record(self.db,self.p,{"example":False,"rows":list(decisions)},TODAY)

    def preview(self, p=None, day=TODAY):
        p = p or self.p
        prior = saved(self.db,p)
        return read_preview(reconcile(p,prior,day),prior)

    def test_verified_subset_keeps_order_comments_and_macros(self):
        before = FIXTURE.read_bytes()
        self.store(self.d("fix-pages",{"pages":"15--20","year":"2024"}),
                   self.d("keep-key",{"doi":"10.999999/fixture.right"}),
                   self.d("blocked",{"doi":"10.999999/fixture.right"}))
        out = self.preview()
        self.assertFalse(out["written"])
        self.assertEqual(len(out["files"]),1)
        patch_file = out["files"][0]
        self.assertEqual([(v["key"],v["field"]) for v in patch_file["changes"]],
                         [("fix-pages","pages"),("fix-pages","year"),("keep-key","doi")])
        self.assertIn("+  pages = {15--20}, % Keep the original inline comment.",patch_file["diff"])
        self.assertIn("+  year = 2024,",patch_file["diff"])
        self.assertIn("不自动换 DOI",out["skipped"][0]["reason"])
        self.assertEqual(FIXTURE.read_bytes(),before)
        self.assertEqual(patch_file["before_sha256"],hashlib.sha256(before).hexdigest())
        edited = before.replace(b"15--19",b"15--20").replace(b"2023",b"2024",1)
        nl = b"\r\n" if b"\r\n" in before else b"\n"
        edited = edited.replace(b"@article{keep-key,",b"@article{keep-key,"+nl+b"  doi = {10.999999/fixture.right},")
        self.assertEqual(patch_file["after_sha256"],hashlib.sha256(edited).hexdigest())

    def test_only_explicit_and_fresh_approval(self):
        dec = self.d("fix-pages",{"pages":"15--20"})
        old_dec = {k:v for k,v in dec.items() if k!="fix_fields"}
        self.store(old_dec)
        self.assertFalse(self.preview()["files"])
        self.assertIn("未明确批准",self.preview()["skipped"][0]["reason"])
        self.store(dec)
        self.assertFalse(self.preview(day=TODAY+timedelta(days=30))["files"])

    def test_comment_only_change_blocks_repair_but_not_bibliographic_evidence(self):
        self.store(self.d("fix-pages",{"pages":"15--20"}))
        raw = FIXTURE.read_bytes()
        edit = raw.replace(b"Keep this comment.",b"Changed comment.")
        real = Path.read_bytes
        def read_bytes(p):
            return edit if p.resolve()==FIXTURE.resolve() else real(p)
        with patch.object(Path,"read_bytes",read_bytes):
            updated = load_project(bib=FIXTURE)
            self.assertEqual(updated["rows"][0]["fingerprint"],self.p["rows"][0]["fingerprint"])
            newest = self.preview(updated)
            self.assertFalse(newest["files"])
            self.assertIn(".bib 快照",newest["skipped"][0]["reason"])

    def test_stale_at_record_time_or_mismatched_old_value_fails(self):
        dec = self.d("fix-pages",{"pages":"15--20"})
        with self.assertRaisesRegex(ValueError,"bib_sha256"):
            self.store(dec | {"bib_sha256":"wrong"})
        with self.assertRaisesRegex(ValueError,"旧值"):
            self.store(dec | {"checks":[dec["checks"][0] | {"input":"wrong"}]})

    def test_disputed_versions_never_emit_preview(self):
        dec = self.d("fix-pages",{"pages":"15--20"})
        self.store(dec | {"checks":dec["checks"]+[{"group":"版本","field":"entry version",
                   "input":"early", "evidence":"", "action":"Wait for decision"}]})
        out = self.preview()
        self.assertFalse(out["files"])
        self.assertIn("版本",out["skipped"][0]["reason"])

    def test_existing_doi_outside_requested_scope_blocks_duplicate(self):
        self.store(self.d("keep-key",{"doi":"10.999999/fixture.pages"}))
        subset = dict(self.p,rows=[self.rows["keep-key"]])
        prior = saved(self.db,subset)
        out = read_preview(reconcile(subset,prior,TODAY),prior,subset["all_bib_rows"])
        self.assertFalse(out["files"])
        self.assertIn("已入库",out["skipped"][0]["reason"])

    def test_cli_against_rejects_comment_change_without_writing(self):
        from copy import deepcopy
        self.store(self.d("fix-pages",{"pages":"15--20"}))
        before = FIXTURE.read_bytes()
        prior = saved(self.db,self.p)
        payload = self.preview()
        updated = deepcopy(self.p)
        updated["rows"][0]["bib_sha256"] = "different snapshot"
        for project,status in ((self.p,0),(updated,2)):
            stdout,stderr = StringIO(),StringIO()
            with (patch.object(sys,"argv",["reference_review.py","repair-preview","--bib",str(FIXTURE),
                                          "--against","preview.json"]),
                  patch.object(reference_review,"load_project",return_value=project),
                  patch.object(reference_review,"saved",return_value=prior),
                  patch.object(Path,"is_file",return_value=False),
                  patch.object(Path,"read_text",return_value=json.dumps(payload)),
                  patch.object(reference_review,"date",wraps=date) as clock,
                  redirect_stdout(stdout),redirect_stderr(stderr)):
                clock.today.return_value = TODAY
                self.assertEqual(reference_review.main(),status,stderr.getvalue())
            if status:
                self.assertIn("停止使用旧补丁",stderr.getvalue())
                self.assertEqual(stdout.getvalue(),"")
            else:
                self.assertEqual(json.loads(stdout.getvalue()),payload)
        self.assertEqual(FIXTURE.read_bytes(),before)

    def test_plain_literal_edits_and_insertion_preserve_crlf_and_quotes(self):
        text = '@article(k,\r\n  title = "Old {A}", % note\r\n  year = 2023\r\n)\r\n'
        row = BibReader(text).read(spans=True)[0]
        dec = {"verified_record":{"fields":{"title":"New {A}","year":"2024","pages":"5--7"}},
               "fix_fields":["title","year","pages"],"checked_on":"2026-12-04","sources":[FORMAL]}
        edits,changes,skipped = plan_fields(text,row,dec)
        self.assertEqual(len(changes),3)
        self.assertFalse(skipped)
        self.assertEqual(apply_in_memory(text,edits),
                         '@article(k,\r\n  pages = {5--7},\r\n  title = "New {A}", % note\r\n  year = 2024\r\n)\r\n')

    def test_concat_unchanged_and_other_field_eligible(self):
        text = '@article{k,title="Old " # "A",year=2023}'
        row = BibReader(text).read(spans=True)[0]
        dec = {"verified_record":{"fields":{"title":"New A","year":"2024"}},
               "fix_fields":["title","year"],"checked_on":"2026-12-04","sources":[FORMAL]}
        edits,changes,skipped = plan_fields(text,row,dec)
        self.assertEqual([r["field"] for r in changes],["year"])
        self.assertEqual([r["field"] for r in skipped],["title"])
        self.assertIn('"Old " # "A"',apply_in_memory(text,edits))
