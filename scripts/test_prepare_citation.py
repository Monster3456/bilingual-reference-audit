"""Read-only citation preparation and conflict behavior (offline)."""

from pathlib import Path
from unittest import TestCase

from bib_input import BibReader
from prepare_citation import libraries, prepare, target
from project_input import decorate


DOI = "10.1234/paper.42"
FORMAL = "https://publisher.example/paper/42"
FIELDS = {"author":"Rivera, Ana and Ng, Bing","title":"How to test citation reuse",
          "journal":"Example Journal","year":"2022","volume":"7","number":"1","pages":"12--18","doi":DOI}
PROOF = {"verified_record":{"type":"article","fields":FIELDS},
         "formal_sources":[{"url":FORMAL,"where":"Article header and citation section"}]}
RECEIPT = {"creator_display":["Ana Rivera","Bing Ng"],
           "registry_url":"https://api.crossref.org/works/"+DOI,
           "record":{"title":FIELDS["title"],"details":{"published":{"date-parts":[[2022]]},
                     "page":"12-18","container-title":[FIELDS["journal"]]}}}


def item(key, **fields):
    return "@article{"+key+", "+", ".join(k+"={"+v+"}" for k,v in fields.items())+"}\n"


def bibliography(*items):
    path = Path("reference.bib")
    rows = [r | {"file":path,"where":f"{path}:{r['line']}"} for r in BibReader("".join(items)).read()]
    decorate(rows,Path("."))
    return rows


def lookup(doi):
    assert doi.casefold()==DOI
    return 0,RECEIPT


class PrepareCitation(TestCase):
    def test_doi_hit_is_not_evidence(self):
        result = prepare("https://doi.org/10.1234/PAPER.42",bibliography(item("existing",**FIELDS)))
        self.assertEqual(result["status"],"待证")
        self.assertEqual(result["local_doi_hits"][0]["key"],"existing")
        self.assertNotIn("cite",result)

    def test_reuse_existing_key_ignores_doi_case_and_preserves_key(self):
        rows = bibliography(item("Keep-Original",**(FIELDS | {"doi":DOI.upper()})))
        out = prepare(DOI,rows,PROOF,lookup)
        self.assertEqual(out["cite"],r"\cite{Keep-Original}")
        self.assertNotIn("bibtex",out)

    def test_reuse_library_row_without_doi_only_on_strong_fields(self):
        no_doi = {k:v for k,v in FIELDS.items() if k!="doi"}
        out = prepare(DOI,bibliography(item("NoDoi",**no_doi)),PROOF,lookup)
        self.assertEqual(out["status"],"复用")
        del no_doi["pages"]
        out = prepare(DOI,bibliography(item("NoDoi",**no_doi)),PROOF,lookup)
        self.assertEqual(out["status"],"有冲突")

    def test_new_bibtex_and_case_insensitive_key_collision_with_alias(self):
        first = prepare(DOI,[],PROOF,lookup)
        key = first["key"]
        unrelated = item("another",title="Another work",ids=key.upper())
        second = prepare(DOI,bibliography(unrelated),PROOF,lookup)
        self.assertEqual(second["status"],"新增建议")
        self.assertEqual(second["key"],key+"2")
        self.assertEqual(BibReader(second["bibtex"]).read(strict=True)[0]["fields"],FIELDS)

    def test_wrong_doi_wrong_title_second_version_and_duplicate_keys(self):
        mismatch = [
            (item("name",**(FIELDS | {"author":"Ada Rivera and Bing Ng"})),),
            (item("wrong-paper",**(FIELDS | {"title":"Other work"})),),
            (item("preprint",**(FIELDS | {"doi":"10.5555/preprint"})),),
            (item("two-ids",**(FIELDS | {"url":"https://doi.org/10.5555/not-this-one"})),),
            (item("invalid-id",**(FIELDS | {"doi":"not-a-doi","url":"https://doi.org/"+DOI})),),
            (item("one",**FIELDS),item("two",**FIELDS)),
            (item("one",**FIELDS),item("one",title="Other work")),
        ]
        for rows in mismatch:
            with self.subTest(rows=rows):
                out = prepare(DOI,bibliography(*rows),PROOF,lookup)
                self.assertEqual(out["status"],"有冲突")
                self.assertNotIn("cite",out)

    def test_registry_blockers_and_formal_source_gate(self):
        self.assertEqual(prepare(DOI,[],PROOF,lambda _: (2,{}))["status"],"待证")
        diff = RECEIPT | {"creator_display":["Another Name","Bing Ng"]}
        self.assertEqual(prepare(DOI,[],PROOF,lambda _: (0,diff))["fields"],["author"])
        self.assertEqual(prepare(DOI,[],PROOF | {"formal_sources":[{"url":RECEIPT["registry_url"],"where":"title"}]},
                                 lookup)["status"],"待证")
        self.assertEqual(prepare("10.5555/unrelated",[],PROOF,lookup)["status"],"待证")

    def test_formal_publisher_link_and_no_verified_doi(self):
        self.assertEqual(prepare(FORMAL+"#abstract",[],PROOF,lookup)["status"],"新增建议")
        self.assertEqual(prepare(FORMAL+"99",[],PROOF,lookup)["status"],"待证")
        raw = {k:v for k,v in FIELDS.items() if k!="doi"} | {"url":FORMAL}
        non_doi = PROOF | {"verified_record":{"type":"article","fields":raw}}
        self.assertEqual(prepare(FORMAL,[],non_doi,lookup)["status"],"待证")
        out = prepare(FORMAL,[],non_doi | {"doi_status":"not_found_on_formal_source"},lookup)
        self.assertEqual(out["status"],"新增建议")
        self.assertNotIn("DOI 登记",out["sources"])

    def test_chinese_full_names_match_without_guessing_romanization(self):
        chinese = FIELDS | {"author":"王小明 and 陈晓","title":"引用测试"}
        proof = PROOF | {"verified_record":{"type":"article","fields":chinese}}
        out = prepare(DOI,bibliography(item("old",**(chinese | {"author":"王 小明 and 陈 晓"}))),
                      proof,lambda _: (0,RECEIPT | {"creator_display":["王 小明","陈 晓"],
                                                    "record":RECEIPT["record"] | {"title":"引用测试"}}))
        self.assertEqual(out["key"],"old")

    def test_untrusted_tex_and_invalid_targets(self):
        for text in ("file:///path", "https://me:pwd@publisher.example/item", "https://doi.org/notdoi"):
            with self.assertRaises(ValueError):
                target(text)
        record = PROOF["verified_record"] | {"fields":FIELDS | {"note":r"\input{paper}"}}
        self.assertEqual(prepare(DOI,[],PROOF | {"verified_record":record},lookup)["status"],"待证")

    def test_project_reads_active_libraries_not_other_bib(self):
        # Existing repository fixtures; tests don't create or edit manuscript files.
        fixture = Path(__file__).parent/"fixtures"/"latex"
        before = (fixture/"refs.bib").read_bytes()
        rows, paths = libraries(project=fixture/"main.tex")
        self.assertEqual(paths,["refs.bib"])
        self.assertEqual({r["key"] for r in rows},{"used","reserve"})
        self.assertEqual((fixture/"refs.bib").read_bytes(),before)
