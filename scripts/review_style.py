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
