#!/usr/bin/env python3
"""Fetch an exact DOI registry record. Never certify a citation."""

import argparse
import json
import re
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen


REGISTRIES = (
    ("Crossref", "https://api.crossref.org/works/"),
    ("DataCite", "https://api.datacite.org/dois/"),
)
AGENCY_URL = "https://doi.org/doiRA/"
DOI_PATTERN = re.compile(r"10\.[0-9]+(?:\.[0-9]+)*/.+")


def parse_doi(value):
    value = value.strip()
    if value[:4].lower() == "doi:":
        value = value[4:].strip()
    if value.lower().startswith(("https://", "http://")):
        url = urlsplit(value)
        if url.netloc.lower() not in {"doi.org", "dx.doi.org"}:
            raise ValueError("Expected a bare DOI or a doi.org URL")
        value = unquote(url.path.removeprefix("/"), errors="strict")
    if not DOI_PATTERN.fullmatch(value) or any(unicodedata.category(char) == "Cc" for char in value):
        raise ValueError("Invalid DOI syntax; shortDOIs are not supported")
    return value


def doi_key(value):
    # The DOI Handbook specifies ASCII case-insensitive comparison.
    return value.translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"))


def fetch_json(url):
    headers = {
        "Accept": "application/json",
        "User-Agent": "bilingual-reference-audit/1.0",
    }
    with urlopen(Request(url, headers=headers), timeout=12) as response:
        return json.load(response)


def extract(provider, payload):
    if provider == "Crossref":
        if payload["message-type"] != "work":
            raise ValueError("Expected a Crossref work record")
        row = payload["message"]
        titles = row.get("title") or []
        resource = (row.get("resource") or {}).get("primary") or {}
        return {
            "doi": row["DOI"],
            "title": next(iter(titles), None),
            "subtitle": row.get("subtitle", []),
            "creators": row.get("author") or [],
            "details": {key: row[key] for key in (
                "container-title", "publisher", "type", "published", "published-online",
                "published-print", "issued", "volume", "issue", "page",
                "article-number", "ISBN", "event", "editor", "update-to", "updated-by", "relation",
            ) if key in row},
            "registry_landing_url": resource.get("URL"),
        }
    data = payload["data"]
    if data["type"] != "dois":
        raise ValueError("Expected a DataCite DOI record")
    row = data["attributes"]
    titles = row.get("titles") or []
    return {
        "doi": row["doi"],
        "title": next((item["title"] for item in titles if not item.get("titleType")), None),
        "creators": row.get("creators") or [],
        "details": {key: row[key] for key in (
            "titles", "publisher", "publicationYear", "dates", "types", "version",
            "relatedIdentifiers", "relatedItems", "contributors", "state",
        ) if key in row},
        "registry_landing_url": row.get("url"),
    }


def creator_name(row):
    return row.get("name") or " ".join(filter(None, [
        row.get("given", row.get("givenName")), row.get("family", row.get("familyName")),
    ])) or None


def audit_doi(value, title=None, authors=None, fetch=fetch_json):
    doi = parse_doi(value)
    encoded = quote(doi, safe="/")
    evidence = {"requested_doi": doi, "resolver_url": "https://doi.org/" + encoded, "attempts": []}
    for provider, endpoint in REGISTRIES:
        url = endpoint + encoded
        attempt = {"provider": provider, "url": url}
        evidence["attempts"].append(attempt)
        try:
            record = extract(provider, fetch(url))
            returned_doi = parse_doi(record["doi"])
            creator_rows = record["creators"]
            if not isinstance(creator_rows, list):
                raise ValueError("Expected an ordered list of creators")
            names = [creator_name(row) for row in creator_rows]
        except HTTPError as exc:
            attempt["result"] = f"HTTP {exc.code}"
            exc.close()
            continue
        except (URLError, TimeoutError, OSError) as exc:
            attempt["result"] = f"Network failure: {exc}"
            continue
        except (KeyError, AttributeError, TypeError, ValueError) as exc:
            attempt["result"] = f"Unusable registry response: {exc}"
            continue
        evidence.update(registry=provider, registry_url=url, record=record, creator_display=names)
        if doi_key(returned_doi) != doi_key(doi):
            attempt["result"] = "Returned a different DOI"
            return 1, dict(evidence, status="identifier_mismatch")

        def normalize(text):
            return " ".join(unicodedata.normalize("NFC", text).split()) if text is not None else None

        attempt["result"] = "Exact DOI record retrieved"
        checks = {}
        if title is not None:
            checks["title"] = {
                "expected": title,
                "found": record["title"],
                "match": normalize(record["title"]) == normalize(title),
            }
        if authors is not None:
            checks["ordered_creators"] = {
                "expected": authors,
                "found": names,
                "match": [normalize(name) for name in names] == [normalize(name) for name in authors],
            }
        mismatch = any(not check["match"] for check in checks.values())
        return int(mismatch), dict(
            evidence, status="metadata_mismatch" if mismatch else "registry_metadata_found",
            checks=checks, publisher_and_version_verified=False,
        )
    url = AGENCY_URL + encoded
    attempt = {"provider": "DOI Foundation agency lookup", "url": url}
    evidence["attempts"].append(attempt)
    try:
        agencies = fetch(url)
        if not isinstance(agencies, list) or len(agencies) != 1:
            raise ValueError("Expected an agency result for one DOI")
        agency = agencies[0]
        if doi_key(parse_doi(agency["DOI"])) != doi_key(doi):
            attempt["result"] = "Returned a different DOI"
            return 1, dict(evidence, status="identifier_mismatch")
        if agency.get("RA"):
            attempt["result"] = "Agency identified; no bibliographic metadata"
            evidence["registration_agency"] = agency["RA"]
        else:
            attempt["result"] = "No registration agency returned"
    except HTTPError as exc:
        attempt["result"] = f"HTTP {exc.code}"
        exc.close()
    except (URLError, TimeoutError, OSError, KeyError, AttributeError, TypeError, ValueError) as exc:
        attempt["result"] = f"Unusable agency response: {exc}"
    return 2, dict(evidence, status="no_exact_record_retrieved")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("doi")
    parser.add_argument("--title", help="Official title to compare literally")
    parser.add_argument("--author", action="append", help="Official creator name; repeat in rank order")
    args = parser.parse_args()
    try:
        status, result = audit_doi(args.doi, args.title, args.author)
    except ValueError as exc:
        status, result = 2, {"status": "invalid_input", "error": str(exc)}
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
