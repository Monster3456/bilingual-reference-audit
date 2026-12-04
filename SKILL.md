---
name: bilingual-reference-audit
description: 按标题查找并生成中英文参考文献，或检查 PDF、LaTeX、BibTeX 的格式、文献与 DOI 真伪、作者题名等书目字段；正文论断仅按要求检查。Use for scholarly reference verification, drafting, and formatting.
---

# 中英文参考文献

- **检查：** 只交一份 HTML，不改原稿。默认只判三件事：**格式、文献真伪／DOI 是否对得上、作者题名等字段**。通过条目一行结论；异常写要改什么或缺什么证据。即使提供整篇 PDF，也不默认评判正文论断、算法或实验。明确要求时才查[正文对应或论断](references/manuscripts.md)。
- **只给题名：** 在查引文的语境下走[按题名生成](references/title-only.md)，唯一核实才交成品；无目标样式时默认给 GB/T 7714—2025 和 IEEE 两种通用格式。
- **完善、补写、转格式：** 直接交所需引文、BibTeX 或 LaTeX；只有明确授权才写回。要先查后改时，报表与成品分开。
- **放行：** 先锁定作品和版本。逐条读正式来源或同版存档，有 DOI 再精确对照注册记录；核完整署名及原序、题名、载体、版本、出版年和定位字段。DOI 可跳转、标题相似或仅注册匹配都不算通过；未找到是「待证」，DOI 指向别篇是「冲突」，都不冒充已核验。不猜补字段，不按文稿语言猜样式。
- **批量入口：** `.bib` 用[增量核查](references/incremental.md)；带编号的文本 PDF 或手写 `thebibliography` 用[文稿书目提取](references/manuscript-input.md)。先确认提取数量与边界，后核证据。缺项默认不导出整库。

按需读：[交付](references/delivery.md)（检查必读）｜[证据](references/verification.md)｜[样式](references/styles.md)｜[批量](references/batch.md)｜[特殊类型](references/source-types.md)｜[真实范例](references/examples.md)（按文献类型查阅）。
