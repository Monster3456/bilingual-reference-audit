---
name: bilingual-reference-audit
description: 给题名、DOI、出版链接或一篇 PDF，核实后生成当前稿件可粘贴的中文或英文引文（文本、BibTeX 或 LaTeX）；也检查 PDF、LaTeX、BibTeX 的格式、文献与 DOI 真伪及书目字段。Use for scholarly reference verification, drafting, and formatting.
---

# 中英文参考文献

- **检查：** 只交一份 HTML，不改原稿。默认只判三件事：**格式、文献真伪／DOI 是否对得上、作者题名等字段**。通过条目一行结论；异常写要改什么或缺什么证据。即使提供整篇 PDF，也不默认评判正文论断、算法或实验。明确要求时才查[正文对应或论断](references/manuscripts.md)。
- **引用一篇作品：** 给题名、DOI、出版链接或待引作品的 PDF，走[单条引文](references/single-reference.md)。只交目标稿件需要的一种格式；作品或样式不明时只问关键的一项。明确说「检查 PDF 的参考文献」才提取表尾并出 HTML。
- **准备入库：** 用户给一个 DOI／出版链接并要「加进文献库」或「查有没有、给引用键」时，走[单条引用入库](references/citation-intake.md)。复用旧键、给新增 BibTeX，或指出冲突；这个入口只读、不出 HTML。
- **完善、补写、转格式：** 直接交所需引文、BibTeX 或 LaTeX；只有明确授权才写回。要先查后改时，报表与成品分开。
- **修订 `.bib`：** 走[字段级修订](references/bib-repair.md)预览有正式证据的同版更正。只有用户看到预览后明确说「应用这次修订」，才复验并用编辑工具写入明确指定的单份 `.bib`。旧预览失效就停；不重写整库、不改正文。只要求检查时仍只交 HTML。
- **放行：** 先锁定作品和版本。逐条读正式来源或同版存档，有 DOI 再精确对照注册记录；核完整署名及原序、题名、载体、版本、出版年和定位字段。DOI 可跳转、标题相似或仅注册匹配都不算通过；未找到是「待证」，DOI 指向别篇是「冲突」，都不冒充已核验。不猜补字段，不按文稿语言猜样式。
- **批量入口：** `.bib` 用[增量核查](references/incremental.md)；带编号的文本 PDF 或手写 `thebibliography` 用[文稿书目提取](references/manuscript-input.md)。先确认提取数量与边界，后核证据。缺项默认不导出整库。

按需读：[交付](references/delivery.md)（检查必读）｜[证据](references/verification.md)｜[样式](references/styles.md)｜[批量](references/batch.md)｜[特殊类型](references/source-types.md)｜[IEEE／哈工大对照范例](references/ieee-hit-examples.md)｜[其他范例](references/examples.md)。单条无需读取批量规则或整套范例。
