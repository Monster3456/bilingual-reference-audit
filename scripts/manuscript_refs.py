#!/usr/bin/env python3
"""Plan and report a read-only PDF or literal thebibliography review."""

import argparse
from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from evidence_ledger import validate_row
from reference_review import as_patch, compact_json, render_html
from review_style import add_style_options, selected_style


HEADING = re.compile(r"(?:[0-9]+[.、]?\s+)?(?:references|bibliography|works cited|参\s*考\s*文\s*献)",re.I)
STOP = re.compile(r"(?:appendix(?:\s+[A-Z0-9]+)?(?::.*)?|附录(?:\s*[A-Z0-9一二三四]+)?(?:[：:].*)?|"
                  r"acknowledg(?:e)?ments?|致\s*谢|author biographies|作者简介)",re.I)
LABEL = re.compile(r"^\[\s*([1-9][0-9]{0,4})\s*\]")
ITEM = re.compile(r"\\bibitem(?![A-Za-z@])(?:\s*\[([^\[\]]*)\])?\s*\{([^{}\s,]+)\}")
ENV = re.compile(r"\\(begin|end)\s*\{thebibliography\}")
WIDTH = re.compile(r"\s*\{[^{}]*\}")
DOI = re.compile(r"(?:\bdoi\s*:\s*|\bhttps?://(?:dx\.)?doi\.org/)(10\.\d+(?:\.\d+)*/[^\s{}\\<>\"“”]+)",re.I)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def extract_tex(text):
    text = re.sub(r"(?<!\\)%[^\n]*", "", text)
    # Keep line numbers while neutralizing common literal environments.
    text = re.sub(r"\\begin\{(verbatim\*?|lstlisting|minted|comment)\}.*?\\end\{\1\}",
                  lambda m: re.sub(r"[^\n]", " ", m[0]), text, flags=re.S)
    events = list(ENV.finditer(text))
    if [m[1] for m in events] != ["begin", "end"]:
        return [], ["需一段边界明确的手写 thebibliography；不执行 TeX、不展开 \\input 或宏。"]
    start = WIDTH.match(text, events[0].end())
    if not start:
        return [], ["无法定位 thebibliography 的宽度参数。"]
    body = text[start.end():events[1].start()]
    items = list(ITEM.finditer(body))
    warnings = []
    if not items or len(re.findall(r"\\bibitem(?![A-Za-z@])",body)) != len(items):
        warnings.append("有无法静态拆分的 \\bibitem。")
    if any(r[1] is not None for r in items) and any(r[1] is None for r in items):
        warnings.append("显式和自动标签混排，编号以编译版为准。")
    if re.search(r"\\(?:input|include|if[a-zA-Z@]*|else|fi|begin|end|catcode|verb\*?)(?![a-zA-Z@])",body):
        warnings.append("书目含宏展开、条件或外部文件；需要提供渲染版或人工拆分。")
    if any(n > 1 for n in Counter(m[2] for m in items).values()):
        warnings.append("发现重复引用键，需确认实际书目。")
    rows = []
    for i, item in enumerate(items):
        raw = body[item.end():items[i+1].start() if i+1 < len(items) else len(body)].strip()
        line = text.count("\n", 0, start.end()+item.start())+1
        # Optional author–year labels are not numeric display numbers.
        number = item[1].strip() if item[1] and item[1].strip().isdecimal() else None
        rows.append({"key":item[2],"number":number,"entry":raw,"location":f"第 {line} 行"})
    labels = [r["number"] for r in rows if r["number"] is not None]
    if len(set(labels)) != len(labels):
        warnings.append("发现重复数字标签。")
    return rows,warnings


def pdf_lines(page, flags):
    lines = []
    for block in page.get_text("dict", flags=flags)["blocks"]:
        for line in block.get("lines", ()):
            t = "".join(span["text"] for span in line["spans"]).strip()
            if t:
                x,y,right,bottom = line["bbox"]
                lines.append((x,y,right,bottom,t))
    return lines


def ordered(lines, midpoint, columns):
    left = [l for l in lines if l[2] <= midpoint]
    right = [l for l in lines if l[0] >= midpoint]
    across = [l for l in lines if l[0] < midpoint < l[2]]
    # Prefer two columns only when both halves form substantial runs; a centered heading may span.
    # Flush each band around spanning lines rather than dropping a centered section header.
    use_two = columns == "2" or columns == "auto" and len(left)>=3 and len(right)>=3 and len(across)<=3
    if not use_two:
        return sorted(lines,key=lambda l:(l[1],l[0]))
    out, floor = [], float("-inf")
    for line in sorted(across,key=lambda l:l[1]) + [None]:
        roof = line[1] if line else float("inf")
        for side in (left,right):
            out.extend(sorted((l for l in side if floor<=l[1]<roof),key=lambda l:(l[1],l[0])))
        if line:
            out.append(line)
        floor = roof
    return out


def extract_pdf_pages(pages, columns):
    heading_count, active, ended, rows, warnings = 0,False,False,[],[]
    for page_no, width, height, lines in pages:
        if ended:
            if any(HEADING.fullmatch(unicodedata.normalize("NFKC", l[4])) for l in lines):
                warnings.append("文档有多处参考文献标题；未自动合并。")
            continue
        for x,y,right,bottom,t in ordered(lines,width/2,columns):
            text = unicodedata.normalize("NFKC",t)
            if HEADING.fullmatch(text):
                heading_count += 1
                if active:
                    warnings.append("发现多个书目标题，需人工确认范围。")
                active = True
                continue
            if not active:
                continue
            if STOP.fullmatch(text):
                ended = True
                break
            if text.isdecimal() and (y < height*.06 or bottom > height*.94):
                continue
            if text.startswith("[") and text.endswith("]") and not LABEL.match(text):
                warnings.append(f"PDF 第 {page_no} 页有未识别的方括号标签。")
            if m := LABEL.match(text):
                # NFKC is for the label only; preserve original author/title characters.
                raw = re.split(r"[\]］]",t,maxsplit=1)[-1].strip()
                rows.append({"key":None,"number":m[1],"entry":raw,"location":f"PDF 第 {page_no} 页"})
            elif rows:
                prev = rows[-1]
                prev["entry"] += "\n"+t
                if not prev["location"].endswith(f"第 {page_no} 页"):
                    prev["location"] = prev["location"].split("至",1)[0] + f"至第 {page_no} 页"
            else:
                warnings.append(f"PDF 第 {page_no} 页在首个标号前存在未归属文字。")
        if active and not ended and not lines:
            warnings.append(f"PDF 第 {page_no} 页无可读文本，不能排除缺页。")
    if not heading_count or not rows:
        warnings.append("未识别到带编号的文本书目；扫描件、无编号或非标准排版请提供 .bib 或粘贴书目。")
    elif [int(r["number"]) for r in rows] != list(range(1,len(rows)+1)):
        warnings.append("书目编号不连续、重复或顺序异常；需逐页确认。")
    return rows,list(dict.fromkeys(warnings))


def extract_pdf(path, columns):
    try:
        import pymupdf
    except ImportError as exc:
        raise ValueError("PDF 提取需要可导入 pymupdf 的解释器；可改交 .bib 或手写 .tex。") from exc
    with pymupdf.open(path) as doc:
        if doc.needs_pass:
            raise ValueError("PDF 加密；请提供可读版本。")
        flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES
        return extract_pdf_pages(((i,p.rect.width,p.rect.height,pdf_lines(p,flags))
                                  for i,p in enumerate(doc,1)),columns)


def plan(path, style, count, columns):
    sha = digest(path.read_bytes())
    pdf = path.suffix.lower() == ".pdf"
    if pdf:
        extracted,warnings = extract_pdf(path,columns)
    elif path.suffix.lower() == ".tex":
        extracted,warnings = extract_tex(path.read_text(encoding="utf-8-sig"))
    else:
        raise ValueError("这里只接收可搜索 PDF 或含手写 thebibliography 的 .tex；.bib 用增量入口。")
    if any(not r["entry"].strip() or "\ufffd" in r["entry"] for r in extracted):
        warnings.append("有空条目或解码替换符；请核对原文。")
    known = count is not None
    if not known:
        warnings.append("未与原稿目视确认总数和条目边界。")
    elif count != len(extracted):
        warnings.append(f"目视数量 {count} 与拆分数量 {len(extracted)} 不符。")
    rows = []
    for i, e in enumerate(extracted,1):
        doi_values = list(dict.fromkeys(m.rstrip(".,;。") for m in DOI.findall(e["entry"])))
        # PDF and rendered TeX punctuation are ambiguous; multiple identifiers must be reviewed.
        blockers = ["提取待确认"] if warnings else []
        if len(doi_values)>1:
            blockers.append("条目含多个 DOI，需人工确认")
        fields = {"doi":doi_values[0]} if len(doi_values)==1 else {}
        # Sequence IDs cannot collide; keys are displayed independently.
        kid = f"ref-{i}" if not e["key"] else f"ref-{i}:{e['key']}"
        rows.append(e | {"id":kid,"fingerprint":digest(compact_json([sha,e,i]).encode("utf-8")),
                         "blockers":blockers,"fields":fields,"kind":None,"field_signatures":{}})
    if digest(path.read_bytes()) != sha:
        raise ValueError("源文件在读取期间发生变化，请重新提取。")
    return {"source":path.name,"source_sha256":sha,"style":style or "样式未指定",
            "style_key":style or "", "expected":count if known and count>=len(rows) else None,
            "extraction_confirmed":known and bool(rows) and not warnings,
            "warnings":warnings,"rows":rows}


def report_payload(data, decisions, today):
    source_rows = data["rows"]
    ids = {row["id"] for row in source_rows}
    by_id = {}
    if decisions is not None:
        if not isinstance(decisions,dict) or decisions.get("example") is not False or not isinstance(decisions.get("rows"),list):
            raise ValueError("核验输入须为 example:false 和 rows 数组。")
        for row in decisions["rows"]:
            if not isinstance(row,dict) or not isinstance(row.get("id"),str) or row["id"] not in ids or row["id"] in by_id:
                raise ValueError("核验记录有未知或重复 ID；请以本轮 plan 为准。")
            if any(k in row for k in ("generate","outputs","output_checked","binding_verified")):
                raise ValueError("文稿书目入口仅审计，不提供可复制成品。")
            by_id[row["id"]] = row
    out = []
    for row in source_rows:
        common = {k:row[k] for k in ("id","key","number","location")}
        raw = row["entry"]
        short = " ".join(raw.split())
        common["input_text"] = raw
        common["entry"] = short if len(short)<=120 else short[:120]+"…"
        if row["id"] in by_id:
            dec = validate_row(by_id[row["id"]],row,data["style_key"],bool(data["style_key"]),today,data["style"])
            if dec["verified_record"]:
                common["entry"] = dec["verified_record"]["fields"]["title"]
            out.append(common | {k:dec[k] for k in ("facts","style","identity","sources","checks","checked_on","style_review")} |
                       {"binding_verified":bool(dec["verified_record"]),"verified_record":dec["verified_record"],
                        "priority":0 if dec["facts"]=="冲突" else 1 if dec["checks"] else 4})
        else:
            out.append(common | {"facts":"待证","style":"未审","identity":"","sources":[],"priority":2,
                                 "checks":[{"field":"提取待确认","action":"、".join(row["blockers"])}]
                                 if row["blockers"] else []})
    return {"example":False,"title":"参考文献核查","scope":data["source"],"standard":data["style"],
            "date":today.isoformat(),"expected":data["expected"],"rows":out,
            "coverage_warning":"；".join(data["warnings"]),
            "limits":["只审格式、文献／DOI与书目字段；不核正文论断、不重新编译、不使用 OCR。",
                      "提取待确认时不放行；手写 LaTeX 无显式数字标签时只显示原引用键。"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("plan","report"))
    p.add_argument("input",type=Path)
    p.add_argument("--count",type=int,help="目视确认的书目总数；同时逐条检查过边界")
    p.add_argument("--columns",choices=("auto","1","2"),default="auto")
    add_style_options(p)
    p.add_argument("--decisions",type=Path,help="report：逐条正式取证后的 JSON")
    p.add_argument("--patch",help="report：输出供 apply_patch 使用的新文件补丁")
    a = p.parse_args()
    if (a.count is not None and a.count < 1) or (a.action=="plan" and (a.decisions or a.patch)):
        p.error("count 须为正整数；decisions、patch 仅用于 report。")
    try:
        data = plan(a.input,selected_style(a) or "",a.count,a.columns)
        if a.action=="plan":
            print(compact_json(data))
        else:
            decisions = json.loads(a.decisions.read_text(encoding="utf-8-sig")) if a.decisions else None
            html = render_html(report_payload(data,decisions,date.today()))
            print(as_patch(a.patch,html) if a.patch else html)
    except (OSError, ValueError, RuntimeError) as exc:
        p.exit(2,f"{exc}\n")


if __name__ == "__main__":
    main()
