#!/usr/bin/env python3
"""Prepare one citation against active BibTeX libraries, without writing them."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit

from bib_input import BibReader
from citation_binding import KEY, clean, input_conflicts, names, norm, registry_matches, structured_bib, validate_canonical
from evidence_ledger import input_dois, nonblank, url_ok
from lookup_doi import audit_doi, doi_key, parse_doi
from project_input import BIB, DOCUMENT, RESOURCE, decorate, inside, main_tex, read, relative, tex_graph


def target(ref):
    ref = ref.strip()
    try:
        doi = parse_doi(ref)
        if any(c.isspace() for c in doi):
            raise ValueError("DOI 不应包含未处理的空白")
        return doi, None
    except ValueError:
        if url_ok(ref) and urlsplit(ref).hostname not in {"doi.org","dx.doi.org"}:
            return None, ref
        raise ValueError("请输入一条完整 DOI 或文章出版页面链接") from None


def libraries(project=None, bib=()):
    if project:
        main = main_tex(project)
        docs, warnings = tex_graph(main)
        if warnings or not DOCUMENT.search(docs[0][1]):
            raise ValueError("主稿书目绑定不明确；请用 --bib 指定全部实际生效的文献库。")
        text = "\n".join(t for _,t in docs)
        classic = [x for group in BIB.findall(text) for x in group.split(",")]
        modern = RESOURCE.findall(text)
        if bool(classic) == bool(modern) or r"\begin{thebibliography}" in text:
            raise ValueError("未找到唯一可静态识别的 .bib 绑定；请指定实际生效的库。")
        paths = [inside(main.parent, x, ".bib") for x in classic or modern]
        base = main.parent
    else:
        paths = [p.resolve() for p in bib]
        if not paths:
            raise ValueError("请给主稿或实际生效的 .bib。")
        base = paths[0].parent
    paths = list(dict.fromkeys(paths))
    if any(p.suffix.lower() != ".bib" for p in paths):
        raise ValueError("文献库必须是 .bib。")
    rows = [{**r,"file":p} for p in paths for r in BibReader(read(p)).read()]
    decorate(rows,base)
    for row in rows:
        row["where"] = f"{relative(row['file'],base)}:{row['line']}"
    return rows, [relative(p,base) for p in paths]


def identifiers(fields):
    out, invalid = set(), False
    for value in input_dois(fields):
        try:
            doi, _ = target(value)
            if not doi:
                raise ValueError()
            out.add(doi_key(doi))
        except ValueError:
            invalid = True
    return out, invalid


def link_key(link):
    u = urlsplit(link)
    return (u.scheme,u.netloc.casefold(),u.path.rstrip("/"),u.query)


def title_key(title):
    return clean(title).casefold()


def person_key(value):
    return re.sub(r"(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff])","",value)


def names_match(a,b):
    return tuple(map(person_key,names(a))) == tuple(map(person_key,names(b)))


def registry_differences(registry, canonical):
    rec, f = registry["record"],canonical["fields"]
    title = rec.get("title") or ""
    variants = [title] + [title+": "+s for s in rec.get("subtitle",[]) if isinstance(s,str) and s]
    diff = []
    if title_key(f["title"]) not in map(title_key,variants):
        diff.append("title")
    people = registry.get("creator_display")
    if not people or not all(nonblank(p) for p in people) or not names_match(f["author"]," and ".join(people)):
        diff.append("author")
    details = rec.get("details",{})
    containers = [s for s in details.get("container-title",[]) if isinstance(s,str) and s]
    carrier = f.get("journal") or f.get("journaltitle") or f.get("booktitle")
    if carrier and containers and title_key(carrier) not in map(title_key,containers):
        diff.append("container-title")
    dates = details.get("published-print") or details.get("published") or details.get("issued") or {}
    year = details.get("publicationYear") or ((dates.get("date-parts") or [[]])[0] or [None])[0]
    if year and f.get("year",f.get("date","")[:4]) != str(year):
        diff.append("year")
    map_fields = {"volume":f.get("volume"),"issue":f.get("number") or f.get("issue"),
                  "page":f.get("pages"),"article-number":f.get("eid") or f.get("article-number")}
    for k,v in map_fields.items():
        if v and details.get(k) and norm("pages",v) != norm("pages",str(details[k])):
            diff.append(k)
    return diff


def read_formal(evidence, requested_doi, requested_url):
    if not isinstance(evidence,dict) or not isinstance(evidence.get("verified_record"),dict):
        raise ValueError("需要已读正式来源与独立摘录的 verified_record。")
    record = evidence["verified_record"]
    f = record.get("fields",{})
    if not isinstance(f,dict):
        raise ValueError("verified_record.fields 必须是对象。")
    doi = f.get("doi")
    if doi is not None:
        doi, _ = target(doi) if isinstance(doi,str) else (None,None)
        if not doi:
            raise ValueError("核实记录的 DOI 无效。")
    canonical = validate_canonical(record,doi)
    if doi:
        canonical["fields"]["doi"] = doi
    if not canonical["fields"].get("author"):
        raise ValueError("论文须有完整、按原顺序核实的作者。")
    if f.get("url") and not url_ok(f["url"]):
        raise ValueError("核实记录中的 URL 须为普通 HTTP(S) 网址。")
    formal = evidence.get("formal_sources")
    if not isinstance(formal,list) or not formal or any(
        not isinstance(s,dict) or not url_ok(s.get("url")) or not nonblank(s.get("where"))
        or urlsplit(s["url"]).hostname in {"doi.org","dx.doi.org","api.crossref.org","api.datacite.org"}
        for s in formal
    ):
        raise ValueError("提供实际读取的正式页面 URL 和定位；登记记录或 DOI 路由不能充当正式来源。")
    if requested_doi and (not doi or doi_key(requested_doi)!=doi_key(doi)):
        raise ValueError("请求 DOI 与正式来源不一致。")
    if requested_url and not any(link_key(requested_url)==link_key(s["url"]) for s in formal):
        raise ValueError("证据未覆盖用户给出的出版链接；跳转后请保留已核对的入口和正式落地页。")
    if not doi and evidence.get("doi_status")!="not_found_on_formal_source":
        raise ValueError("未查明该版有无 DOI；不能将缺失 DOI 当作无 DOI。")
    return canonical,doi,formal


def exact_metadata(row, canonical):
    """For library rows without DOI, require more than a matching title."""
    a,b = row["fields"],canonical["fields"]
    container = lambda f: f.get("journal") or f.get("journaltitle") or f.get("booktitle")
    year = lambda f: f.get("year",f.get("date","")[:4])
    if not (row["kind"]==canonical["type"] and a.get("author") and names_match(a["author"],b["author"])
            and year(a)==year(b) and container(a) and container(b) and title_key(container(a))==title_key(container(b))):
        return False
    if a.get("url") and b.get("url") and url_ok(a["url"]) and url_ok(b["url"]) and link_key(a["url"])==link_key(b["url"]):
        return True
    pages = a.get("pages") and b.get("pages") and norm("pages",a["pages"])==norm("pages",b["pages"])
    if row["kind"] in {"inproceedings","incollection"}:
        return bool(pages)
    volume = a.get("volume") and b.get("volume") and norm("volume",a["volume"])==norm("volume",b["volume"])
    loc = lambda f: f.get("eid") or f.get("article-number")
    return bool(volume and (pages or loc(a) and loc(b) and norm("eid",loc(a))==norm("eid",loc(b))))


def reserved_keys(rows):
    return Counter(k.casefold() for r in rows for k in
                   [r["key"],*filter(None,(x.strip() for x in r["fields"].get("ids","").split(",")))])


def fresh_key(canonical, taken):
    f = canonical["fields"]
    first = clean(f["author"].split(" and ",1)[0])
    family = first.split(",")[0] if "," in first else first.split()[-1]
    ascii_text = lambda s: unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().casefold()
    prefix = re.sub(r"[^a-z0-9]+","",ascii_text(family)) or "ref"
    year = f.get("year", f.get("date","")[:4])
    words = re.findall(r"[a-z][a-z0-9]*",ascii_text(clean(f["title"])))
    word = next((w for w in words if len(w)>2 and w not in {"the","and","for","with","from","using"}),"")
    stem = f"{prefix[:20]}{year}{word[:16]}"
    case = stem
    suffix = 2
    while case.casefold() in taken:
        case = f"{stem}{suffix}"
        suffix += 1
    return case


def prepare(ref,rows,evidence=None,lookup=audit_doi):
    doi,url = target(ref)
    key_counts = reserved_keys(rows)
    describe = lambda r: {"key":r["key"],"where":r["where"],"title":r["fields"].get("title")}
    if evidence is None:
        hits = [describe(r) for r in rows if doi and doi_key(doi) in identifiers(r["fields"])[0]]
        return {"status":"待证","reason":"先读同版正式来源；DOI 命中只是线索。","local_doi_hits":hits}
    try:
        canonical,confirmed,formal = read_formal(evidence,doi,url)
    except (TypeError, ValueError) as exc:
        return {"status":"待证","reason":str(exc)}
    f = canonical["fields"]
    exact_id = doi_key(confirmed) if confirmed else None
    exact, uncertain = [], []
    for row in rows:
        a = row["fields"]
        ids,invalid = identifiers(a)
        same_title = title_key(a.get("title","")) == title_key(f["title"])
        if exact_id and exact_id in ids:
            exact.append((row, invalid or len(ids)!=1))
        elif same_title:
            if not ids and not invalid and exact_metadata(row,canonical):
                exact.append((row,False))
            else:
                try:
                    gaps = input_conflicts(row,canonical) if not invalid and not row["blockers"] else []
                except ValueError:
                    gaps = []
                if not names_match(a.get("author",""),f["author"]) and "author" not in gaps:
                    gaps.append("author（完整署名未对上）")
                if invalid:
                    gaps.append("DOI 无效")
                if not gaps:
                    gaps.append("版本或定位字段不足")
                uncertain.append(describe(row) | {"fields":gaps})
    # A second key or a closely related version must not quietly create/replace another row.
    if len(exact)>1 or uncertain:
        return {"status":"有冲突","reason":"有多个库内命中或同题名条目不能认定为同一版本；需先确认。",
                "candidates":[describe(r) for r,_ in exact]+uncertain}
    if exact:
        row,bad_id = exact[0]
        try:
            diff = [] if bad_id or row["blockers"] else input_conflicts(row,canonical)
        except ValueError:
            diff = ["标识或字段无法解析"]
        if "author" in diff and names_match(row["fields"].get("author",""),f["author"]):
            diff.remove("author")
        if diff or bad_id or row["blockers"] or not KEY.fullmatch(row["key"]) or key_counts[row["key"].casefold()]!=1 \
                or not all(row["fields"].get(k) for k in ("title","author")):
            return {"status":"有冲突","reason":"库内条目与所请求版本的字段、标识或引用键不一致。",
                    "candidates":[describe(row)],"fields":diff,
                    "blockers":row["blockers"] + (["条目内 DOI 无效或不一致"] if bad_id else [])}
    proof = {"正式来源":formal}
    if confirmed:
        code, receipt = lookup(confirmed)
        if code==1:
            return {"status":"有冲突","reason":"登记记录返回了不同标识或字段。"}
        if code or not registry_matches({"url":receipt.get("registry_url")},confirmed):
            return {"status":"待证","reason":"未取得可逐字段对照的精确 DOI 登记记录。"}
        try:
            diff = registry_differences(receipt,canonical)
        except (AttributeError, KeyError, TypeError, ValueError):
            return {"status":"待证","reason":"登记内容无法可靠对照；不输出条目。"}
        if diff:
            return {"status":"有冲突","reason":"正式来源与 DOI 登记记录的字段不一致。",
                    "fields":diff,"sources":proof | {"DOI 登记":receipt["registry_url"]}}
        proof["DOI 登记"] = receipt["registry_url"]
    if exact:
        row = exact[0][0]
        return {"status":"复用","key":row["key"],"cite":r"\cite{"+row["key"]+"}",
                "where":row["where"],"sources":proof}
    if any("ids" in r["unresolved_fields"] or "ids" in r["duplicate_fields"] for r in rows):
        return {"status":"待证","reason":"库中有不能核对的引用键别名；无法确认新键不冲突。"}
    if any("\\" in clean(v,braces=False) for v in f.values()):
        return {"status":"待证","reason":"核实字段含未识别的 LaTeX 命令或转义；先转成安全的文献字段。"}
    key = fresh_key(canonical,key_counts)
    try:
        bibtex = structured_bib(key,canonical)
    except ValueError as exc:
        return {"status":"待证","reason":str(exc)}
    return {"status":"新增建议","key":key,"cite":r"\cite{"+key+"}","bibtex":bibtex,"sources":proof}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference",help="一条 DOI 或出版页面 URL")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--project",type=Path,help="主稿 .tex 或可唯一定位主稿的目录")
    source.add_argument("--bib",type=Path,action="append",help="指定所有实际生效的 .bib；可重复")
    p.add_argument("--evidence",help="已读正式来源和核实字段 JSON；- 表示 stdin")
    a = p.parse_args()
    try:
        rows,paths = libraries(a.project,a.bib or [])
        evidence = None
        if a.evidence:
            evidence = json.loads(sys.stdin.read().lstrip("\ufeff") if a.evidence=="-" else read(Path(a.evidence)))
            if not isinstance(evidence,dict):
                raise ValueError("evidence 必须是 JSON 对象。")
        result = prepare(a.reference,rows,evidence)
        print(json.dumps({"libraries":paths,**result},ensure_ascii=False))
    except (OSError,ValueError) as exc:
        p.exit(2,f"{exc}\n")


if __name__ == "__main__":
    main()
