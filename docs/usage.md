# 使用指南

把论文或参考文献交给助手，说明这是**中文毕业设计**还是**英文写作**，就可以开始。你不用先找格式规范。报告会注明本次按什么标准查，也会说清楚哪些地方因材料不足没法判断。

## 1. 核查我的中文毕业设计

附上论文 PDF，或者把文末参考文献直接贴到对话里：

```text
这是我的中文毕业设计。请用 bilingual-reference-audit 检查文末参考文献。
我想知道每篇是否真实可查、作者和出版信息是否准确、格式有没有问题。
保留原编号，给我一份带核验来源的 HTML 报告，不修改论文。
```

默认按 **GB/T 7714—2025 顺序编码制**核查。下面几条来自 [HTML 报告演示](../assets/audit-report.html)，其中一些字段故意写错，方便看懂结果：

| 条目 | 报告会怎么说 | 可以怎么处理 |
|---|---|---|
| `[1]` 《量子信息科技的发展现状与展望》 | 引用的是已编入卷期的在线版本，所以 `[J/OL]` 与卷期可以同时出现；`010301` 是文章号。 | 保留。可打开[原刊](https://wulixb.iphy.ac.cn/article/doi/10.7498/aps.73.20231795)查看署名和文章号。 |
| `[2]` *Constrained Policy Optimization* | [正式会议录](https://proceedings.mlr.press/v70/achiam17a.html)能核实作者、题名和页码；原条目附在线链接，但漏了类型和载体标识。 | 补 `[C/OL]`，不把预印本 DOI 加到会议版。 |
| `[3]` *Rate-splitting multiple access for downlink communication systems…* | 题名能找到 [Springer 正式版](https://link.springer.com/article/10.1186/s13638-018-1104-7)，但填入的 DOI [指向另一篇论文](https://api.crossref.org/works/10.1109/TCOMM.2024.3490492)。 | 先确认正文实际引用哪篇，再更正；报告不替你换文献。 |

## 2. 核查我的英文论文

附上英文稿 PDF，或者在 LaTeX 项目里指定主文件或 `.bib` 文件：

```text
这是我的英文稿。请用 bilingual-reference-audit 检查文末的 References。
重点核对 DOI、作者、发表年份、卷期页码和参考文献格式。
请保留原编号或引用键，给我一份带来源的 HTML 报告，不改原文件。
```

默认按 **IEEE 通用格式**核查。例如下面这条，年份被故意写错：

> \[7] J. Xu and B. Clerckx, “Max-min fairness and PHY-layer design of uplink MIMO rate-splitting multiple access with finite blocklength,” *IEEE Trans. Commun.*, vol. 73, no. 5, pp. 3671–3682, May 2024, doi: 10.1109/TCOMM.2024.3490492.

报告会说明：**文献已证实，DOI 对应，出版年须更正：May 2024 → May 2025。** DOI 里有 `2024`，但正式卷期不是 2024 年。这是书目字段错误，不是 DOI 错，也不应改写为在线先行版。依据见 [IEEE 刊期目录，第 12 页](https://www.comsoc.org/system/files/2025-06/Publications_Contents_Digest_2025_May.pdf#page=12)和 [Crossref DOI 登记](https://api.crossref.org/works/10.1109/TCOMM.2024.3490492)；IEEE 的期刊日期和文章号写法见[格式核对表](../references/format-checklist.md)。

## 3. 怎么读核查结果

- **可用**：取得了文献依据，本次检查范围内的格式也符合所用标准。默认检查不等于学校或刊会的验收；有明确要求时，可以另指定对应标准。
- **须更正**：有证据支持的字段错误或格式问题。作者、年份或页码错，不一定要换 DOI；格式错，也不代表文献是假的。
- **待确认**：可能是没查到可靠来源、版本不清楚、DOI 指向别篇，或 PDF 有几条没读完整。看报告里的原因，不急着删。

`.bib` 能查书目信息，但看不到成稿的斜体、标点和编号。想核成稿格式，最好提供文字可选取的 PDF 或已排版的参考文献。扫描件或双栏提取不可靠时，报告会注明哪些条目没覆盖，不把它们算通过。

## 4. 其他用法

### 我想在稿件里引用一篇新文献

```text
请用 bilingual-reference-audit 核对 DOI 10.1109/TCOMM.2024.3490492。
我想在这篇英文稿里引用它，请给一条可粘贴到 Word 的参考文献，附核验来源。
```

如果使用 LaTeX，可以说「我的主文件是 `main.tex`；已有正确的同版条目就给原 `\cite`，没有的话给 BibTeX 条目和引用命令，不改文件」。直接写 `thebibliography` 的项目则请求 `\bibitem`。如果输入是 PDF，说明「我要引用附件这篇论文」，以免和「检查附件文末书目」混淆。可参考[文本及 LaTeX 格式示例](../references/ieee-hit-examples.md)。

### 我想复查，或者修改已核查的书目

如果已保存上次的 `evidence.sqlite`，可以说：「用 `bilingual-reference-audit` 复查 `reference.bib`，沿用上次的 `evidence.sqlite`，重点查改过的、待确认的和证据已过期的条目。更新 HTML 报告，不改书目。」

如需更正数据，可以说：「请根据这次核查给 `reference.bib` 出一份修订预览，列出引用键、旧值、核实后的值和出处。先不要写回。」看过预览后，再明确说「应用刚才确认的修订，仅更新 `reference.bib`」。原文件有变化时不会应用旧预览。详见[字段级修订说明](../references/bib-repair.md)。

## 附录：命令行演示

把 `<PY>` 换成 Python 解释器命令或路径，在 Skill 仓库根目录运行。以下用[手写 LaTeX 教学文件](../scripts/fixtures/manual/handwritten.tex)模拟英文稿，用[示例 `.bib`](../examples/ieee-hit/common.bib)模拟中文稿的参考文献库：

```text
<PY> scripts/manuscript_refs.py plan scripts/fixtures/manual/handwritten.tex --profile en-paper --count 3
<PY> scripts/reference_review.py plan --bib examples/ieee-hit/common.bib --profile zh-thesis
```

`plan` 只确认输入与待查清单，不表示已核验。正式核查的步骤见 [PDF／手写 LaTeX](../references/manuscript-input.md)或 [BibTeX 项目](../references/incremental.md)。
