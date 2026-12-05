#!/usr/bin/env python3
"""Plan, save, and deliver an incremental bibliography review."""

import argparse
from contextlib import closing, nullcontext
from datetime import date
import json
from pathlib import Path
import re
import sqlite3
import sys

from bib_repair import bind_preview, prepare_apply
from evidence_ledger import TTL_DAYS, queue_item, record, reconcile, saved, summary
from project_input import load_project
from review_style import add_style_options, selected_style


TEMPLATE = Path(__file__).resolve().parents[1]/"assets"/"audit-report.html"
DATA = re.compile(r'(<script type="application/json" id="audit-data">).*?(</script>)', re.S)
RISK = {"身份":0,"署名":0,"版本":0,"书目信息":1,"样式":3}


def compact_json(data):
    return json.dumps(data,ensure_ascii=False,separators=(",",":"))


def render_json(project, todo, today):
    rows = []
    for r, d, why in todo:
        fields = r["fields"]
        if d is None:
            d = {"facts":"冲突" if r["blockers"] else "待证","style":"未审",
                 "identity":fields.get("doi",""),"checked_on":"","sources":[],"outputs":{},
                 "checks":[{"group":"身份","field":"输入结构","input":"、".join(r["blockers"]),
                            "evidence":"","action":"先解决输入冲突，再核验。"}] if r["blockers"] else []}
        checks = sorted(d["checks"],key=lambda c:RISK[c["group"]])
        priority = min((RISK[c["group"]] for c in checks),default=4)
        changed = r.get("changed_fields",[])
        if (d["facts"] in ("冲突","需选版") or r["blockers"] or
            {"doi","url","author","title","version"} & set(changed)):
            priority = 0
        elif why not in ("沿用既有证据","仅样式口径变化","样式待确认"):
            priority = min(priority,2)
        elif why in ("仅样式口径变化","样式待确认"):
            priority = min(priority,3)
        rows.append({"id":r["id"],"number":r["number"],"entry":fields.get("title") or r["key"],
                     "identity":d["identity"],"facts":d["facts"],"style":d["style"],
                     "checks":checks,"sources":d["sources"],"outputs":d["outputs"],
                     "binding_verified":bool(d.get("verified_record") and d.get("binding_schema")),
                     "verified_record":d.get("verified_record"),
                     "output_checked":bool(d["outputs"] and d.get("verified_record")),
                     "checked_on":d["checked_on"],"review_reason":why,"priority":priority,
                     "style_review":d.get("style_review"),
                     "changed_fields":changed,
                     "location":f"{r['display_file']}:{r['line']}" if r["line"] else r["display_file"]})
    if len({r["id"] for r in rows}) != len(project["rows"]) or len(rows) != len(project["rows"]):
        raise ValueError("报表覆盖数或唯一键不匹配")
    rows.sort(key=lambda r:(r["priority"],int(r["number"]) if r["number"] else float("inf"),r["id"]))
    desc = ("正文显式引用" if project["scope"]=="cited" else "书目")
    return {"example":False,"title":"参考文献核查","scope":"、".join(project["biblio"])+
            f"｜{desc}：本次选中 {len(rows)} 条，书目共 {project['total_bib']} 条",
            "standard":project["style"],"date":today.isoformat(),"expected":len(rows),
            "limits":["未执行 TeX 编译；只看 .bib 不能核定成稿格式。不核正文论断。"]+project["warnings"],"rows":rows}


def render_html(payload, template=None):
    if payload.get("example") is not False:
        raise ValueError("正式报告不能使用演示数据")
    encoded = compact_json(payload)
    for char in "<>&":
        encoded = encoded.replace(char, f"\\u{ord(char):04x}")
    html = TEMPLATE.read_text(encoding="utf-8") if template is None else template
    html, n = DATA.subn(lambda m:m[1]+"\n"+encoded+"\n"+m[2], html)
    if n != 1:
        raise ValueError("HTML 必须有且只有一个 audit-data 插槽")
    return html


def improved(todo, kind):
    built, missing = [], []
    for r,d,why in todo:
        text = d["outputs"].get(kind) if d and d.get("verified_record") else None
        if text:
            built.append(text.strip())
        else:
            missing.append({"id":r["id"],"reason":
                            "无该格式的已审成品" if why=="沿用既有证据" else why})
    return "\n\n".join(built),missing


def improve_delivery(todo, kind, allow_partial=False):
    body, missing = improved(todo,kind)
    total=len(todo)
    count=total-len(missing)
    if not missing and body:
        return 0,body,None
    state="部分完成" if count else "无可交付结果"
    status={"状态":state,"已核定成品":count,"请求数":total,"未输出":missing,
            "可整库替换":False,"已输出部分":bool(count and allow_partial)}
    if count and allow_partial:
        lines=[f"部分结果（{count}/{total}）；不可替换原库。"]
        lines.extend(f"缺项 {m['id']}：{m['reason']}" for m in missing)
        prefix="% " if kind in {"bibtex","latex"} else ""
        body="\n".join(prefix+" ".join(line.splitlines()) for line in lines)+"\n\n"+body
    else:
        body=""
    return (4 if count else 3), body, status


def as_patch(path, html):
    if not path or path.startswith("***") or any(ord(c)<32 for c in path):
        raise ValueError("补丁路径无效")
    if Path(path).exists():
        raise ValueError("报告目标已存在；请选新路径，避免覆盖")
    return "*** Begin Patch\n*** Add File: "+path+"\n"+"\n".join("+"+line for line in html.splitlines())+"\n*** End Patch"


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("plan","record","report","improve","repair-preview","repair-apply"))
    x = p.add_mutually_exclusive_group()
    x.add_argument("--project",type=Path,help="main .tex or project directory (default: cwd)")
    x.add_argument("--bib",type=Path,help="explicit bibliography without project discovery")
    p.add_argument("--bbl",type=Path)
    p.add_argument("--scope",choices=("all","cited"),default="all")
    p.add_argument("--key",action="append",default=[])
    add_style_options(p)
    p.add_argument("--ledger",type=Path,default=Path(".reference-audit.sqlite"))
    p.add_argument("--fresh",action="store_true",help="force a new fact check; used by plan/report")
    p.add_argument("--ttl",type=int,default=TTL_DAYS)
    p.add_argument("--sample",type=int,default=4)
    p.add_argument("--queue",action="store_true",help="show only nonreusable keys in plan")
    p.add_argument("--decisions",default="-",help="JSON file or stdin for record")
    p.add_argument("--patch",help="report or repair-preview as an apply_patch Add File payload")
    p.add_argument("--kind",choices=("text","bibtex","latex"),default="text",help="improve output")
    p.add_argument("--allow-partial",action="store_true",help="allow marked, nonreplacement partial output")
    p.add_argument("--against",type=Path,help="repair: compare with the exact preview JSON saved before confirmation")
    p.add_argument("--target",type=Path,help="repair-apply: exact .bib receiving the approved fixes")
    p.add_argument("--confirm",action="store_true",help="repair-apply only after the user approves this preview")
    a = p.parse_args()
    if a.ledger.suffix.lower()!=".sqlite" or a.ttl<1 or not 0<=a.sample<=10:
        p.error("ledger must be .sqlite; ttl >= 1; sample 0..10")
    if a.patch and a.action not in ("report","repair-preview") or a.queue and a.action!="plan":
        p.error("--patch applies only to report or repair-preview; --queue only to plan")
    if a.patch and a.action=="repair-preview" and Path(a.patch).suffix.lower()!=".json":
        p.error("A repair preview must be saved as .json")
    if a.fresh and a.action not in ("plan","report"):
        p.error("--fresh applies to plan or report")
    if a.allow_partial and a.action!="improve":
        p.error("--allow-partial applies only to improve")
    if a.against and a.action not in ("repair-preview","repair-apply"):
        p.error("--against applies only to repair-preview or repair-apply")
    if a.action=="repair-apply" and not (a.against and a.target and a.confirm):
        p.error("repair-apply requires --against PREVIEW --target FILE.bib --confirm")
    if a.action!="repair-apply" and (a.target or a.confirm):
        p.error("--target and --confirm apply only to repair-apply")
    return a


def main():
    args = parse_args()
    try:
        today = date.today()
        project = load_project(project=(args.project or Path.cwd()) if args.bib is None else None,
                               bib=args.bib,bbl=args.bbl,scope=args.scope,requested=args.key,
                               style=selected_style(args))
        if args.action=="record":
            raw = sys.stdin.read() if args.decisions=="-" else Path(args.decisions).read_text(encoding="utf-8-sig")
            payload = json.loads(raw.lstrip("\ufeff"))
            # Scripts only write the ledger; the host applies an approved source patch.
            with closing(sqlite3.connect(args.ledger)) as conn:
                print(compact_json({"saved":record(conn,project,payload,today,args.ttl),"ledger":str(args.ledger)}))
            return 0
        # All actions except record open the ledger read-only, if present.
        cx = (closing(sqlite3.connect(args.ledger.resolve().as_uri()+"?mode=ro",uri=True))
              if args.ledger.is_file() else nullcontext())
        with cx as conn:
            prior = saved(conn,project)
            todo = reconcile(project,prior,today,args.ttl,args.fresh)
        if args.action=="plan":
            output = {"main_or_bib":str(project["source"]),"bib":project["biblio"],"bbl_snapshot":project["bbl"],
                      "style":project["style"],"style_key":project["style_key"],"scope":project["scope"],
                      "selected":len(todo),"total_bib":project["total_bib"],"warnings":project["warnings"],
                      **summary(todo,args.sample)}
            if args.queue:
                output["queue"] = [queue_item(r,why) for r,_,why in todo if why!="沿用既有证据"]
            if args.key:
                output["entries"] = [{**queue_item(r,why),"fingerprint":r["fingerprint"],"input":r["input"],
                                      "bib_sha256":r.get("bib_sha256"),
                                      "blockers":r["blockers"],"evidence":d} for r,d,why in todo]
            print(compact_json(output))
        elif args.action=="report":
            rendered = render_html(render_json(project,todo,today))
            print(as_patch(args.patch,rendered) if args.patch else rendered,end="\n" if args.patch else "")
        elif args.action in ("repair-preview","repair-apply"):
            approved = json.loads(args.against.read_text(encoding="utf-8-sig")) if args.against else None
            snapshots = {}
            preview = bind_preview(project,todo,prior,args.ttl,snapshots=snapshots,ledger=args.ledger)
            if args.action=="repair-apply":
                print(compact_json(prepare_apply(preview,approved,args.target,snapshots)))
                return 0
            # Keep older snapshots usable for comparison only, never for writing.
            comparable = preview if isinstance(approved,dict) and "binding" in approved else {
                k:v for k,v in preview.items() if k!="binding"}
            if args.against and approved!=comparable:
                raise ValueError("旧预览与当前书目或核验结果不一致；停止使用旧补丁。")
            output = compact_json(preview)
            print(as_patch(args.patch,output) if args.patch else output)
        else:
            code,body,status = improve_delivery(todo,args.kind,args.allow_partial)
            if status:
                print(compact_json(status),file=sys.stderr)
            if body:
                print(body)
            return code
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(str(exc),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
