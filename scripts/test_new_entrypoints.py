"""Offline regressions for discovery, extraction coverage and report evidence."""

from datetime import date
from pathlib import Path
import unittest
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

from find_title import find_candidates
from manuscript_refs import extract_pdf_pages, extract_tex, plan, report_payload
from reference_review import render_html


ROOT = Path(__file__).parent
FIXTURE = ROOT/"fixtures/manual/handwritten.tex"
TODAY = date(2026,12,4)
FORMAL = {"kind":"正式来源","label":"Test fixture only","where":"Full names and title","url":"https://example.org/demo"}
REG = {"kind":"注册记录","label":"Test fixture only","where":"Exact DOI","url":"https://api.crossref.org/works/"}


def cross(doi,title,subtitle=None):
    return {"DOI":doi,"title":[title],"subtitle":subtitle or [],
            "author":[{"given":"Demo","family":"Person"}],"published":{"date-parts":[[2025]]}}


class TitleDiscovery(unittest.TestCase):
    def test_chinese_exact_subtitle_and_cross_registry_dedupe(self):
        title = "中文篇名: 副标题"
        def query(url):
            params = parse_qs(urlsplit(url).query)
            if "crossref" in url:
                self.assertEqual(params["query.title"],[title])
                return {"message":{"items":[cross("10.1234/near","中文篇名"),
                                            cross("10.1234/hit","中文篇名",["副标题"])]}}
            self.assertEqual(params["query"],[f'titles.title:"{title}"'])
            return {"data":[{"type":"dois","attributes":{"doi":"10.1234/HIT","titles":[{"title":title}]}}]}
        out = find_candidates(title,fetch=query)
        self.assertEqual(out["status"],"candidates")
        self.assertEqual([(c["doi"],c["exact_title"]) for c in out["candidates"]],
                         [("10.1234/hit",True),("10.1234/near",False)])
        self.assertNotIn("verified",out["candidates"][0])

    def test_same_title_different_dois_not_collapsed(self):
        def query(url):
            return {"message":{"items":[cross("10.1234/a","A study"),cross("10.1234/b","A study")]}} \
                if "crossref" in url else {"data":[]}
        self.assertEqual(len(find_candidates("A study",fetch=query)["candidates"]),2)

    def test_network_failure_and_no_results_are_separate(self):
        def offline(_):
            raise URLError("offline")
        self.assertEqual(find_candidates("A study",fetch=offline)["status"],"lookup_incomplete")
        self.assertEqual(find_candidates("A study",fetch=lambda u: {"message":{"items":[]},"data":[]})["status"],
                         "no_candidate")

    def test_partial_provider_and_input_escape(self):
        def query(url):
            if "crossref" in url:
                return {"message":{"items":[{}]}}
            self.assertEqual(parse_qs(urlsplit(url).query)["query"],[r'titles.title:"A \"phrase\""'])
            return {"data":[]}
        self.assertEqual(find_candidates('A "phrase"',fetch=query)["status"],"lookup_incomplete")
        with self.assertRaises(ValueError):
            find_candidates("...",fetch=query)


def column(x, y, text, width=140):
    return (x,y,x+width,y+10,text)


def packet(data,*rows):
    return report_payload(data,{"example":False,"rows":list(rows)},TODAY)


class ManuscriptInputs(unittest.TestCase):
    def setUp(self):
        self.p = plan(FIXTURE,"IEEE",3,"auto")
        self.first, self.second, self.third = self.p["rows"]

    def decision(self,row,fact,**overrides):
        d = {"id":row["id"], "fingerprint":row["fingerprint"], "style_key":self.p["style_key"],
             "checked_on":TODAY.isoformat(),"facts":fact,"style":"未审","identity":"",
             "sources":[],"checks":[{"group":"身份","field":"状态","input":"","evidence":"","action":"补证据"}]}
        return d | overrides

    def pmlr(self):
        return self.decision(self.third,"已核验·非DOI",style="符合",identity="正式会议版",sources=[FORMAL],checks=[],
                             verified_record={"type":"inproceedings","fields":{"title":"Constrained policy optimization",
                                              "author":"Joshua Achiam and David Held and Aviv Tamar and Pieter Abbeel",
                                              "booktitle":"Proceedings of the ICML","year":"2017","pages":"22--31"}})

    def test_manual_fixture_preserves_key_not_guessed_number(self):
        self.assertTrue(self.p["extraction_confirmed"])
        self.assertEqual([x["key"] for x in self.p["rows"]],["wrong-doi","wrong-name","pmlr"])
        self.assertEqual([x["number"] for x in self.p["rows"]],[None]*3)
        self.assertEqual(self.first["fields"]["doi"],"10.1287/mnsc.22.8.868")
        rows = packet(self.p,self.pmlr())["rows"]
        self.assertEqual(rows[0]["facts"],"待证")
        self.assertTrue(rows[2]["binding_verified"])
        self.assertNotIn("outputs",rows[2])

    def test_wrong_existing_doi_cannot_pass(self):
        correct = "10.1287/mnsc.13.7.492"
        dec = self.decision(self.first,"已核验·DOI",identity="Journal",doi=correct,checks=[],
                            sources=[FORMAL,REG | {"url":REG["url"]+correct}],
                            verified_record={"type":"article","fields":{"title":"On nonlinear fractional programming",
                                             "author":"Werner Dinkelbach","journal":"Management Science",
                                             "year":"1967","doi":correct}})
        with self.assertRaisesRegex(ValueError,"与源字段不同"):
            packet(self.p,dec)
        reported = packet(self.p,self.decision(self.first,"冲突"))["rows"][0]
        self.assertEqual(reported["facts"],"冲突")
        self.assertFalse(reported["binding_verified"])

    def test_author_correction_and_registry_not_enough(self):
        doi = self.second["fields"]["doi"]
        check = {"group":"署名","field":"第三作者","input":"A. S. D. Sena","evidence":"A. S. de Sena","action":"保留姓氏词缀"}
        reg = REG | {"url":REG["url"]+doi}
        dec = self.decision(self.second,"须更正",identity="正式期刊版",doi=doi,checks=[check],sources=[FORMAL,reg],
                            verified_record={"type":"article","fields":{
                                "title":"Uplink Rate Splitting Multiple Access With Imperfect Channel State Information and Interference Cancellation",
                                "author":"Farjam Karim and Nurul Huda Mahmood and Arthur S. de Sena and Deepak Kumar and Bruno Clerckx and Matti Latva-Aho",
                                "journal":"IEEE Wireless Communications Letters","year":"2025","doi":doi}})
        self.assertEqual(packet(self.p,dec)["rows"][1]["checks"],[check])
        with self.assertRaisesRegex(ValueError,"正式来源"):
            packet(self.p,dec | {"sources":[reg]})

    def test_unconfirmed_count_and_stale_source_block_pass(self):
        for count in (None,2,4):
            p = plan(FIXTURE,"IEEE",count,"auto")
            self.assertFalse(p["extraction_confirmed"])
            with self.assertRaisesRegex(ValueError,"提取待确认"):
                packet(p,self.pmlr())
            self.assertIn("coverage_warning",report_payload(p,None,TODAY))
        with self.assertRaisesRegex(ValueError,"指纹"):
            packet(self.p,self.pmlr() | {"fingerprint":"stale"})

    def test_tex_explicit_label_and_unsafe_expansion(self):
        content = r"\begin{thebibliography}{99}\bibitem[7]{x} A.\bibitem[Doe(2020)]{y} B.\end{thebibliography}"
        rows, issues = extract_tex(content)
        self.assertEqual([(x["key"],x["number"]) for x in rows],[("x","7"),("y",None)])
        self.assertFalse(issues)
        _, issues = extract_tex(content.replace("A.",r"\input{refs}"))
        self.assertTrue(issues)
        _, issues = extract_tex(content.replace("{y} B.","{x} B."))
        self.assertTrue(issues)

    def test_pdf_double_columns_with_section_at_right(self):
        page = [column(315,108,"REFERENCES",80),column(315,130,"[1] A title"),
                column(315,143,"continued"),column(315,156,"[2] B title"),
                column(45,100,"ordinary text"),column(45,130,"[5] unrelated text"),
                column(45,160,"more ordinary text")]
        left_body = [column(45,85,"［3］ 第三条"),column(50,98,"后半"),column(45,130,"[4] Fourth")]
        right_body = [column(315,90,"[5] Fifth"),column(315,111,"continued"),column(315,140,"Appendix A")]
        rows, warnings = extract_pdf_pages([(1,612,792,page),(2,612,792,left_body+right_body)],"auto")
        self.assertEqual([x["number"] for x in rows],list("12345"))
        self.assertIn("continued",rows[0]["entry"])
        self.assertNotIn("ordinary",rows[0]["entry"])
        self.assertIn("第三条",rows[2]["entry"])
        self.assertFalse(warnings)

    def test_scans_and_gaps_never_count_as_complete(self):
        rows,warnings = extract_pdf_pages([(1,612,792,[])],"auto")
        self.assertFalse(rows)
        self.assertTrue(warnings)
        html = render_html(report_payload({"source":"scan.pdf","style":"IEEE","expected":None,
                                           "rows":rows,"warnings":warnings},None,TODAY))
        self.assertIn('"expected":null',html)
        self.assertIn("coverage_warning",html)
        _,warnings = extract_pdf_pages([(1,612,792,[column(45,80,"References"),column(45,95,"[2] B")])],"1")
        self.assertTrue(warnings)


if __name__ == "__main__":
    unittest.main()
