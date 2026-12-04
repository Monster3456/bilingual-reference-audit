"""Offline tests for coverage, exact routing, and false-pass boundaries."""
import json
import sqlite3
from contextlib import closing
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from audit_bib import bulk_registry, compact, compare, discover, positive, prepare, read_hints, resolve
from bib_input import BibReader, compare_bbl
from lookup_doi import extract


DOI = "10.999999/example"
PAPER = f"""% @article{{ignored, title={{ignored}}}}
@string{{ venue = "审计刊" }}
@article{{k,
  title = {{双语 {{BibTeX}}: an example}},
  author = {{李, 明 and {{Data, Law and Society}} and Garc\\'ia, Maria}},
  journal = venue,
  volume = 4,
  pages = {{9--20}},
  doi = {{{DOI}}},
  year = 2026
}}"""


def crossref(doi=DOI, **changes):
    row = {
        "DOI":doi,
        "title":["双语 BibTeX: an example"],
        "author":[{"given":"明", "family":"李"}, {"name":"Data, Law and Society"},
                  {"given":"Maria","family":"García"}],
        "type":"journal-article", "container-title":["审计刊"], "volume":"4",
        "issue":"2", "page":"9–20", "published":{"date-parts":[[2026]]},
    }
    row.update(changes)
    return row


class AuditTests(unittest.TestCase):
    def make(self, source=PAPER, hints=None, bbl=None):
        entries = BibReader(source).read()
        prepare(entries, hints or {}, bbl or {})
        return entries

    def test_lexing_macros_comments_quoted_braces_and_inline_entries(self):
        entries = self.make(PAPER + r'''
@comment{ @article{ghost,title={not here}} }
@book(next,title="Literal {\"} and \"quoted\"" # " continuation",
 note={percent 25% inside; @ sign is data}, publisher=unresolved, month=jan)
@book{next, title={Other title}, TITLE={ambiguous}, crossref={parent}}''')
        self.assertEqual([e["key"] for e in entries], ["k", "next", "next"])
        self.assertEqual(entries[0]["fields"]["journal"], "审计刊")
        self.assertEqual(entries[1]["fields"]["month"], "January")
        self.assertIn("25% inside", entries[1]["fields"]["note"])
        self.assertIn("UNEXPANDED_MACRO", entries[1]["flags"])
        self.assertIn("DUPLICATE_FIELD", entries[2]["flags"])
        self.assertIn("INHERITANCE_NOT_EXPANDED", entries[2]["flags"])
        self.assertTrue(all("DUPLICATE_KEY" in e["flags"] for e in entries[1:]))

    def test_malformed_entry_does_not_yield_partial_success(self):
        with self.assertRaisesRegex(ValueError, "BibTeX line"):
            self.make(PAPER + "\n@book{broken, title={no close")

    def test_bbl_counts_existing_items_and_refuses_unknown_format(self):
        entries = self.make()
        bbl = compare_bbl(r"""
        \begin{thebibliography}{99}
        % \bibitem{wrong}
        \bibitem[李(2026）]{k}
        \bibitem{outside}
        \end{thebibliography}""", entries)
        self.assertEqual(bbl["ordinal"], {"k":1,"outside":2})
        self.assertEqual(bbl["only_in_bbl"], ["outside"])
        self.assertEqual(compare_bbl(r"\entry{k}{article}{}", entries)["status"], "UNKNOWN_BBL_FORMAT")

    def test_history_is_candidate_index_and_conflicts_never_override(self):
        other = "10.999999/other"
        hints = read_hints(f"| k | {other} | 200 |\nsecond\t{other}\n")
        a,b = self.make(PAPER+"\n@article{second,title={new}}", hints)
        self.assertIn("DOI_INPUT_CONFLICT", a["flags"])
        self.assertIsNone(a["doi"])
        self.assertEqual((b["origin"],b["doi"]), ("hint",other))
        self.assertNotIn("REGISTRY_FOUND", b["flags"])

    def test_exact_batch_independent_of_order_and_returned_unrequested_doi(self):
        requested = [DOI, "10.999999/second"]
        calls = []
        def fetch(url):
            calls.append(url)
            return {"message-type":"work-list", "message":{"items":[
                crossref(requested[1]), crossref("10.999999/extra"), crossref(DOI.upper())]}}

        got = bulk_registry(requested, fetch=fetch)
        self.assertEqual({k:v["status"] for k,v in got.items()}, {k:"REGISTRY_FOUND" for k in requested})
        self.assertEqual(len(calls), 1)

    def test_bulk_429_has_one_request_and_does_not_fan_out(self):
        calls = []
        def fetch(url):
            calls.append(url)
            raise HTTPError(url,429,"limit",{},None)
        dois = [f"10.999999/a{i}" for i in range(20)]
        results = bulk_registry(dois, fetch=fetch)
        self.assertEqual(len(calls),1)
        self.assertEqual(set(results),set(dois))
        self.assertTrue(all(v["status"]=="NEEDS_RETRY" for v in results.values()))

    def test_missing_registry_always_requires_follow_up(self):
        def fetch(_):
            return {"message-type":"work-list","message":{"items":[]}}
        def exact(_, **kwargs):
            return 2, {"registration_agency":"ISTIC", "attempts":[]}
        row = bulk_registry([DOI], fetch=fetch, exact=exact)[DOI]
        self.assertEqual((row["status"], row["agency"]), ("REGISTRY_MISSING", "ISTIC"))

    def test_diff_is_conservative_with_locators_and_name_variants(self):
        e = self.make()[0]
        record = extract("Crossref", {"message-type":"work", "message":crossref()})
        self.assertEqual(set(compare(e, record)), {"AUTHOR_REVIEW", "NO_INPUT_NUMBER"})
        record["details"]["page"] = "9-21"
        self.assertIn("LOCATOR_DIFF", compare(e, record))

    def test_discovery_candidates_never_fill_source_fields(self):
        e = self.make("@article{a,title={a},author={Author, A},year=2026}")[0]
        discover([e], fetch=lambda _: {"message":{"items":[crossref()]}})
        self.assertEqual(e["discovery"]["candidate_only"][0]["doi"], DOI)
        self.assertIsNone(e["doi"])
        self.assertNotIn("registry", e)
        self.assertIn("CANDIDATES_ONLY", e["flags"])

    def test_cache_only_reuses_positive_identifier_evidence_within_ttl(self):
        row = positive(extract("Crossref", {"message-type":"work","message":crossref()}),
                       "Crossref", "https://api.crossref.org/works/"+DOI)
        with closing(sqlite3.connect(":memory:")) as con:
            with patch("audit_bib.bulk_registry", return_value={DOI:row}):
                resolve(self.make(),con)
            with patch("audit_bib.bulk_registry",return_value={}) as net:
                entries = self.make()
                self.assertEqual(resolve(entries,con)["reused_ids"],1)
                net.assert_called_once_with([])
                self.assertTrue(entries[0]["registry"]["cached"])
                self.assertFalse(compact(entries,entries,{},1,None,{})["publication_verified"])
            con.execute("UPDATE doi_triage_v1 SET fetched=?", (int(time.time())-100000,))
            with patch("audit_bib.bulk_registry",return_value={}):
                self.assertEqual(resolve(self.make(),con)["reused_ids"],0)

    def test_summary_example_limit_does_not_truncate_coverage(self):
        rows = self.make("\n".join(f"@article{{a{i},title={{name}}}}" for i in range(15)))
        summary = compact(rows, rows, {}, 2, None,{})
        self.assertEqual(summary["scope"]["parsed"],15)
        self.assertEqual(summary["groups"]["NO_ID"],{"n":15,"examples":["a0","a1"]})
        self.assertFalse(summary["publication_verified"])
        self.assertNotIn("name",json.dumps(summary))

    def test_author_threshold_is_opt_in_and_ignores_corporate_and(self):
        e = self.make("@article{a,author={{UCL Research and Policy Group} and Yang, B and others}}")[0]
        self.assertNotIn("SHORT_ET_AL_REVIEW", e["flags"])
        prepare([e], {}, {}, et_al_min=3)
        self.assertIn("SHORT_ET_AL_REVIEW", e["flags"])


if __name__ == "__main__":
    unittest.main()
