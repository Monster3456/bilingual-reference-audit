"""The two opt-in generic styles; never infer one from a cited work."""

PROFILES = {
    "zh-thesis": "中文毕业设计｜GB/T 7714—2025（顺序编码；通用核查）",
    "en-paper": "英文写作｜IEEE（通用核查）",
}


def add_style_options(parser):
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--profile", choices=tuple(PROFILES),
                       help="zh-thesis: 中文毕业设计；en-paper: 英文写作")
    group.add_argument("--style", help="明确指定的书目样式（含版次）")


def selected_style(args):
    return PROFILES[args.profile] if args.profile else (args.style or "").strip() or None


def format_review_gap(decision, profile):
    """Gate generic verdicts on recorded evidence, not on a selected profile alone."""
    verdict = decision.get("style")
    if profile not in PROFILES.values() or verdict not in ("符合", "须改"):
        return ""
    sources = decision.get("sources") or []
    if not isinstance(sources, list) or not any(
        isinstance(s, dict) and s.get("kind") == "格式依据" and
        isinstance(s.get("where"), str) and s["where"].strip() for s in sources
    ):
        return "需记录适用的格式依据与条款"
    review = decision.get("style_review")
    if not isinstance(review, dict) or not isinstance(review.get("where"), str) or not review["where"].strip():
        return "需注明实际核看的条目位置"
    checks = decision.get("checks")
    has_style_diff = isinstance(checks, list) and any(
        isinstance(c, dict) and c.get("group") == "样式" for c in checks
    )
    if verdict == "符合" and review.get("medium") not in ("pdf", "rendered-text"):
        return "只有源书目或模板，未看到成稿条目，不得标格式符合"
    if verdict == "符合" and has_style_diff:
        return "存在样式差异，不能同时标格式符合"
    if verdict == "须改":
        if review.get("medium") not in ("pdf", "rendered-text", "source"):
            return "需说明格式问题见于成稿或源文件"
        if not has_style_diff:
            return "格式须改需要至少一条样式差异"
    return ""
