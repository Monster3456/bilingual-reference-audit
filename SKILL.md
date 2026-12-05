---
name: bilingual-reference-audit
description: 核查中文毕业设计或英文稿的参考文献：检查 PDF、LaTeX、BibTeX 或粘贴书目中的文献真实性、DOI、作者题名和格式，输出 HTML。无需提供学校规范即可按通用标准开始；也可根据题名或 DOI 生成引文。Use for scholarly reference audits and drafting.
---

# 中英文参考文献

- **核查论文书目（主流程）：** 「帮我查查论文的引文」有稿件或书目时，默认核查已列条目，保留编号或键。只判三件事：**文献可否核实／DOI 是否对应、书目字段是否准确、格式是否规范**。只交一份 HTML，不改原稿。默认不查正文论断或引注关系；明确要求时走[正文对应或论断](references/manuscripts.md)。
- **自动选核查依据：** 中文毕业设计／中文学位论文默认 **GB/T 7714—2025 顺序编码制**；英文写作默认 **IEEE 通用格式**。优先采用明确适用的规则，无需另上传指南。按[格式核对表](references/format-checklist.md)逐类型核对实际条目；只见 `.bib` 或只知道样式，不判成稿格式通过。用途无法识别时只确认「中文毕业设计还是英文稿」，先核事实。见[格式路由](references/styles.md)。
- **引用一篇作品：** 明确要为题名、DOI、出版链接或附件作品本身生成条目时，走[单条引文](references/single-reference.md)，只交所需格式，不核附件文末书目。
- **准备入库：** 用户给一个 DOI／出版链接并要「加进文献库」或「查有没有、给引用键」时，走[单条引用入库](references/citation-intake.md)。复用旧键、给新增 BibTeX，或指出冲突；这个入口只读、不出 HTML。
- **完善、补写、转格式：** 直接交所需引文、BibTeX 或 LaTeX；只有明确授权才写回。要先查后改时，报表与成品分开。
- **修订 `.bib`：** 走[字段级修订](references/bib-repair.md)预览有正式证据的同版更正。只有用户看到预览后明确说「应用这次修订」，才复验并用编辑工具写入明确指定的单份 `.bib`。旧预览失效就停；不重写整库、不改正文。只要求检查时仍只交 HTML。
- **放行：** 先锁定作品和版本。逐条读正式来源或同版存档，有 DOI 再精确对照注册记录；核完整署名及原序、题名、载体、版本、出版年和定位字段。DOI 可跳转、标题相似或仅注册匹配都不算通过；未找到是「待证」，DOI 指向别篇是「冲突」，都不冒充已核验。不猜补字段，不按被引文献的语种选样式。
- **批量入口：** `.bib` 用[增量核查](references/incremental.md)；带编号的文本 PDF 或手写 `thebibliography` 用[文稿书目提取](references/manuscript-input.md)。先确认提取数量与边界，后核证据。缺项默认不导出整库。

按需读：[交付](references/delivery.md)（检查必读）｜[证据](references/verification.md)｜[样式](references/styles.md)｜[批量](references/batch.md)｜[特殊类型](references/source-types.md)｜[IEEE／哈工大对照范例](references/ieee-hit-examples.md)｜[其他范例](references/examples.md)。单条无需读取批量规则或整套范例。
