"""Store adjudicated evidence separately from registry metadata."""

from collections import Counter
from datetime import date
import json
import sqlite3
from urllib.parse import urlsplit

from bib_repair import valid_fixes
from citation_binding import SCHEMA, arxiv_url, bound_outputs, input_conflicts, registry_matches, validate_canonical
from lookup_doi import doi_key, parse_doi
from review_style import format_review_gap


FACTS = {"已核验·DOI","已核验·非DOI","须更正","需选版","待证","冲突"}
STYLES = {"符合","须改","未定","未审"}
VERIFIED = {"已核验·DOI","已核验·非DOI"}
STABLE = VERIFIED | {"须更正"}
SOURCE_KINDS = {"正式来源","注册记录","格式依据","线索","本地材料"}
GROUPS = {"身份","署名","版本","书目信息","样式"}
TTL_DAYS = 30


def nonblank(s):
    return isinstance(s,str) and bool(s.strip())


def url_ok(url):
    if not isinstance(url,str) or any(c.isspace() or ord(c)<32 for c in url):
        return False
    try:
        u = urlsplit(url)
        return u.scheme in {"https","http"} and bool(u.hostname) and u.username is None
    except ValueError:
        return False


def day(text):
    if not isinstance(text,str):
        raise ValueError("核验日期必须为 YYYY-MM-DD")
    d = date.fromisoformat(text)
    if d.isoformat() != text:
        raise ValueError("核验日期必须为 YYYY-MM-DD")
    return d


def input_dois(fields):
    values = [fields["doi"]] if fields.get("doi") else []
    url = fields.get("url","")
    try:
        if urlsplit(url).hostname in {"doi.org","dx.doi.org"}:
            values.append(url)
    except ValueError:
        pass
    return values


def validate_row(dec, row, style_key, style_known, today, profile=None):
    key = row["id"]
    bad = lambda reason: ValueError(f"{key}: {reason}")
    if dec.get("fingerprint") != row["fingerprint"]:
        raise bad("输入指纹不符；先重新生成复查队列")
    if dec.get("style_key") != style_key:
        raise bad("当前样式口径与核验记录不同")
    checked = day(dec.get("checked_on"))
    if checked > today:
        raise bad("核验日期未到")
    fact, style = dec.get("facts"),dec.get("style")
    if fact not in FACTS or style not in STYLES:
        raise bad("无效的事实／样式状态")
    if style == "符合" and not style_known:
        raise bad("样式未指定，不得标符合")
    if row["blockers"] and (fact in STABLE or style == "符合" or dec.get("outputs") or dec.get("generate")):
        raise bad("先解决 " + "、".join(row["blockers"]))
    identity, sources, checks = dec.get("identity"),dec.get("sources"),dec.get("checks")
    if not isinstance(identity,str) or not isinstance(sources,list) or not isinstance(checks,list):
        raise bad("identity、sources、checks 类型有误")
    if any(not isinstance(s,dict) or s.get("kind") not in SOURCE_KINDS or not nonblank(s.get("label"))
           or not nonblank(s.get("where")) or (s.get("url") and not url_ok(s["url"])) for s in sources):
        raise bad("来源应标类型、名称、证据位置；链接仅 HTTP(S)")
    if any(not isinstance(c,dict) or c.get("group") not in GROUPS
           or any(not isinstance(c.get(k),str) for k in ("field","input","evidence","action"))
           or not nonblank(c["field"]) or not nonblank(c["action"]) for c in checks):
        raise bad("差异项应有 group、field、input、evidence、action")
    if (fact not in VERIFIED or style == "须改") and not checks:
        raise bad("未通过的项目必须记录原因或动作")
    if gap := format_review_gap(dec, profile):
        raise bad(gap)
    canonical = None
    if fact in STABLE:
        if not nonblank(identity) or not any(s["kind"]=="正式来源" for s in sources):
            raise bad("需有身份／版本及已读正式来源，注册记录不能单独放行")
        supplied = input_dois(row["fields"])
        doi = dec.get("doi")
        if fact == "已核验·DOI" or doi or supplied:
            if not nonblank(doi) or not any(s["kind"]=="注册记录" for s in sources):
                raise bad("采用 DOI 时需提供精确标识与注册记录（或规则允许的路由）")
            confirmed = doi_key(parse_doi(doi))
            if fact == "已核验·DOI" and any(confirmed != doi_key(parse_doi(v)) for v in supplied):
                raise bad("确认的 DOI 与源字段不同；应先标须更正或冲突")
            if fact == "已核验·非DOI":
                raise bad("有 DOI 时不得标作非 DOI 已核验")
            if not any(s["kind"]=="注册记录" and registry_matches(s,doi) for s in sources):
                raise bad("注册记录 URL 未指向确认的 DOI")
        try:
            canonical=validate_canonical(dec.get("verified_record"),doi)
            archive=arxiv_url(canonical["fields"].get("url",""))
            if archive and not any(s["kind"]=="正式来源" and arxiv_url(s.get("url") or "")==archive for s in sources):
                raise ValueError("缺指向所引 arXiv 版本的正式来源")
            if fact in VERIFIED and (diff:=input_conflicts(row,canonical)):
                raise ValueError("原条目与核实字段冲突，应标须更正或需选版："+ "、".join(diff))
        except ValueError as exc:
            raise bad(str(exc)) from exc
    outputs = dec.get("outputs",{})
    generate = dec.get("generate",[])
    if not isinstance(outputs,dict) or not isinstance(generate,list):
        raise bad("outputs 须为对象，generate 须为数组")
    if outputs or generate:
        if fact not in STABLE or dec.get("output_checked") is not True or not style_known:
            raise bad("须基于可指向的同版证据并确认成品样式，才能提供可复制文本")
        try:
            outputs = bound_outputs(outputs,row["key"],canonical,profile,generate)
        except ValueError as exc:
            raise bad(str(exc)) from exc
    return {k:dec[k] for k in ("fingerprint","style_key","checked_on","facts","style","identity","sources","checks")} | {
        "outputs":outputs,"doi":dec.get("doi"),"verified_record":canonical,"binding_schema":SCHEMA,
        "field_signatures":row["field_signatures"],"style_review":dec.get("style_review")}


def saved(connection, project):
    if connection is None:
        return {}
    exists = connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='reference_evidence_v1'").fetchone()
    if not exists:
        return {}
    return {key:json.loads(raw) for key,raw in connection.execute(
        "SELECT row_id, decision FROM reference_evidence_v1 WHERE workspace=?", (project["namespace"],))}


def record(connection, project, payload, today, ttl=TTL_DAYS):
    decisions = payload.get("rows") if isinstance(payload,dict) and payload.get("example") is False else None
    if not isinstance(decisions,list) or not decisions or any(not isinstance(v,dict) for v in decisions):
        raise ValueError("期待 example:false 和非空 rows；演示数据不可入账")
    targets = {e["id"]:e for e in project["rows"]}
    validated = {}
    previous = saved(connection,project) if any(v.get("mode")=="style" for v in decisions) else {}
    for delta in decisions:
        key = delta.get("id")
        if not nonblank(key) or key not in targets or key in validated:
            raise ValueError(f"条目未选中、键重复或无效：{key}")
        if delta.get("mode")=="style":
            if "fix_fields" in delta:
                raise ValueError(f"{key}: 样式复查不能批准事实更正")
            old = previous.get(key)
            if (not old or old["facts"] not in STABLE or
                old.get("binding_schema")!=SCHEMA or not old.get("verified_record") or
                old["fingerprint"]!=targets[key]["fingerprint"] or
                not 0 <= (today-day(old["checked_on"])).days < ttl):
                raise ValueError(f"{key}: 样式复查需要尚有效且同一输入的事实证据")
            edits = delta.get("checks", [])
            if not isinstance(edits,list) or any(not isinstance(v,dict) or v.get("group")!="样式" for v in edits):
                raise ValueError(f"{key}: 样式复查只接受样式差异")
            style_sources = delta.get("sources", [])
            if not isinstance(style_sources,list) or any(
                not isinstance(v,dict) or v.get("kind")!="格式依据" for v in style_sources
            ):
                raise ValueError(f"{key}: 样式复查的来源仅接受格式依据")
            delta = {**old,
                     **{k:delta.get(k) for k in ("fingerprint","style_key","style","output_checked")},
                     "outputs":delta.get("outputs",{}),
                     "generate":delta.get("generate",[]),
                     "style_review":delta.get("style_review"),
                     "sources":[s for s in old["sources"] if s["kind"]!="格式依据"]+style_sources,
                     "checks":[c for c in old["checks"] if c["group"]!="样式"]+edits}
            if delta.get("bib_sha256")!=targets[key].get("bib_sha256"):
                delta.pop("fix_fields",None)
        checked = validate_row(delta,targets[key],project["style_key"],project["style_known"],today,project["style"])
        validated[key] = checked | valid_fixes(checked | {k:delta[k] for k in ("fix_fields","bib_sha256") if k in delta},
                                              targets[key])
    # Validate the whole batch before adopting any verdict.
    with connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS reference_evidence_v1 (
            workspace TEXT NOT NULL, row_id TEXT NOT NULL, decision TEXT NOT NULL,
            PRIMARY KEY(workspace,row_id))""")
        connection.executemany("INSERT OR REPLACE INTO reference_evidence_v1 VALUES(?,?,?)",
                               [(project["namespace"], k, json.dumps(v,ensure_ascii=False))
                                for k,v in validated.items()])
    return len(validated)


def reconcile(project, prior, today, ttl=TTL_DAYS, fresh=False):
    out = []
    for r in project["rows"]:
        old = prior.get(r["id"])
        why = None
        if r["blockers"]:
            why = "输入结构待处理"
        elif fresh:
            why = "明确要求重新核验"
        elif not old:
            why = "尚无证据"
        elif old["fingerprint"] != r["fingerprint"]:
            why = "书目字段或来源文件有变化"
            if old.get("field_signatures"):
                previous, current = old["field_signatures"],r["field_signatures"]
                r = dict(r,changed_fields=sorted(k for k in previous.keys()|current.keys()
                                                  if previous.get(k)!=current.get(k)))
        elif not 0 <= (today-day(old["checked_on"])).days < ttl:
            why = "证据过期或日期无效"
        elif old.get("binding_schema")!=SCHEMA or (old["facts"] in STABLE and not old.get("verified_record")):
            why = "旧记录缺结构化核实字段"
        elif old["facts"] not in STABLE:
            why = "事实仍待确认"
        if (why in (None, "事实仍待确认") and old["style_key"] == project["style_key"] and
            format_review_gap(old, project["style"])):
            # Older style decisions may lack rendered evidence. Preserve independently verified facts.
            old = without_style(old)
        if why == "旧记录缺结构化核实字段":
            keep = dict(old,facts="待证",style="未审",outputs={},verified_record=None)
            out.append((r,keep,why))
        elif why and why != "事实仍待确认":
            out.append((r, None, why))
        elif why:
            keep = dict(old,outputs={})
            if old["style_key"] != project["style_key"]:
                keep = without_style(keep)
            out.append((r, keep, why))
        elif (problem := check_saved_binding(project,r,old,today)):
            keep = dict(old,facts="待证",style="未审",outputs={},
                        checks=[*old["checks"],{"group":"身份","field":"台账校验","input":"",
                                                "evidence":problem,"action":"重查核实字段与证据。"}])
            out.append((r,keep,"台账未通过一致性复核"))
        elif old["style_key"] != project["style_key"]:
            # Sources and bibliographic decisions remain valid under a new rendering policy.
            out.append((r, without_style(old), "仅样式口径变化"))
        elif old["style"] in ("未定","未审"):
            out.append((r, old, "样式待确认"))
        else:
            out.append((r, old, "沿用既有证据"))
    return out


def without_style(decision):
    return dict(decision, style="未审", outputs={}, style_review=None,
                checks=[c for c in decision["checks"] if c["group"]!="样式"],
                sources=[s for s in decision["sources"] if s["kind"]!="格式依据"])


def check_saved_binding(project,row,old,today):
    try:
        same_style = old["style_key"]==project["style_key"]
        d = dict(old,style_key=project["style_key"],output_checked=True)
        if not same_style:
            d.update(style="未审",outputs={})
        validate_row(d,row,project["style_key"],project["style_known"],today,project["style"])
    except (ValueError,KeyError,TypeError) as exc:
        return str(exc)
    return ""


def summary(rows, sample):
    counts = Counter(reason for _,_,reason in rows)
    return {"counts":dict(counts), "to_review_examples":
            [queue_item(r,why) for r,_,why in rows if why!="沿用既有证据"][:sample]}


def queue_item(row, reason):
    out = {"id":row["id"],"reason":reason}
    if row.get("changed_fields"):
        out["changed_fields"] = row["changed_fields"]
    return out
