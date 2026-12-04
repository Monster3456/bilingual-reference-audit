"""Compare output to independently checked bibliographic fields, not to its key."""

import re
import unicodedata as ud
from urllib.parse import unquote, urlsplit

from bib_input import BibReader
from lookup_doi import doi_key, parse_doi


SCHEMA = 2
KEY = re.compile(r"[\w.:-]+")
YEAR = re.compile(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?")
ACCENT = re.compile(r"""\\(['`"^~=.uvHckrbtd])\s*(?:\{([A-Za-z]|\\[ij])\}|([A-Za-z]|\\[ij]))""")
ACCENTS = dict(zip("'`\"^~=.uvHckrbtd",
                   "\u0301\u0300\u0308\u0302\u0303\u0304\u0307\u0306\u030c\u030b\u0327\u0328\u030a\u0331\u0361\u0323"))
ARXIV = re.compile(r"(?:[a-zA-Z.-]+/[0-9]{7}|[0-9]{4}\.[0-9]{4,5})(?:v[1-9][0-9]*)?")


def nonblank(value):
    return isinstance(value,str) and bool(value.strip())


def clean(value, braces=True):
    """Only known textual equivalents; unknown TeX stays opaque."""
    value = ACCENT.sub(lambda m:(m[2] or m[3]).lstrip("\\")+ACCENTS[m[1]],value)
    value = re.sub(r"\\([%&#_$])",r"\1",value)
    value = re.sub(r"\\(?:textendash|textemdash)\b\s*", "–",value)
    value = re.sub(r"(?<!\\)~", " ",value)
    if braces:
        value = value.replace("{","").replace("}","")
    return " ".join(ud.normalize("NFC",value).split())


def tokens_at_top(value, pattern):
    depth,start, parts = 0,0,[]
    for m in re.finditer(r"\\[{}]|[{}]|"+pattern,value,flags=re.I):
        token=m[0]
        if token=="{":
            depth+=1
        elif token=="}":
            depth-=1
        elif not token.startswith("\\") and depth==0:
            parts.append(value[start:m.start()].strip())
            start=m.end()
    return parts+[value[start:].strip()]


def names(value):
    result = []
    for item in tokens_at_top(value,r"\s+and\s+"):
        parts = tokens_at_top(item,",")
        if len(parts)==2:
            part = parts[1]+" "+parts[0]
        elif len(parts)==3:
            part = parts[2]+" "+parts[0]+", "+parts[1]
        else:
            part = item
        result.append(clean(part).casefold())
    return tuple(result)


def norm(k, value):
    if k=="doi":
        return doi_key(parse_doi(value))
    if k in {"author","editor","translator"}:
        return names(value)
    if k in {"url","file","eprint"}:
        return value.strip()
    if k in {"pages","year","date","volume","number","issue","version","eid","article-number"}:
        return re.sub(r"\s*(?:--+|[‐‑‒–—−-])\s*","-",clean(value)).casefold()
    if k=="isbn":
        return re.sub(r"[-\s]+","",value).casefold()
    return clean(value).casefold()


def arxiv_url(value):
    u=urlsplit(value)
    if u.hostname not in {"arxiv.org","www.arxiv.org","export.arxiv.org"}:
        return None
    m=re.fullmatch(r"/(?:abs|pdf)/(.+?)(?:\.pdf)?/?", unquote(u.path))
    return m[1] if m and ARXIV.fullmatch(m[1]) else None


def validate_canonical(value, confirmation):
    if (not isinstance(value,dict) or set(value)!={"type","fields"}
        or not isinstance(value["type"],str) or not re.fullmatch(r"[a-z][a-z0-9_-]*",value["type"])
        or not isinstance(value["fields"],dict)):
        raise ValueError("verified_record 应包含 type 和 fields")
    f=value["fields"]; kind=value["type"]
    if any(not re.fullmatch(r"[a-z][a-z0-9_-]*",k) or not nonblank(v) for k,v in f.items()):
        raise ValueError("核实字段须用小写字段名和非空字符串")
    if {"crossref","xdata","ids","file","execute"} & f.keys():
        raise ValueError("核实字段不能使用外部继承、执行字段或本地附件")
    people={"author","editor","translator"}
    if (not f.get("title") or not ({"author","editor","organization","institution"} & f.keys())
            or any("others" in names(f[k]) or "" in names(f[k]) for k in people & f.keys())
            or not YEAR.fullmatch(f.get("date",f.get("year","")))
            or ("year" in f and not re.fullmatch(r"[0-9]{4}",f["year"]))
            or ("year" in f and "date" in f and not f["date"].startswith(f["year"]))):
        raise ValueError("核实字段须含原题、完整责任者（不能用 others）和一致的出版日期")
    if kind=="article" and not ({"journal","journaltitle"} & f.keys()):
        raise ValueError("期刊论文缺已核实载体")
    if kind in {"inproceedings","conference","incollection"} and "booktitle" not in f:
        raise ValueError("析出条目缺已核实载体")
    requested = norm("doi",confirmation) if confirmation else None
    if (norm("doi",f["doi"]) if "doi" in f else None) != requested:
        raise ValueError("核实字段的 DOI 与台账确认值不一致")
    url=f.get("url","")
    host=urlsplit(url).hostname
    if host in {"doi.org","dx.doi.org"} and norm("doi",url)!=requested:
        raise ValueError("核实字段的 DOI 链接与台账确认值不一致")
    if (host in {"arxiv.org","www.arxiv.org","export.arxiv.org"}
        or (requested and requested.startswith("10.48550/arxiv."))
        or f.get("archiveprefix","").casefold()=="arxiv"):
        ar=arxiv_url(url)
        if not ar or not (m:=re.search(r"(v[1-9][0-9]*)$",ar)) or f.get("version")!=m[1]:
            raise ValueError("预印本必须锁定 arXiv 版本及对应 URL")
        if requested and requested.startswith("10.48550/arxiv.") and requested.split("arxiv.",1)[1] not in {ar,ar[:m.start()]}:
            raise ValueError("arXiv DOI 与核实版本链接指向的作品不同")
        if f.get("eprint") and f["eprint"] not in {ar,ar[:m.start()]}:
            raise ValueError("eprint 与核实版本不一致")
    return {"type":kind,"fields":dict(f)}


def registry_matches(source, expected):
    """Require a registry locator itself to identify the confirmed DOI."""
    u=urlsplit(source.get("url","") or "")
    prefix={("api.crossref.org","/works/"),("api.crossref.org","/v1/works/"),
            ("api.datacite.org","/dois/"),("doi.org","/doiRA/")}
    for host, base in prefix:
        if u.hostname==host and u.path.startswith(base):
            try:
                return norm("doi",unquote(u.path[len(base):]))==norm("doi",expected)
            except ValueError:
                return False
    return False


def input_conflicts(row, canonical):
    def pair(k):
        aliases={"journal":"journaltitle","journaltitle":"journal","number":"issue","issue":"number",
                 "pages":"eid","eid":"pages"}
        return f.get(k) or f.get(aliases.get(k,""))
    f=canonical["fields"]; diff=[]
    # A paper locator may be absent in the input, but a claimed stable version cannot contradict it.
    # Free-text manuscript extraction has no parsed entry type; the reviewer checks it.
    if row["kind"] is not None and row["kind"]!=canonical["type"]:
        diff.append("条目类型")
    for k,v in row["fields"].items():
        other=pair(k)
        if not other and k=="year" and "date" in f:
            other=f["date"][:4]
        if k=="url" and urlsplit(v).hostname in {"doi.org","dx.doi.org"}:
            if f.get("doi") and norm("doi",v)==norm("doi",f["doi"]):
                continue
        if k=="url" and arxiv_url(v) and arxiv_url(f.get("url","")):
            if arxiv_url(v)==arxiv_url(f["url"]):
                continue
            diff.append(k)
            continue
        if k in ("author","editor","translator") and other:
            a, b=names(v),names(other)
            if a and a[-1]=="others" and 0<len(a)-1<len(b) and a[:-1]==b[:len(a)-1]:
                continue
        if other and norm(k,v)!=norm(k,other):
            diff.append(k)
        elif not other and k in {"doi","version","edition","eprint","subtitle","journal","journaltitle",
                                 "booktitle","volume","number","issue","pages","eid","article-number",
                                 "publisher","isbn","issn","editor","author","translator","year","date","url"}:
            diff.append(k)
    return diff


def compare_bib(text, key, canonical):
    rows=BibReader(text).read(strict=True)
    if (len(rows)!=1 or rows[0]["key"]!=key or rows[0]["duplicate_fields"] or rows[0]["unresolved_fields"]):
        raise ValueError("BibTeX 成品必须是一个保留原键、无未定义宏和重复字段的条目")
    r=rows[0]
    diff=sorted(k for k in r["fields"].keys()|canonical["fields"].keys()
                if k not in r["fields"] or k not in canonical["fields"]
                or norm(k,r["fields"][k])!=norm(k,canonical["fields"][k]))
    if r["kind"]!=canonical["type"]:
        diff.insert(0,"条目类型")
    if diff:
        raise ValueError("BibTeX 成品与核实字段不一致："+ "、".join(diff))


def structured_bib(key, canonical):
    if not KEY.fullmatch(key):
        raise ValueError("无法安全生成此 BibTeX 键")
    vals=[]
    for k,value in canonical["fields"].items():
        # Do not guess how to escape TeX from raw registry metadata. Require a checked literal.
        if re.search(r"(?<!\\)[%&#$]",value) and k not in {"url","doi"}:
            raise ValueError(f"{k} 含需要处理的 BibTeX 特殊字符")
        vals.append(f"  {k} = {{{value}}}")
    output="@"+canonical["type"]+"{"+key+",\n"+",\n".join(vals)+"\n}"
    compare_bib(output,key,canonical)
    return output


def full_fields(canonical):
    """An explicit neutral profile, not a named journal/school citation style."""
    return "；".join(k+"："+clean(v) for k,v in canonical["fields"].items())


def render_bound(format_, key, canonical, profile):
    if format_=="bibtex":
        return structured_bib(key,canonical)
    if profile != "full-fields":
        raise ValueError("该样式无可验证的 text/latex 生成器；仅提供核实字段或 BibTeX")
    text=full_fields(canonical)
    if format_=="text":
        return text
    if not KEY.fullmatch(key):
        raise ValueError("无法安全生成此 LaTeX 键")
    escape={"\\":r"\textbackslash{}","{":r"\{","}":r"\}","&":r"\&","%":r"\%","$":r"\$",
            "#":r"\#","_":r"\_","^":r"\textasciicircum{}","~":r"\textasciitilde{}"}
    return r"\bibitem{"+key+"} "+ "".join(escape.get(c,c) for c in text)


def bound_outputs(outputs, key, canonical, profile, generate=()):
    if (not isinstance(outputs,dict) or not isinstance(generate,(list,tuple)) or
        any(k not in ("bibtex","text","latex") for k in [*outputs,*generate]) or
        any(not nonblank(v) for v in outputs.values())):
        raise ValueError("成品只接受有效的 bibtex、text、latex")
    actual=dict(outputs)
    for k in generate:
        if k not in actual:
            actual[k]=render_bound(k,key,canonical,profile)
    for k,v in actual.items():
        if k=="bibtex":
            compare_bib(v,key,canonical)
        elif v.strip()!=render_bound(k,key,canonical,profile):
            raise ValueError(f"{k} 成品与已核实字段的确定性呈现不一致")
    return actual
