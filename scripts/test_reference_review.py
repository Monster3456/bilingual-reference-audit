"""Offline regression of the project → ledger → delivery flow. All claims are fixtures."""
from contextlib import closing
from datetime import date, timedelta
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

import project_input
from citation_binding import structured_bib
from evidence_ledger import record, reconcile, saved
from project_input import cite_keys, load_project
from reference_review import DATA, as_patch, improve_delivery, improved, render_html, render_json


FIXTURE = Path(__file__).parent/"fixtures"/"latex"
NOW = date(2026,12,4)
AUTHORITATIVE = {"kind":"正式来源","label":"SYNTHETIC TEST", "where":"fixture, not evidence", "url":""}
DIFFERENCE = {"group":"版本","field":"版次","input":"v0","evidence":"v1","action":"改为 v1"}


def decision(r, p, **kw):
    return {"id":r["id"],"fingerprint":r["fingerprint"],"style_key":p["style_key"],
            "checked_on":NOW.isoformat(),"facts":"已核验·非DOI","style":"符合",
            "identity":"Test fixture v1","sources":[AUTHORITATIVE],"checks":[],
            "verified_record":{"type":r["kind"],"fields":dict(r["fields"])|({"journal":"Test Journal"} if r["kind"]=="article" else {})},
            **kw}


def adopt(db, p, *rows, today=NOW):
    return record(db,p,{"example":False,"rows":list(rows)},today)


class AuditFlow(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.project = load_project(FIXTURE)
        self.used = self.project["rows"][0]

    def change_read(self, filename, old, new, **params):
        if filename.endswith(".bib"):
            read_bytes = Path.read_bytes
            def read_bib(path):
                raw = read_bytes(path)
                if path.name==filename:
                    self.assertIn(old.encode(),raw)
                    return raw.replace(old.encode(),new.encode(),1)
                return raw
            with patch.object(Path, "read_bytes", read_bib):
                return load_project(FIXTURE,**params)
        original = project_input.read
        def read_test(path):
            text = original(path)
            if path.name==filename:
                self.assertIn(old,text)
                return text.replace(old,new,1)
            return text
        with patch.object(project_input, "read", side_effect=read_test):
            return load_project(FIXTURE,**params)

    def test_resolve_active_project_and_scope_not_bbl(self):
        p = self.project
        self.assertEqual(p["style"], "demo（article）")
        self.assertEqual(p["biblio"], ["refs.bib"])
        self.assertTrue(p["bbl"].endswith("main.bbl"))
        self.assertEqual([x["id"] for x in p["rows"]], ["used","reserve"])
        cited = load_project(FIXTURE,scope="cited")
        self.assertEqual([(x["id"],x["number"]) for x in cited["rows"]], [("used","1")])
        self.assertEqual(cited["namespace"],p["namespace"])

    def test_static_unknown_citation_does_not_guess(self):
        with self.assertRaisesRegex(ValueError,"未知|未处理"):
            self.change_read("chapter.tex",r"\cite[称呼][p.~2]",r"\multicite",scope="cited")

    def test_undefined_cite_is_reported_but_not_approved(self):
        p = self.change_read("chapter.tex","{used}","{undefined}",scope="cited")
        self.assertEqual(p["rows"][0]["id"],"undefined")
        self.assertIn("正文引用未在书目中定义",p["rows"][0]["blockers"])
        with self.assertRaisesRegex(ValueError,"先解决"):
            adopt(self.db,p,decision(p["rows"][0],p))

    def test_only_changed_version_is_discarded(self):
        p = self.project
        adopt(self.db,p,*(decision(r,p) for r in p["rows"]))
        p2 = self.change_read("refs.bib","version = {v1}","version = {v2}")
        out = reconcile(p2,saved(self.db,p2),NOW)
        self.assertEqual([why for _,_,why in out], ["书目字段或来源文件有变化","沿用既有证据"])
        self.assertEqual(out[0][0]["changed_fields"],["version"])
        self.assertIsNone(out[0][1])
        with self.assertRaisesRegex(ValueError,"指纹不符"):
            adopt(self.db,p2,decision(self.used,p))

    def test_order_and_blank_lines_do_not_invalidate(self):
        p = self.project
        adopt(self.db,p,decision(self.used,p))
        p2 = self.change_read("refs.bib","@online","\n\n@online")
        self.assertEqual(reconcile(p2,saved(self.db,p2),NOW)[0][2],"沿用既有证据")

    def test_style_only_retains_fact_date_and_rejects_aging_bypass(self):
        p = self.project
        adopt(self.db,p,decision(self.used,p,generate=["bibtex"],output_checked=True))
        p2 = load_project(FIXTURE,style="full-fields")
        newer = NOW+timedelta(days=1)
        r, prior, why = reconcile(p2,saved(self.db,p2),newer)[0]
        self.assertEqual(why,"仅样式口径变化")
        self.assertEqual((prior["facts"],prior["style"],prior["outputs"]),("已核验·非DOI","未审",{}))
        q = {"id":r["id"],"mode":"style","fingerprint":r["fingerprint"],"style_key":p2["style_key"],
             "style":"符合","checked_on":newer.isoformat(),"generate":["text"],"output_checked":True}
        adopt(self.db,p2,q,today=newer)
        got = saved(self.db,p2)[r["id"]]
        self.assertEqual(got["checked_on"],NOW.isoformat())
        self.assertIn(r["fields"]["title"],got["outputs"]["text"])
        with self.assertRaisesRegex(ValueError,"有效"):
            adopt(self.db,p2,q,today=NOW+timedelta(days=31))

    def test_expiration_pending_and_force_refresh_are_distinct(self):
        p = self.project
        adopt(self.db,p,decision(self.used,p),decision(p["rows"][1],p,facts="待证",style="未审",
                                                     sources=[],checks=[DIFFERENCE]))
        prior=saved(self.db,p)
        self.assertEqual(reconcile(p,prior,NOW)[1][2],"事实仍待确认")
        self.assertIsNone(reconcile(p,prior,NOW+timedelta(days=30))[0][1])
        self.assertEqual(reconcile(p,prior,NOW,fresh=True)[0][2],"明确要求重新核验")

    def test_registry_only_and_doi_disagreement_do_not_pass(self):
        p = self.project
        with self.assertRaisesRegex(ValueError,"不能单独放行"):
            adopt(self.db,p,decision(self.used,p,sources=[{**AUTHORITATIVE,"kind":"注册记录"}]))
        p2=self.change_read("refs.bib","version = {v1}","doi = {10.999999/local}")
        with self.assertRaisesRegex(ValueError,"与源字段不同"):
            adopt(self.db,p2,decision(p2["rows"][0],p2,facts="已核验·DOI",doi="10.999999/other",
                        sources=[AUTHORITATIVE,{**AUTHORITATIVE,"kind":"注册记录"}]))

    def test_bibtex_keeps_key_and_unverified_does_not_copy(self):
        p=self.project
        with self.assertRaisesRegex(ValueError,"保留原键"):
            adopt(self.db,p,decision(self.used,p,outputs={"bibtex":"@book{wrong,title={x}}"},output_checked=True))
        with self.assertRaisesRegex(ValueError,"可复制"):
            adopt(self.db,p,decision(self.used,p,facts="需选版",checks=[DIFFERENCE],
                                     outputs={"text":"unverified"},output_checked=True))

    def test_report_ranks_risk_and_improve_share_verified_output(self):
        p = self.project
        block=structured_bib(self.used["key"],decision(self.used,p)["verified_record"])
        adopt(self.db,p,decision(self.used,p,style="须改",checks=[{**DIFFERENCE,"group":"样式"}],
                                 outputs={"bibtex":block},output_checked=True),
              decision(p["rows"][1],p,facts="需选版",style="未审",checks=[DIFFERENCE]))
        todo=reconcile(p,saved(self.db,p),NOW)
        report=render_json(p,todo,NOW)
        self.assertEqual([(r["id"],r["priority"]) for r in report["rows"]],[("reserve",0),("used",3)])
        self.assertEqual(report["rows"][1]["outputs"]["bibtex"],block)
        self.assertEqual(improved(todo,"bibtex"),(block,[{"id":"reserve","reason":"事实仍待确认"}]))

    def test_partial_and_empty_delivery_do_not_claim_success(self):
        p=self.project
        adopt(self.db,p,decision(self.used,p,generate=["bibtex"],output_checked=True))
        todo=reconcile(p,saved(self.db,p),NOW)
        code,body,status=improve_delivery(todo,"bibtex")
        self.assertEqual((code,body,status["状态"]),(4,"","部分完成"))
        self.assertEqual(status["未输出"][0]["id"],"reserve")
        code,body,status=improve_delivery(todo,"bibtex",True)
        self.assertEqual(code,4)
        self.assertTrue(body.startswith("% 部分结果"))
        self.assertIn("% 缺项 reserve",body)
        self.assertFalse(status["可整库替换"])
        self.assertEqual(improve_delivery(todo,"latex")[0],3)
        self.assertEqual(improve_delivery(todo[:1],"bibtex")[0],0)

    def test_legacy_record_keeps_evidence_but_is_not_copied(self):
        p=self.project
        adopt(self.db,p,decision(self.used,p,generate=["bibtex"],output_checked=True))
        old=saved(self.db,p)[self.used["id"]]
        del old["binding_schema"], old["verified_record"]
        self.db.execute("UPDATE reference_evidence_v1 SET decision=?",(json.dumps(old),))
        result=reconcile(p,saved(self.db,p),NOW)
        row, d, why=result[0]
        self.assertIn("旧记录",why)
        self.assertEqual((d["facts"],d["checked_on"],d["sources"]),("待证",NOW.isoformat(),[AUTHORITATIVE]))
        self.assertFalse(render_json(p,result,NOW)["rows"][0]["outputs"])
        self.assertEqual(improve_delivery(result,"bibtex")[0],3)
        self.assertTrue(saved(self.db,p)[row["id"]]["outputs"])

    def test_saved_output_is_rechecked_even_when_binding_marker_exists(self):
        p=self.project
        adopt(self.db,p,decision(self.used,p,generate=["bibtex"],output_checked=True))
        old=saved(self.db,p)[self.used["id"]]
        old["outputs"]["bibtex"]=old["outputs"]["bibtex"].replace("虚构条目","另一作品")
        self.db.execute("UPDATE reference_evidence_v1 SET decision=?",(json.dumps(old),))
        result=reconcile(p,saved(self.db,p),NOW)
        self.assertEqual(result[0][2],"台账未通过一致性复核")
        shown=next(r for r in render_json(p,result,NOW)["rows"] if r["id"]=="used")
        self.assertEqual(shown["outputs"],{})
        self.assertFalse(shown["output_checked"])

    def test_unbound_text_is_not_allowed_by_boolean(self):
        for kind in ("latex","text"):
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,"无可验证"):
                adopt(self.db,self.project,decision(self.used,self.project,
                        outputs={kind:"text not traceable to exact metadata"},output_checked=True))

    def test_registry_locator_must_point_to_confirmed_doi(self):
        p=self.project
        base=decision(self.used,p)
        for id_ in ("10.999999/wrong","10.999999/right"):
            data={**base,"facts":"已核验·DOI","doi":"10.999999/right",
                  "sources":[AUTHORITATIVE,{"kind":"注册记录","label":"Crossref","where":"DOI",
                                           "url":"https://api.crossref.org/works/"+id_}],
                  "verified_record":{"type":self.used["kind"],"fields":dict(self.used["fields"],doi="10.999999/right")}}
            if id_.endswith("wrong"):
                with self.assertRaisesRegex(ValueError,"URL 未指向"):
                    adopt(self.db,p,data)
            else:
                self.assertEqual(adopt(self.db,p,data),1)

    def test_report_replaces_demo_and_escapes_script_end(self):
        p = self.project
        payload=render_json(p,reconcile(p,{},NOW),NOW)
        payload["title"]="检测 </script> & 文献"
        result=render_html(payload)
        self.assertNotIn("demo-cn-article", result)
        self.assertNotIn("</script> &", result)
        self.assertEqual(json.loads(DATA.search(result)[0].split(">",1)[1].rsplit("</script>",1)[0]),payload)
        self.assertTrue(as_patch("fictional-unique-report.html",result).startswith("*** Begin Patch\n"))
        with self.assertRaisesRegex(ValueError,"演示"):
            render_html({**payload,"example":True})

    def test_atomic_reject_whole_bad_decision_batch(self):
        p=self.project
        with self.assertRaises(ValueError):
            adopt(self.db,p,decision(self.used,p),decision(p["rows"][1],p,fingerprint="wrong"))
        self.assertEqual(saved(self.db,p),{})


if __name__=="__main__":
    unittest.main()
