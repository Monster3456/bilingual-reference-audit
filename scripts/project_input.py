"""Resolve literal LaTeX bibliography bindings without running TeX."""

from collections import Counter
from pathlib import Path
import hashlib
import json
import re

from bib_input import BibReader, compare_bbl


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def clean_tex(text):
    text = re.sub(r"(?<!\\)(?:\\\\)*%[^\n]*", "", text)
    text = re.sub(r"\\begin\{(verbatim\*?|lstlisting|minted|comment)\}[\s\S]*?\\end\{\1\}", "", text)
    return re.sub(r"\\verb\*?([^A-Za-z\s]).*?\1", "", text)


DOCUMENT = re.compile(r"\\documentclass\s*(?:\[([^\]]*)\])?\s*\{([^{}]+)\}")
INCLUDE = re.compile(r"\\(?:input|include)\s*\{([^{}]+)\}")
BIB = re.compile(r"\\bibliography\s*\{([^{}]+)\}")
RESOURCE = re.compile(r"\\addbibresource\s*(?:\[[^\]]*\])?\s*\{([^{}]+)\}")
BST = re.compile(r"\\bibliographystyle\s*\{([^{}]+)\}")
PACKAGE = re.compile(r"\\usepackage\s*(?:\[([^\]]*)\])?\s*\{([^{}]+)\}")
CITE_NAMES = ("cite", "citep", "citet", "citealp", "citealt", "citeauthor", "citeyear",
              "citeyearpar", "citefullauthor", "parencite", "textcite", "autocite",
              "footcite", "footcitetext", "smartcite", "supercite", "fullcite", "Citep",
              "Citet", "Textcite", "Parencite", "Autocite")
CITES = re.compile(r"\\("+"|".join(CITE_NAMES)+r")\b\*?\s*(?:\[(?:[^\[\]]|\[[^\]]*\])*\]\s*){0,2}\{([^{}]+)\}")
CITE_LIKE = re.compile(r"\\(?:[A-Za-z]*cite[A-Za-z]*|[A-Za-z]*Cite[A-Za-z]*)\b")
KEY = re.compile(r"[^\s\\{},#%]+")


def read(path):
    return path.read_text(encoding="utf-8-sig")


def relative(path, base):
    try:
        return path.relative_to(base).as_posix()
    except ValueError:
        return str(path)


def main_tex(project):
    if project.is_file():
        if project.suffix.lower() != ".tex":
            raise ValueError("--project requires a directory or main .tex")
        return project.resolve()
    if not project.is_dir():
        raise ValueError(f"project path not found: {project}")
    for patterns in (("*.tex",), ("*/main.tex", "*/thesis.tex", "*/thesis/*.tex")):
        mains = sorted({p.resolve() for pat in patterns for p in project.glob(pat)
                        if p.is_file() and DOCUMENT.search(clean_tex(read(p)))})
        if len(mains) > 1:
            choices = ", ".join(relative(p, project.resolve()) for p in mains[:6])
            raise ValueError("多个主稿，请以 --project 指定其中一个："+choices)
        if mains:
            return mains[0]
    raise ValueError("未找到可判定的主 .tex；请指定主稿或 --bib")


def inside(base, literal, suffix):
    name = literal.strip()
    if not name or any(c in name for c in "\\{}#%"):
        raise ValueError(f"不是可解析的项目相对路径：{literal}")
    p = Path(name)
    if not p.suffix:
        p = p.with_suffix(suffix)
    path = (base/p).resolve()
    if p.is_absolute() or not path.is_relative_to(base):
        raise ValueError(f"不自动读取项目目录外的文件：{literal}")
    return path


def tex_graph(main):
    base = main.parent
    stack = [main]
    seen, docs, warnings = set(), [], []
    while stack:
        path = stack.pop()
        if path in seen:
            continue
        if len(seen) >= 200:
            raise ValueError("项目包含过多 TeX 文件；请缩小范围")
        seen.add(path)
        text = clean_tex(read(path))
        docs.append((path,text))
        for name in dict.fromkeys(INCLUDE.findall(text)):
            try:
                sub = inside(base, name, ".tex")
                if not sub.is_file():
                    raise ValueError(f"未找到包含文件 {name}")
                stack.append(sub)
            except ValueError as exc:
                warnings.append(str(exc))
        if re.search(r"\\(?:includeonly|subfile|import|subimport|InputIfFileExists)\b", text):
            warnings.append(f"{relative(path,base)} 含无法静态确定的包含指令")
    return docs,warnings


def cite_keys(docs):
    keys, warnings = set(), []
    for path,text in docs:
        # Do not call isolated \nocite a body citation. Unhandled macros are flagged.
        bands = list(CITES.finditer(text))
        starts = {m.start() for m in bands}
        for m in bands:
            for key in (x.strip() for x in m[2].split(",")):
                if key != "*" and KEY.fullmatch(key):
                    keys.add(key)
                else:
                    warnings.append(f"{path.name}: 无法解析部分引用键")
        for m in CITE_LIKE.finditer(text):
            if m.start() not in starts and m[0] not in (r"\nocite", r"\citestyle", r"\setcitestyle",
                                                        r"\bibcite", r"\citesep"):
                warnings.append(f"{path.name}: 未处理引用指令 {m[0]}")
    return keys, sorted(set(warnings))


def decorate(rows, base):
    counts = Counter(r["key"] for r in rows)
    for r in rows:
        src = relative(r["file"],base)
        r["input"] = {"type":r["kind"], "fields":r["fields"]}
        r["id"] = r["key"]
        r["blockers"] = []
        if counts[r["key"]] > 1:
            r["id"] = f"{r['key']}@{src}:{r['line']}"
            r["blockers"].append("重复引用键")
        if r["duplicate_fields"]:
            r["blockers"].append("重复字段")
        if r["unresolved_fields"] or {"crossref","xdata"} & r["fields"].keys():
            r["blockers"].append("宏或继承未展开")
        r["fingerprint"] = digest({"file":src,"input":r["input"],"blockers":r["blockers"]})
        r["field_signatures"] = {k:digest(v) for k,v in r["fields"].items()} | {
            "@type":digest(r["kind"]),"@file":digest(src),"@structure":digest(r["blockers"])}


def load_project(project=None, bib=None, bbl=None, scope="all", requested=(), style=None):
    main = main_tex(project) if project else None
    selected_source = main if main else bib.resolve()
    base = selected_source.parent
    warnings = []
    opts, cls, names, style_parts, style_config = "", "", [], {}, []
    bindings = []
    if main:
        docs, warnings = tex_graph(main)
        text = "\n".join(t for _,t in docs)
        found = DOCUMENT.search(docs[0][1])
        if not found:
            raise ValueError("指定的 .tex 没有可识别的 documentclass")
        opts,cls = found.groups()
        classic = [s for group in BIB.findall(text) for s in group.split(",")]
        modern = RESOURCE.findall(text)
        names = list(dict.fromkeys(BST.findall(text)))
        if classic and modern:
            raise ValueError("发现经典 BibTeX 与 biblatex 混用，无法可靠判定绑定")
        if len(names) > 1 and not style:
            raise ValueError("同一主稿包含多个 bibliography styles；请明确目标样式")
        for s in classic or modern:
            path = inside(base,s,".bib")
            if path not in bindings:
                bindings.append(path)
        if not bindings:
            raise ValueError("没有可静态解析的 .bib 绑定；请用 --bib 指定")
        if modern:
            names.extend(o or "biblatex 默认配置（需确认）" for o,n in PACKAGE.findall(text)
                         if "biblatex" in {x.strip() for x in n.split(",")})
        style_config = [("package",o,n) for o,n in PACKAGE.findall(text)
                        if set(x.strip() for x in n.split(",")) & {"natbib","cite","biblatex","gbt7714"}]
        style_config.extend(re.findall(r"\\(?:setcitestyle|citestyle|bibpunct)\s*(?:\[[^\]]*\])?\s*(?:\{[^{}]*\}\s*)+",text))
        for n,ext in [(name,".bst") for name in BST.findall(text)] + [(cls,".cls")]:
            p = inside(base,n,ext)
            if p.is_file():
                style_parts[relative(p,base)] = hashlib.sha256(p.read_bytes()).hexdigest()
        if bbl is None and main.with_suffix(".bbl").is_file():
            bbl = main.with_suffix(".bbl")
        cite, unparsed = cite_keys(docs)
        if scope == "cited" and (warnings or unparsed):
            raise ValueError("引用范围无法完整静态解析："+ "；".join((warnings+unparsed)[:5]))
        if scope == "cited":
            warnings.append("仅统计主稿与已读取子文件中显式引用命令，不含 \\nocite；未执行 TeX。")
    else:
        bindings = [bib.resolve()]
        cite = set()
        if scope == "cited":
            raise ValueError("--scope cited 需要用 --project 指定 LaTeX 主稿")
    rows, bib_snapshots = [], {}
    for p in bindings:
        raw = p.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        bib_snapshots[str(p)] = sha
        rows.extend({**r,"file":p,"bib_sha256":sha} for r in BibReader(raw.decode("utf-8-sig")).read())
    if not rows:
        raise ValueError("未解析到任何书目条目")
    if scope == "cited":
        for key in sorted(cite-{r["key"] for r in rows}):
            rows.append({"file":bindings[0], "line":0, "key":key, "kind":"", "fields":{},
                         "duplicate_fields":[], "unresolved_fields":{}})
    decorate(rows,base)
    bib_output = compare_bbl(read(bbl),rows) if bbl else {"status":"NO_BBL"}
    if bbl:
        if bib_output["status"] == "CLASSIC_BBL":
            warnings.append("编号来自现存 .bbl 快照，不代表本次重新编译。")
            if any(p.stat().st_mtime > bbl.stat().st_mtime for p in bindings+( [main] if main else [] )):
                warnings.append("书目或主稿比 .bbl 新，编号可能已过期。")
        else:
            warnings.append("现存 .bbl 无法作为经典编号快照解析。")
    filtered = [r for r in rows if scope == "all" or r["key"] in cite]
    if requested:
        unknown = set(requested)-{r["id"] for r in filtered}
        if unknown:
            raise ValueError("选定范围没有这些条目："+", ".join(sorted(unknown)))
        filtered = [r for r in filtered if r["id"] in requested]
    if not filtered:
        raise ValueError("所选范围无条目")
    for row in filtered:
        row["display_file"] = relative(row["file"],base)
        row["number"] = str(bib_output.get("ordinal",{}).get(row["key"],"")) if not row["blockers"] else ""
        if not row["kind"]:
            row["blockers"].append("正文引用未在书目中定义")
    detected = "；".join(names)
    if detected and cls:
        detected += f"（{cls}"+(f"；{opts}" if opts else "")+"）"
    return {"source":selected_source, "namespace":str(selected_source).casefold() if selected_source.drive else str(selected_source),
            "style":style or detected or "未指定样式", "style_known":bool(style or detected),
            "style_key":digest({"explicit":style,"detected":detected,"files":style_parts,"config":style_config}),
            "biblio":[relative(p,base) for p in bindings], "scope":scope,
            "total_bib":sum(bool(r["kind"]) for r in rows), "bbl":str(bbl) if bbl else None,
            "warnings":warnings, "rows":filtered, "all_bib_rows":[r for r in rows if r["kind"]],
            "bib_snapshots":bib_snapshots}
