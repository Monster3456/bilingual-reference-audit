#!/usr/bin/env python3
"""Search title candidates; registry hits are leads, never verified citations."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import re
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode

from lookup_doi import REGISTRIES, creator_name, doi_key, extract, fetch_json, parse_doi


def title_key(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def find_candidates(title, limit=5, fetch=fetch_json):
    if not isinstance(title, str) or not 2 <= len(title.strip()) <= 600 or not 1 <= limit <= 10:
        raise ValueError("题名须为 2–600 字符，候选上限须为 1–10")
    title = " ".join(title.split())
    if not any(c.isalnum() for c in title):
        raise ValueError("题名不能只有符号")
    escaped = re.sub(r'[\\"]', lambda m: "\\" + m[0], title)
    urls = (
        "https://api.crossref.org/works?" + urlencode({"query.title":title,"rows":max(limit,10)}),
        "https://api.datacite.org/dois?" + urlencode({
            "query":f'titles.title:"{escaped}"', "page[size]":limit,
        }),
    )

    def lookup(index):
        provider, exact_endpoint = REGISTRIES[index]
        rows, skipped = [], 0
        try:
            result = fetch(urls[index])
            items = result["message"]["items"] if index == 0 else result["data"]
            if not isinstance(items, list):
                raise ValueError("unexpected response")
            for item in items[:(max(limit,10) if index == 0 else limit)]:
                try:
                    entry = extract(provider, {"message-type":"work","message":item}
                                    if index == 0 else {"data":item})
                    doi = parse_doi(entry["doi"])
                    main = entry["title"]
                    if not isinstance(main, str) or not main.strip():
                        raise ValueError("missing title")
                    details = entry["details"]
                    variants = [main]
                    if index == 0:
                        variants.extend(f"{main}: {s}" for s in entry["subtitle"] if isinstance(s, str) and s)
                    else:
                        variants.extend(t["title"] for t in details.get("titles", [])
                                        if t.get("titleType") == "TranslatedTitle" and isinstance(t.get("title"), str))
                    issued = details.get("published") or details.get("issued") or {}
                    years = issued.get("date-parts") or [[]]
                    rows.append({"title":main, "title_variants":list(dict.fromkeys(variants)),
                                 "exact_title":any(title_key(v) == title_key(title) for v in variants),
                                 "doi":doi, "first_author":next((creator_name(c) for c in entry["creators"]), None),
                                 "type":details.get("type") or (details.get("types") or {}).get("resourceTypeGeneral"),
                                 "year":details.get("publicationYear") or next(iter(years[0]),None),
                                 "container":next(iter(details.get("container-title") or []),None) or details.get("publisher"),
                                 "registry":provider, "lead_url":entry["registry_landing_url"],
                                 "registry_url":exact_endpoint + quote(doi,safe="/")})
                except (AttributeError, KeyError, TypeError, ValueError):
                    skipped += 1
            return rows, {"provider":provider, "status":"partial" if skipped else "ok",
                          "hits":len(rows), "skipped":skipped}
        except HTTPError as exc:
            status = f"HTTP {exc.code}"
            exc.close()
        except (URLError, OSError, KeyError, AttributeError, TypeError, ValueError):
            status = "unavailable"
        return [], {"provider":provider,"status":status}

    with ThreadPoolExecutor(max_workers=2) as pool:
        batches = list(pool.map(lookup, range(len(urls))))
    ranked = sorted((r for rows, _ in batches for r in rows), key=lambda r: not r["exact_title"])
    dedup = {}
    for r in ranked:
        dedup.setdefault(doi_key(r["doi"]),r)
    attempts = [status for _, status in batches]
    return {"query":title, "status":"candidates" if dedup else "lookup_incomplete"
            if any(s["status"] != "ok" for s in attempts) else "no_candidate",
            "candidates":list(dedup.values())[:limit], "attempts":attempts,
            "limit":"候选仅作线索；没有候选不代表无 DOI 或文献不存在。"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("title")
    parser.add_argument("--limit",type=int,default=5)
    args = parser.parse_args()
    try:
        print(json.dumps(find_candidates(args.title,args.limit),ensure_ascii=False))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
