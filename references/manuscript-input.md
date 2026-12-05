# PDF／手写 LaTeX：从原稿书目到报告

适用：可选中文本、以 `References`／`参考文献` 等独立标题起始、用方括号数字标号的 PDF（单栏或常见双栏）；或一段边界明确的 `thebibliography`。默认只检查书目，不查正文、不写回。PDF 用可导入 `pymupdf` 的解释器，手写 LaTeX 只用标准库；无 OCR、TeX 编译或宏展开。PDF 的原始字符、分词断行、姓氏变音符均须对照页面，不从抽取文字推断格式。

```text
<PY> scripts/manuscript_refs.py plan paper.pdf --profile en-paper
<PY> scripts/manuscript_refs.py plan paper.pdf --profile en-paper --columns 2 --count 12
<PY> scripts/manuscript_refs.py report paper.pdf --profile en-paper --columns 2 --count 12 --decisions decisions.json --patch audit.html
```

中文毕业设计改用 `--profile zh-thesis`；已有明确规范时，用 `--style "规范及版次"` 代替。按[格式路由](styles.md)选择，不要求用户提供校规。

1. **先提取后目视。** 第一条只定位条目、原编号／键、原文和页码／行号，不代表覆盖完成。对照打印版逐条核编号、边界及标点，确认后才传 `--count`；该值是目视核对的结果，不从脚本自己的提取总数倒填。双栏自动排序不准时可显式指定 `--columns 1` 或 `2`；不要拿排序补造编号。LaTeX 无显式数字标签时保留键，不猜编译编号。漏页、扫描件、无法识别的书目类型、重复／跳号或任何无法确认边界时，保留「提取待确认」，请用户给 `.bib`、渲染书目或核对过的文本。
2. **逐条取证。** 第二条的 `id`、`fingerprint`、`style_key` 与实际来源绑定；沿用[增量核查的记录结构](incremental.md#2-入账与续跑)：`{"example":false,"rows":[...]}`。逐条附 `checked_on`、`facts`、`style`、`identity`、`sources`、`checks`；已核验或已确认更正额外给 `verified_record`，采用 DOI 时附 `doi` 和精确登记定位。自带 DOI 指向别篇时标冲突；作者或题名须更正时写清原值与适用版官网值。文本作者名是手工与来源逐字段比较，脚本不替代该判断。不因一次搜索为空就判「虚构」。
3. **复用精简 HTML。** 用与 `plan` 相同的输入、样式、栏数和目视总数出 `report`。可不传 `--decisions` 查看未审状态、覆盖差异和定位；通过的依据来自逐条决策，不沿用旧 PDF 的记录。仅出报告，不提供修订文本复制入口。若总数未知，显示「已列入 x / 待确认」，不会写成全覆盖。

`.bib` 批量和重复核查继续用[证据台账入口](incremental.md)，不要尝试把 PDF 文本当 BibTeX 直接放行。
