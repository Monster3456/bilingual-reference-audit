#!/usr/bin/env python3
"""Read-only BibTeX triage. Registry matches never certify citations."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing, nullcontext
import html
import json
from pathlib import Path
import re
import sqlite3
import sys
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit

from bib_input import BibReader, compare_bbl
from lookup_doi import audit_doi, creator_name, doi_key, extract, fetch_json, parse_doi


WORKS = "https://api.crossref.org/works"
NETWORK_ERRORS = (URLError, TimeoutError, OSError, ValueError, TypeError, KeyError)
CHUNK, MAX_FALLBACK, MAX_DISCOVER = 12, 6, 8
CACHE_TTL = 24 * 60 * 60


def read_hints(text):
    hints = defaultdict(list)
    for line in text.splitlines():
        cells = line.strip().strip("|").split("|") if line.lstrip().startswith("|") else line.split("\t")
        if len(cells) > 1:
            key, val = (cell.strip() for cell in cells[:2])
            if key and val.lower().startswith(("10.", "https://doi.org/", "http://doi.org/", "doi:")):
                hints[key].append(val)
    return hints


def prepare(entries, hints, bbl, et_al_min=None):
    key_counts = Counter(e["key"] for e in entries)
    duplicate_inputs = defaultdict(list)
    for e in entries:
        field, name = e["fields"], e["key"]
        flags = e["flags"] = []
        e["ordinal_in_bbl"] = bbl.get("ordinal", {}).get(name)
        if key_counts[name] > 1:
            flags.append("DUPLICATE_KEY")
        if e["duplicate_fields"]:
            flags.append("DUPLICATE_FIELD")
        if e["unresolved_fields"]:
            flags.append("UNEXPANDED_MACRO")
        if "crossref" in field or "xdata" in field:
            flags.append("INHERITANCE_NOT_EXPANDED")
        if "title" not in field:
            flags.append("NO_TITLE")
        if not {"author", "editor", "organization", "institution"} & field.keys():
            flags.append("NO_CREATOR_FIELD")
        people = split_names(field.get("author", ""))
        if people and people[-1].casefold() == "others":
            flags.append("AUTHOR_OTHERS")
            if et_al_min is not None and len(people)-1 < et_al_min:
                flags.append("SHORT_ET_AL_REVIEW")
        values = []
        if field.get("doi"):
            values.append(("doi", field["doi"]))
        if field.get("url"):
            try:
                hostname = urlsplit(field["url"]).hostname
            except ValueError:
                hostname = None
            if hostname in ("doi.org", "dx.doi.org"):
                values.append(("url", field["url"]))
        values.extend(("hint", value) for value in hints.get(name, ()))
        keys = {}
        for origin, value in values:
            try:
                normalized = parse_doi(value)
            except ValueError:
                flags.append("INVALID_DOI_HINT" if origin == "hint" else "INVALID_INPUT_DOI")
                continue
            keys.setdefault(doi_key(normalized), (normalized, origin))
        e["inputs"] = values
        e["doi"], e["origin"] = None, None
        if len(keys) > 1:
            flags.append("DOI_INPUT_CONFLICT")
        elif keys and "INVALID_INPUT_DOI" not in flags:
            e["doi"], e["origin"] = next(iter(keys.values()))
            duplicate_inputs[doi_key(e["doi"])].append(e)
        elif not values:
            flags.append("NO_ID")
    for group in duplicate_inputs.values():
        if len(group) > 1:
            for e in group:
                e["flags"].append("SHARED_DOI")


def simpl(raw):
    value = html.unescape(re.sub(r"</?[A-Za-z][^<>]*>", "", raw or ""))
    value = value.replace("\\&", "&").replace("{", "").replace("}", "")
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def split_names(text):
    parts, depth, start = [], 0, 0
    tokens = re.finditer(r"(?i)\s+and\s+|[{}]", text)
    for m in tokens:
        if m[0] == "{":
            depth += 1
        elif m[0] == "}":
            depth -= 1
        elif depth == 0:
            parts.append(text[start:m.start()].strip())
            start = m.end()
    end = text[start:].strip()
    return parts + [end] if end else parts


def name_display(name):
    if name.startswith("{") and name.endswith("}"):
        return name  # corporate names may contain literal commas
    if name.count(",") == 1:
        surname, given = name.split(",", 1)
        return f"{given.strip()} {surname.strip()}"
    return name


def locator(text):
    return re.sub(r"\s*[-‐‑‒–—−]+\s*", "-", simpl(text))


def compare(e, r):
    f, d = e["fields"], r["details"]
    flags = []
    expected_type = {
        "article":"journal-article", "inproceedings":"proceedings-article",
        "incollection":"book-chapter", "phdthesis":"dissertation", "mastersthesis":"dissertation",
    }.get(e["kind"])
    if expected_type and d.get("type") and d["type"] != expected_type:
        flags.append("REGISTRY_TYPE_REVIEW")
    if f.get("title") and not r.get("title"):
        flags.append("NO_REGISTRY_TITLE")
    heads = [r.get("title") or ""]
    heads.extend(f"{heads[0]}: {x}" for x in r.get("subtitle", ()) if x)
    if r.get("title") and f.get("title") and simpl(f["title"]) not in map(simpl, heads):
        flags.append("TITLE_DIFF")
    if r.get("subtitle") and f.get("title") and simpl(f["title"]) == simpl(heads[0]):
        flags.append("SUBTITLE_REVIEW")
    local = split_names(f.get("author", ""))
    others = bool(local and local[-1].casefold() == "others")
    compare_to = local[:-1] if others else local
    names = [creator_name(a) for a in r["creators"]]
    if local:
        if not names:
            flags.append("NO_REGISTRY_CREATORS")
        elif (len(compare_to) > len(names) or (not others and len(compare_to) != len(names))
                or [simpl(name_display(n)) for n in compare_to] != [simpl(n) for n in names[:len(compare_to)]]):
            flags.append("AUTHOR_REVIEW")
    shown = [("journal", "container-title"), ("journaltitle", "container-title"),
             ("booktitle", "container-title"), ("volume", "volume"), ("number", "issue")]
    for left, right in shown:
        actual = d.get(right)
        values = actual if isinstance(actual, list) else [actual]
        # "number" is a report/standard number outside the journal model.
        if left == "number" and e["kind"] != "article":
            continue
        if f.get(left) and actual and simpl(f[left]) not in (simpl(v) for v in values):
            flags.append(f"{left.upper()}_DIFF")
        elif e["kind"] == "article" and left in ("volume", "number") and actual and not f.get(left):
            flags.append(f"NO_INPUT_{left.upper()}")
    if d.get("page") and d.get("article-number"):
        flags.append("REGISTRY_LOCATOR_REVIEW")
    found_loc = d.get("page") or d.get("article-number")
    local_loc = f.get("pages") or f.get("eid") or f.get("articleno")
    if local_loc and found_loc and locator(local_loc) != locator(found_loc):
        flags.append("LOCATOR_DIFF")
    elif found_loc and not local_loc and e["kind"] in ("article", "inproceedings", "incollection"):
        flags.append("NO_INPUT_LOCATOR")
    pub = d.get("published-print") or d.get("published") or {}
    date = (pub.get("date-parts") or [[]])[0]
    final_year = date[0] if date else d.get("publicationYear")
    local_year = f.get("year") or f.get("date", "")[:4]
    if final_year and local_year and str(final_year) != local_year:
        flags.append("YEAR_REVIEW")
    if d.get("update-to") or d.get("updated-by") or d.get("relation") or d.get("relatedIdentifiers"):
        flags.append("RELATION_REVIEW")
    return flags


def positive(record, registry, url):
    return {"status": "REGISTRY_FOUND", "provider": registry, "evidence_url": url,
            "retrieved_at": int(time.time()), "record": record}


def bulk_registry(dois, fetch=fetch_json, exact=audit_doi):
    """Bound service requests; a matching identifier here is registry evidence only."""
    states, fallback = {}, []
    groupable = [d for d in dois if "," not in d]
    fallback.extend(d for d in dois if "," in d)
    for offset in range(0, len(groupable), CHUNK):
        chunk = groupable[offset:offset+CHUNK]
        allowed = {doi_key(d) for d in chunk}
        query = urlencode({"filter": ",".join("doi:"+doi_key(d) for d in chunk), "rows": len(chunk)})
        url = WORKS+"?"+query
        try:
            raw = fetch(url)
            if raw.get("message-type") != "work-list":
                raise ValueError("not a Crossref work-list")
            for entry in raw["message"]["items"]:
                ident = parse_doi(entry["DOI"])
                key = doi_key(ident)
                if key not in allowed:
                    continue
                record = extract("Crossref", {"message-type": "work", "message": entry})
                states[key] = positive(record, "Crossref", WORKS+"/"+quote(ident, safe="/"))
            fallback.extend(d for d in chunk if doi_key(d) not in states)
        except NETWORK_ERRORS as exc:
            if isinstance(exc, HTTPError):
                exc.close()
            # Stop rather than fan a blocked batch out into individual retries.
            for d in groupable[offset:]+fallback:
                states.setdefault(doi_key(d), {"status": "NEEDS_RETRY", "error": str(exc)})
            return states
    for i, d in enumerate(fallback):
        key = doi_key(d)
        if i >= MAX_FALLBACK:
            states[key] = {"status": "NEEDS_RETRY", "error": "single-lookup budget; select keys to resume"}
            continue
        code, result = exact(d, fetch=fetch)
        if code == 0:
            states[key] = positive(result["record"], result["registry"], result["registry_url"])
        else:
            attempts = result.get("attempts", [])
            transient = any(a.get("result", "").startswith(("HTTP 429", "HTTP 5", "Network failure"))
                            for a in attempts)
            states[key] = {"status": "REGISTRY_ID_CONFLICT" if code == 1 else
                           "NEEDS_RETRY" if transient else "REGISTRY_MISSING",
                           "attempts": attempts, "agency": result.get("registration_agency")}
            if transient:
                for left in fallback[i+1:]:
                    states[doi_key(left)] = {"status":"NEEDS_RETRY", "error":"stopped after transient failure"}
                break
    return states


def resolve(entries, connection=None, fresh=False):
    distinct = {doi_key(e["doi"]):e["doi"] for e in entries if e["doi"]}
    evidence, reused = {}, set()
    if connection is not None:
        connection.execute("CREATE TABLE IF NOT EXISTS doi_triage_v1 (doi TEXT PRIMARY KEY, data TEXT, fetched INTEGER)")
        if not fresh:
            cutoff = int(time.time())-CACHE_TTL
            for key in distinct:
                hit = connection.execute(
                    "SELECT data FROM doi_triage_v1 WHERE doi=? AND fetched>=?", (key, cutoff)).fetchone()
                if hit:
                    row = json.loads(hit[0])
                    if row.get("status") == "REGISTRY_FOUND" and doi_key(row["record"]["doi"]) == key:
                        evidence[key] = row
                        reused.add(key)
    new = bulk_registry([doi for key, doi in distinct.items() if key not in evidence])
    evidence.update(new)
    if connection is not None:
        connection.executemany("INSERT OR REPLACE INTO doi_triage_v1 VALUES (?, ?, ?)", [
            (k, json.dumps(v, ensure_ascii=False), v["retrieved_at"])
            for k,v in new.items() if v["status"] == "REGISTRY_FOUND"])
        connection.commit()
    for e in entries:
        key = doi_key(e["doi"]) if e["doi"] else ""
        if key in evidence:
            e["registry"] = dict(evidence[key], cached=key in reused)
            e["flags"].append(evidence[key]["status"])
            if evidence[key]["status"] == "REGISTRY_FOUND":
                e["flags"].extend(compare(e, evidence[key]["record"]))
    return {"distinct_ids": len(distinct), "reused_ids": len(reused), "query_results": len(new)}


def discover(entries, fetch=fetch_json):
    stop = False
    for e in entries:
        f = e["fields"]
        if e["doi"] or e["inputs"] or not f.get("title") or e["unresolved_fields"]:
            continue
        if stop:
            e["flags"].append("DISCOVERY_DEFERRED")
            continue
        names = split_names(f.get("author", ""))
        query = " ".join(filter(None, (simpl(f["title"]), names[0] if names else None, f.get("year"))))
        url = WORKS+"?"+urlencode({"query.bibliographic":query[:600], "rows":3})
        try:
            items = fetch(url)["message"]["items"][:3]
            e["discovery"] = {"query_url":url, "candidate_only": [
                {"doi": parse_doi(r["DOI"]), "title": (r.get("title") or [""])[0],
                 "lead_creator": creator_name(r["author"][0]) if r.get("author") else None}
                for r in items if r.get("DOI")]}
            e["flags"].append("CANDIDATES_ONLY" if items else "NO_CANDIDATE_FOUND")
        except NETWORK_ERRORS as exc:
            if isinstance(exc, HTTPError):
                exc.close()
            e["flags"].append("DISCOVERY_FAILED")
            stop = True


def compact(all_rows, selected, bbl, sample, network, hints):
    groups = defaultdict(list)
    for e in selected:
        for flag in sorted(set(e["flags"])):
            groups[flag].append(e["key"]+f"@{e['line']}" if "DUPLICATE_KEY" in e["flags"] else e["key"])
    groups = {k:{"n":len(v), "examples":v[:sample]} for k,v in sorted(groups.items())}
    b = {k:v for k,v in bbl.items() if k != "ordinal"}
    for k in ("only_in_bbl", "only_in_bib", "duplicate_bbl"):
        if k in b:
            b[k] = {"n":len(b[k]), "examples":b[k][:sample]}
    unknown = sorted(hints.keys()-{e["key"] for e in all_rows})
    return {"scope": {"parsed":len(all_rows), "selected":len(selected),
                      "unique_keys":len({e["key"] for e in all_rows}),
                      "selected_with_doi":sum(e["doi"] is not None for e in selected),
                      "unused_hint_keys":{"n":len(unknown), "examples":unknown[:sample]}},
            "bbl": b, "registry":network, "groups":groups, "publication_verified":False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bib", type=Path)
    p.add_argument("--bbl", type=Path)
    p.add_argument("--hints", type=Path)
    p.add_argument("--resolve", action="store_true")
    p.add_argument("--discover", action="store_true", help="query candidates for 1–8 explicit keys")
    p.add_argument("--key", action="append", default=[])
    p.add_argument("--et-al-min", type=int, help="explicitly verified minimum names before et al.")
    p.add_argument("--sample", type=int, default=4)
    p.add_argument("--format", choices=("summary", "tsv", "json"))
    p.add_argument("--cache", type=Path)
    p.add_argument("--fresh", action="store_true")
    args = p.parse_args()
    if not 0 <= args.sample <= 10:
        p.error("--sample must be 0..10")
    if args.et_al_min is not None and args.et_al_min < 1:
        p.error("--et-al-min must be positive")
    if args.discover and not 1 <= len(set(args.key)) <= MAX_DISCOVER:
        p.error("--discover requires 1–8 explicit --key values")
    if args.cache and (not args.resolve or args.cache.suffix.lower() != ".sqlite"):
        p.error("--cache requires --resolve and a .sqlite path")
    try:
        rows = BibReader(args.bib.read_text(encoding="utf-8-sig")).read()
        if not rows:
            raise ValueError("no BibTeX entries found")
        hints = read_hints(args.hints.read_text(encoding="utf-8-sig")) if args.hints else {}
        bbl = compare_bbl(args.bbl.read_text(encoding="utf-8-sig"), rows) if args.bbl else {"status":"NO_BBL"}
        prepare(rows, hints, bbl, args.et_al_min)
        wanted = set(args.key)
        missing = wanted - {e["key"] for e in rows}
        if missing:
            raise ValueError("unknown citation keys: "+", ".join(sorted(missing)))
        selected = [e for e in rows if not wanted or e["key"] in wanted]
        if args.discover and len(selected) > MAX_DISCOVER:
            raise ValueError("too many selected entries for discovery; resolve duplicate keys first")
        network = None
        if args.resolve:
            with (closing(sqlite3.connect(args.cache)) if args.cache else nullcontext()) as con:
                network = resolve(selected, con, args.fresh)
        if args.discover:
            discover(selected)
        view = args.format or ("json" if args.discover else "summary")
        summary = compact(rows, selected, bbl, args.sample, network, hints)
        if view == "tsv":
            print("key\tline\tordinal_in_bbl\ttype\tdoi\tdoi_origin\tflags\tregistry_evidence")
            for e in selected:
                print(e["key"], e["line"], e["ordinal_in_bbl"] or "", e["kind"], e["doi"] or "",
                      e["origin"] or "", ",".join(dict.fromkeys(e["flags"])),
                      e.get("registry",{}).get("evidence_url",""), sep="\t")
        else:
            if view == "json":
                summary["entries"] = selected
            print(json.dumps(summary, ensure_ascii=False, separators=(",",":")))
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
