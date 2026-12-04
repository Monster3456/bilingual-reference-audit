"""Offline behavior checks; simulated records are never citation sources."""

import unittest
from urllib.error import HTTPError, URLError

from lookup_doi import audit_doi, parse_doi


DOI = "10.999999/not-a-real-fixture"
TITLE = "双语署名测试 – bilingual proof"
AUTHORS = ["欧阳明", "Émilie García", "联合数据小组"]


def crossref(doi=DOI, authors=None):
    return {
        "message-type": "work",
        "message": {
            "DOI": doi,
            "title": [TITLE],
            "author": [
                {"name": AUTHORS[0]},
                {"given": "Émilie", "family": "García"},
                {"name": AUTHORS[2]},
            ] if authors is None else authors,
        },
    }


class LookupTests(unittest.TestCase):
    def test_resolver_decodes_path_and_ignores_url_metadata(self):
        self.assertEqual(
            parse_doi("https://doi.org/10.999999/s%23topic%3F%2528?tracking=1#anchor"),
            "10.999999/s#topic?%28",
        )
        self.assertEqual(parse_doi("doi: 10.999999/end."), "10.999999/end.")
        self.assertEqual(parse_doi("https://doi.org/10.999999/legacy%20suffix"), "10.999999/legacy suffix")

    def test_rejects_title_or_non_resolver_url(self):
        for value in ("a scholarly title", "https://example.org/" + DOI, "10.1/x\ny"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_doi(value)

    def test_bilingual_creator_order_and_original_structured_data(self):
        code, info = audit_doi(DOI, TITLE, AUTHORS, fetch=lambda _: crossref(DOI.upper()))
        self.assertEqual(code, 0)
        self.assertEqual(info["creator_display"], AUTHORS)
        self.assertEqual(info["record"]["creators"][1]["family"], "García")
        self.assertFalse(info["publisher_and_version_verified"])

    def test_real_registry_hit_would_not_excuse_wrong_title_wrong_author_or_order(self):
        for title, names in (
            ("Different work", AUTHORS),
            (TITLE, ["欧阳明", "Emilie Garcia", "联合数据小组"]),
            (TITLE, list(reversed(AUTHORS))),
            (TITLE, AUTHORS[:1]),
        ):
            with self.subTest(title=title, names=names):
                code, info = audit_doi(DOI, title, names, fetch=lambda _: crossref())
                self.assertEqual((code, info["status"]), (1, "metadata_mismatch"))

    def test_registry_with_missing_author_does_not_match(self):
        code, info = audit_doi(DOI, authors=AUTHORS, fetch=lambda _: crossref(authors=[]))
        self.assertEqual(code, 1)
        self.assertEqual(info["checks"]["ordered_creators"]["found"], [])

    def test_wrong_returned_identifier_cannot_pass(self):
        code, info = audit_doi(DOI, fetch=lambda _: crossref(DOI + ".v2"))
        self.assertEqual((code, info["status"]), (1, "identifier_mismatch"))

    def test_datacite_fallback_preserves_version_and_uses_main_title(self):
        def fetch(url):
            if "crossref.org" in url:
                raise HTTPError(url, 404, "Not found", {}, None)
            return {"data": {"type": "dois", "attributes": {
                "doi": DOI,
                "titles": [{"title": "Translated title", "titleType": "TranslatedTitle"},
                           {"title": TITLE}],
                "version": "2",
                "creators": [{"name": AUTHORS[0]}],
            }}}

        code, info = audit_doi(DOI, TITLE, AUTHORS[:1], fetch=fetch)
        self.assertEqual(code, 0)
        self.assertEqual(info["registry"], "DataCite")
        self.assertEqual(info["record"]["details"]["version"], "2")
        self.assertEqual(info["attempts"][0]["result"], "HTTP 404")

    def test_network_failure_and_not_found_are_evidence_gaps(self):
        for error in (URLError("no connection"), HTTPError("", 404, "Not found", {}, None)):
            def fetch(_):
                raise error

            with self.subTest(error=error):
                code, info = audit_doi(DOI, fetch=fetch)
                self.assertEqual((code, info["status"]), (2, "no_exact_record_retrieved"))
                self.assertNotIn("record", info)

    def test_other_agency_discovery_is_not_bibliographic_verification(self):
        def fetch(url):
            if "doi.org/doiRA/" in url:
                return [{"DOI": DOI.upper(), "RA": "ISTIC"}]
            raise HTTPError(url, 404, "Not found", {}, None)

        code, info = audit_doi(DOI, fetch=fetch)
        self.assertEqual((code, info["status"]), (2, "no_exact_record_retrieved"))
        self.assertEqual(info["registration_agency"], "ISTIC")
        self.assertNotIn("record", info)


if __name__ == "__main__":
    unittest.main()
