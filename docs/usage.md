# 使用指南：请求示例与预期结果

以下请求可直接发送到助手的对话框。示例中的文件名应换成你的文件；提到「随附」时，请同时提供所述文件或指南。仅有文献题名或 DOI 时，说明目标格式即可；有投稿或学位论文专用规范时，请附指南或指定项目中实际使用的模板。

| 场景 | 主要结果 |
|---|---|
| 根据题名或 DOI 引用一篇文献 | 可粘贴的参考文献条目和核验来源 |
| 在 LaTeX 项目中引用一篇文献 | BibTeX 与 `\cite{…}`，或用于手写书目的 `\bibitem` |
| 核查已有书目 | HTML 报告，原文件保持不变 |
| 修订已核查的 `.bib` | 先交预览，确认后只修改指定文件 |

## 1. 根据题名生成参考文献（Word）

**请求示例：英文投稿稿件**

```text
请使用 bilingual-reference-audit 核验《Constrained Policy Optimization》的 ICML 2017 会议正式版。
请按 IEEE 通用格式生成一条可粘贴到 Word 的参考文献，附核验来源，不添加文献编号。
```

**输出示例**

> J. Achiam, D. Held, A. Tamar, and P. Abbeel, “Constrained policy optimization,” in *Proc. 34th Int. Conf. Mach. Learn.*, Sydney, NSW, Australia, 2017, pp. 22–31.

核验来源：[PMLR 会议论文页面](https://proceedings.mlr.press/v70/achiam17a.html) · [同卷会议录](https://proceedings.mlr.press/v70/)。这里引用会议正式版，不使用预印本的 DOI。

**请求示例：中文学位论文**

```text
请使用 bilingual-reference-audit 核验《量子信息科技的发展现状与展望》。
请按随附的哈尔滨工业大学理工类研究生学位论文指南生成一条可粘贴到 Word 的参考文献。
请保留中文作者姓名与题名，附核验来源，不添加文献编号。
```

**输出示例**（按[范例注明的哈工大理工类指南](../references/ieee-hit-examples.md)）

> 潘建伟. 量子信息科技的发展现状与展望[J]. 物理学报, 2024, 73(1): 010301.

核验来源：[《物理学报》正式文章页面](https://wulixb.iphy.ac.cn/article/doi/10.7498/aps.73.20231795) · [Crossref DOI 登记](https://api.crossref.org/works/10.7498/aps.73.20231795)。`010301` 是文章号，不是起始页码；署名以原刊为准。若同名候选或版本无法排除，助手会先请你确认，不会给未经核实的条目。

## 2. 根据 DOI 引用文献（LaTeX 使用 `.bib`）

**请求示例**

```text
请使用 bilingual-reference-audit 核验 DOI 10.1109/TCOMM.2024.3490492，并检查 main.tex 实际使用的 .bib 文件。
若已有正确的同版条目，请返回原引用命令；若尚未收录，请提供与项目兼容的 BibTeX 条目和对应的 \cite 命令。
请附核验来源，不修改文件。
```

**预期结果：** 假设书目中已有正确条目 `xu2025maxmin`，返回 `\cite{xu2025maxmin}`，不再给重复的 BibTeX。没有收录时，才给可粘贴的条目和新引用命令；可对照[示例 `.bib`](../examples/ieee-hit/common.bib)。如果 DOI 与现有题名或版本冲突，先说明差异，不覆盖原条目。

## 3. 引用附件中的论文（LaTeX 手写书目）

**请求示例**（同时附上待引用论文的 PDF）

```text
请使用 bilingual-reference-audit 核验附件 PDF 对应的出版版本。
我的 LaTeX 稿件使用 thebibliography。请为附件这篇论文提供 IEEE 格式的 \bibitem、对应的 \cite 命令和核验来源。
不要核查附件文末的其他参考文献，也不要修改稿件。
```

**预期结果：** 一段可粘贴到 `thebibliography` 环境中的 `\bibitem` 和对应引用命令。若附件是预印本或作者稿，助手不会把它静默当作正式版。源码见 [IEEE 手写书目范例](../examples/ieee-hit/ieee-manual.tex)；使用 `.bib` 的项目改用上一节的请求，不把 `\bibitem` 放入 `.bib`。

## 4. 核查已有参考文献（HTML 报告）

**请求示例：投稿论文 PDF**

```text
请使用 bilingual-reference-audit，按随附的投稿格式指南核查附件 PDF 文末的参考文献。
请检查格式、文献是否可查、DOI 是否指向该文献，以及作者、题名和出版信息是否正确。
请保留原编号，提供带核验来源的 HTML 报告。不修改原文件，不核查正文论断。
```

**请求示例：学位论文 `.bib`**

```text
请使用 bilingual-reference-audit，按随附的学校学位论文指南核查 reference.bib 中的全部中英文条目。
请保留原引用键，提供带核验来源的 HTML 报告，不修改原文件。
规范无法确定时，请区分格式未定和书目信息错误。
```

**预期结果：** 一份 [HTML 核查报告](../assets/audit-report.html)（可下载演示并在浏览器打开）。报告分别判断格式和书目信息：有证据的错误列明原值、核实值及来源；缺证、版本不明确或 DOI 冲突的条目列入待确认。扫描版或双栏排版导致无法可靠提取时，报告会注明未覆盖范围；必要时请提供文字可选取的 PDF 或源书目。

如果已保存上一轮核查记录，可请求：「请使用 `bilingual-reference-audit` 复查 `reference.bib`，沿用上次的 `evidence.sqlite`，重点复查已变更、待确认或证据已过期的条目。请更新 HTML 报告，不修改书目。」

## 5. 预览并应用 `.bib` 修订

**第一步：预览**

```text
请使用 bilingual-reference-audit，根据本轮核验结果生成 reference.bib 的修订预览。
请列出引用键、字段、原值、核实值和来源。只更正针对同一版本且有证据支持的字段。
请保留引用键，暂不写回文件。
```

**预期结果：** 列出证据充分的字段差异和不能自动修订的条目。版本或 DOI 冲突时，不直接替换。

**第二步：确认应用。** 查看具体预览后，如同意，可发送：

```text
请应用刚才确认的修订预览，仅更新 reference.bib，不修改正文或引用键。
```

如果目标文件在预览后发生变化，助手会停止应用并重新核对，不沿用旧预览。详见[字段级修订说明](../references/bib-repair.md)。

## 附录：命令行演示（可选）

下面的 [手写 LaTeX 教学文件](../scripts/fixtures/manual/handwritten.tex) 有三条测试记录，可在 Skill 仓库根目录运行。将 `<PY>` 换成你的 Python 解释器命令或路径。

```text
<PY> scripts/manuscript_refs.py plan scripts/fixtures/manual/handwritten.tex --style IEEE --count 3
<PY> scripts/manuscript_refs.py report scripts/fixtures/manual/handwritten.tex --style IEEE --count 3 --patch demo-audit.html
```

第一个命令检查提取结果；第二个命令在未传入核验结论时输出带三条待证记录的报告补丁，不直接写入 `demo-audit.html`，也不代表文献已核验。正式运行的证据输入见[文稿书目核查](../references/manuscript-input.md)。
