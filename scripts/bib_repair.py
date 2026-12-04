"""Build a read-only, byte-bound preview of explicitly verified BibTeX fixes."""

from collections import Counter, defaultdict
from difflib import unified_diff
import hashlib
import re
from urllib.parse import urlsplit

from bib_input import BibReader
from citation_binding import arxiv_url, clean, norm


FIELDS = {"author", "title", "year", "volume", "number", "issue", "pages", "eid", "article-number", "doi"}
ALIASES = {"number":"issue","issue":"number","eid":"article-number","article-number":"eid"}


def value_for(fields, key):
    return fields.get(key) or fields.get(ALIASES.get(key), "")


def doi_values(fields):
    link = fields.get("url","")
    try:
        resolver = urlsplit(link).hostname in {"doi.org","dx.doi.org"}
    except ValueError:
        resolver = False
    return [v for v in (fields.get("doi"),link if resolver else None) if v]


def valid_fixes(dec, row):
    """Keep approvals field-specific; prose in a check is not a replacement value."""
    keys = dec.get("fix_fields", [])
    if (not isinstance(keys,list) or any(not isinstance(k,str) or k not in FIELDS for k in keys)
            or len(set(keys))!=len(keys)):
        raise ValueError("fix_fields 须为不重复的受支持 BibTeX 字段。")
    if not keys:
        return {}
    if dec["facts"]!="须更正" or not row.get("bib_sha256") or dec.get("bib_sha256")!=row["bib_sha256"]:
        raise ValueError("补丁需要「须更正」的同一份 .bib 快照和计划中的 bib_sha256。")
    if not dec.get("verified_record"):
        raise ValueError("补丁需要结构化核实字段。")
    old, verified = row["fields"], dec["verified_record"]["fields"]
    for k in keys:
        group = "署名" if k=="author" else "书目信息"
        new = value_for(verified,k)
        checks = [c for c in dec["checks"] if c["field"]==k and c["group"]==group]
        if not new or len(checks)!=1 or checks[0]["input"]!=old.get(k,"") or checks[0]["evidence"]!=new:
            raise ValueError(f"{k} 缺精确的旧值／核实新值差异记录。")
    return {"fix_fields":keys, "bib_sha256":row["bib_sha256"]}


def identity_issue(row, dec):
    old = row["fields"]
    record = dec["verified_record"]
    verified = record["fields"]
    if row["kind"]!=record["type"] or any(c["group"] in {"身份","版本"} for c in dec["checks"]):
        return "身份、文献类型或版本仍需人工处理"
    if any(old.get(k)!=verified.get(k) and (old.get(k) or verified.get(k)) for k in
           ("version","edition","eprint","archiveprefix")) or arxiv_url(old.get("url",""))!=arxiv_url(verified.get("url","")):
        return "不在补丁中更换版本"
    old_url = old.get("url","")
    old_ids = doi_values(old)
    correct_id = norm("doi",verified["doi"]) if verified.get("doi") else None
    if old_ids and any(norm("doi",x)!=correct_id for x in old_ids):
        return "原 DOI 不对应核实记录；不自动换 DOI"
    if correct_id and correct_id.startswith("10.48550/arxiv."):
        return "预印本和正式版不由本入口批改"

    def same(a,b,k):
        return bool(a and b and norm(k,a)==norm(k,b))

    title_ok = same(old.get("title"),verified.get("title"),"title")
    author_ok = same(old.get("author"),verified.get("author"),"author")
    carrier = lambda f: f.get("journal") or f.get("journaltitle") or f.get("booktitle")
    old_carrier, new_carrier = carrier(old),carrier(verified)
    carrier_ok = same(old_carrier,new_carrier,"title")
    if old_carrier and new_carrier and not carrier_ok:
        return "正式载体不一致；须先确认是否同一版本"
    if old_ids and correct_id and (title_ok or author_ok):
        return ""
    year_ok = same(old.get("year") or old.get("date","")[:4],verified.get("year") or verified.get("date","")[:4],"year")
    pages_ok = same(old.get("pages"),verified.get("pages"),"pages") or same(
        old.get("eid") or old.get("article-number"),verified.get("eid") or verified.get("article-number"),"eid")
    if title_ok and carrier_ok and year_ok and pages_ok and (author_ok or row["kind"] in {"article","inproceedings"}):
        if row["kind"]=="article" and not author_ok and not same(old.get("volume"),verified.get("volume"),"volume"):
            return "无共同 DOI 且署名不同；载体定位不足"
        return ""
    issue_ok = same(old.get("number") or old.get("issue"),verified.get("number") or verified.get("issue"),"number")
    volume_ok = same(old.get("volume"),verified.get("volume"),"volume")
    url_ok = same(old_url,verified.get("url"),"url")
    # No DOI: require some independent locator beyond the shared title and authors.
    if title_ok and author_ok and carrier_ok and year_ok and (url_ok or issue_ok and volume_ok):
        return ""
    return "缺少可固定同一作品和刊载版本的共同字段"


def literal(text):
    return (not any(ord(c)<32 for c in text) and not re.search(r"(?<!\\)[%&#$]",text)
            and "\\" not in clean(text,braces=False))


def plan_fields(text, parsed, dec):
    verified = dec["verified_record"]["fields"]
    existing = parsed["fields"]
    edits, changes, skipped, additions = [],[],[],[]
    for field in dec["fix_fields"]:
        before, after = existing.get(field,""), value_for(verified,field)
        span = parsed["value_spans"].get(field)
        delim = text[span[0]] if span else None
        bounded = delim in {"{", '"'}
        if (field in existing and not span) or (bounded and not literal(text[span[0]+1:span[1]-1])):
            why = "原字段含宏、拼接、换行、注释或其他非简单字面值"
        elif ALIASES.get(field) in existing:
            why = "同义字段已存在；不自动引入双重字段"
        elif field=="year" and existing.get("date"):
            why = "已有 date；需人工保持日期字段一致"
        elif not literal(after) or (span and text[span[0]]=='"' and '"' in after):
            why = "新值含需人工处理的 LaTeX 字面量"
        elif span and not bounded and not re.fullmatch(r"[0-9]+",after):
            why = "原字段为裸数字，不自动改为其他字面量结构"
        elif before and norm(field,before)==norm(field,after):
            why = "字段事实已一致，不改纯排版差异"
        elif not span and parsed["insert_at"] is None:
            why = "未找到安全插入位置"
        else:
            why = ""
        if why:
            skipped.append({"key":parsed["key"],"field":field,"reason":why})
            continue
        if span:
            edits.append((span[0]+int(bounded),span[1]-int(bounded),after))
        else:
            additions.append((field,after))
        changes.append({"key":parsed["key"],"field":field,"old":before,"new":after,
                        "checked_on":dec["checked_on"],"sources":dec["sources"]})
    if additions:
        pos = parsed["insert_at"]
        m = re.match(r"\r\n|\n|\r",text[pos:])
        if m:
            indent = re.match(r"[ \t]*",text[pos+len(m[0]):])[0] or "  "
            sep = m[0] + indent
        else:
            sep = " "
        edits.append((pos,pos,"".join(sep+f"{k} = {{{v}}}," for k,v in additions)))
    return edits,changes,skipped


def apply_in_memory(text, edits):
    out, cursor = [], 0
    for start,end,value in sorted(edits):
        if start<cursor or not 0<=start<=end<=len(text):
            raise ValueError("补丁位置重叠或超出源文件")
        out.extend((text[cursor:start],value))
        cursor = end
    return "".join(out+[text[cursor:]])


def read_preview(todo, prior, all_rows=None):
    """Use only reconciled decisions and explicit snapshot-bound field approvals."""
    files, skipped, by_file = [], [], defaultdict(list)
    doi_owners = defaultdict(set)
    for row in all_rows if all_rows is not None else (r for r,_,_ in todo):
        for value in doi_values(row["fields"]):
            try:
                doi_owners[norm("doi",value)].add((row["file"],row["key"]))
            except ValueError:
                continue
    for row,dec,reason in todo:
        old = prior.get(row["id"])
        if not old or old.get("facts")!="须更正":
            if row["blockers"] or (old and old.get("facts") in {"待证","冲突","需选版"}):
                skipped.append({"key":row["id"],"reason":reason})
            continue
        location = {"key":row["id"],"file":row["display_file"]}
        try:
            if not dec or dec["facts"]!="须更正":
                raise ValueError(reason)
            if not dec.get("fix_fields"):
                raise ValueError("台账未明确批准字段；旧审计结果不会自动生成补丁")
            valid_fixes(dec,row)
            issue = identity_issue(row,dec)
            if issue:
                raise ValueError(issue)
            by_file[row["file"]].append((row,dec))
        except ValueError as exc:
            skipped.append(location | {"reason":str(exc)})
    for path,targets in by_file.items():
        for row,dec in targets:
            if "doi" in dec["fix_fields"]:
                doi_owners[norm("doi",value_for(dec["verified_record"]["fields"],"doi"))].add((path,row["key"]))
    for path, targets in sorted(by_file.items(),key=lambda x:x[0].as_posix()):
        raw = path.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
        text = raw.decode("utf-8-sig")
        before = BibReader(text).read(spans=True)
        counts = Counter(r["key"] for r in before)
        entries = {r["key"]:r for r in before}
        edits, changes = [], []
        filename = targets[0][0]["display_file"]
        for row,dec in targets:
            key = row["key"]
            found = entries.get(key)
            if (path.suffix.lower()!=".bib" or sha!=dec["bib_sha256"] or not found or counts[key]!=1
                    or found["fields"]!=row["fields"] or found["kind"]!=row["kind"]):
                skipped.append({"key":key,"file":filename,"reason":"源 .bib 已变化，须重新核验该快照"})
                continue
            if "doi" in dec["fix_fields"] and len(doi_owners[norm("doi",dec["verified_record"]["fields"]["doi"])])>1:
                skipped.append({"key":key,"file":filename,"field":"doi","reason":"同一 DOI 已入库或有多个补充建议"})
                dec = dict(dec,fix_fields=[k for k in dec["fix_fields"] if k!="doi"])
            try:
                new_edits, new_changes, not_applied = plan_fields(text,found,dec)
            except ValueError as exc:
                skipped.append({"key":key,"file":filename,"reason":str(exc)})
                continue
            edits.extend(new_edits)
            changes.extend(new_changes)
            skipped.extend(d | {"file":filename} for d in not_applied)
        if not edits:
            continue
        try:
            expected = [{k:v for k,v in r.items() if k not in {"line","insert_at","value_spans"}} for r in before]
            expected = [r | {"fields":dict(r["fields"])} for r in expected]
            expected_by_key = {r["key"]:r for r in expected}
            for change in changes:
                expected_by_key[change["key"]]["fields"][change["field"]] = change["new"]
            new_text = apply_in_memory(text,edits)
            actual = [{k:v for k,v in r.items() if k!="line"} for r in BibReader(new_text).read()]
            if actual!=expected:
                raise ValueError("模拟后发现非目标字段或条目结构发生变化")
        except ValueError as exc:
            skipped.extend({"key":r["id"],"file":filename,"reason":str(exc)} for r,_ in targets)
            continue
        lines = unified_diff(text.splitlines(keepends=True),new_text.splitlines(keepends=True),
                             fromfile="a/"+filename,tofile="b/"+filename)
        diff = "".join(s if s.endswith(("\n","\r")) else s+"\n\\ No newline at end of file\n" for s in lines)
        files.append({"file":filename,"before_sha256":sha,
                      "after_sha256":hashlib.sha256(bom+new_text.encode("utf-8")).hexdigest(),
                      "changes":changes,"diff":diff})
    return {"mode":"repair-preview","written":False,"files":files,"skipped":skipped}
