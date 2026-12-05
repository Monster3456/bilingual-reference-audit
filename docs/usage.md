# 使用范例：输入、问法和输出

下面是公开文献和教学夹具，与任何用户私稿无关。没有样式信号时，不把通用写法说成学校或期刊验收结果。

## 1. 只给英文题名，直接出两种格式

**输入／提示词：**

```text
用 bilingual-reference-audit：On Nonlinear Fractional Programming
```

**输出示例**（假设没有项目样式，不指定全文编号）：

- **GB/T 7714—2025（通用）：** Dinkelbach W. On nonlinear fractional programming[J]. Management Science, 1967, 13(7): 492-498.
- **IEEE（通用）：** W. Dinkelbach, “On nonlinear fractional programming,” *Manage. Sci.*, vol. 13, no. 7, pp. 492–498, Mar. 1967, doi: 10.1287/mnsc.13.7.492.
- 核验：[INFORMS 出版记录](https://pubsonline.informs.org/doi/abs/10.1287/mnsc.13.7.492?journalCode=mnsc)、[同一 DOI 登记](https://api.crossref.org/works/10.1287/mnsc.13.7.492)。

在提示词后加「只要 IEEE」，结果只留 IEEE 一条；加学校模板就按其版本与标点，不默认加 `[1]`。

## 2. 中文题名很接近：不替用户选篇

```text
用 bilingual-reference-audit：雷达对海探测试验与目标特性数据获取，中文学位论文用。
```

**预期：** 只有主标题时继续查副题和版本，不把模糊命中当作同一篇。例如，找到[2025 年含「海上目标多源观测数据集」副题的文章](https://doi.org/10.12000/JR25001)时，若还存在不能排除的候选，先请用户确认副题或年份，不预先交可复制成品。确认后再按指定模板给一条，保留正式中文题名。

## 3. 只给会议论文题名，不移植预印本 DOI

```text
用 bilingual-reference-audit：Constrained Policy Optimization，给 ICML 会议版的 IEEE 引文。
```

**预期：** 按 [PMLR 会议录](https://proceedings.mlr.press/v70/achiam17a.html) 位次核对 Joshua Achiam、David Held、Aviv Tamar、Pieter Abbeel 及 2017 年、22–31 页。只交 IEEE 引文，不把 arXiv 版标识写进会议版。

## 4. 双栏 PDF／手写书目，只审不改

```text
用 bilingual-reference-audit 检查附件 PDF 的参考文献。按我的投稿模板，只检查格式、文献／DOI和作者题名等字段。保留原编号，交 HTML，不改源文件。
```

**预期：** 默认不核正文论断。先按栏和页提取，再核对原稿总数和每条边界。通过项保留一行状态；作者不符时只列原值和正式来源中的正确值；若一个有效 DOI 指向另一篇，该条标冲突，不把「DOI 可访问」当作通过。若扫描版无法可靠提取，标「提取待确认」，请改交可选文本 PDF、`.bib` 或粘贴书目。

手写 LaTeX 可直接试用 [教学夹具](../scripts/fixtures/manual/handwritten.tex)（测试有意包含错误）：

```text
<PY> scripts/manuscript_refs.py plan scripts/fixtures/manual/handwritten.tex --style IEEE --count 3
<PY> scripts/manuscript_refs.py report scripts/fixtures/manual/handwritten.tex --style IEEE --count 3 --patch demo-audit.html
```

不传 `--decisions` 时应得到三条待证（原键保留），不是已审核结果。实际逐条验完后再按[文稿取证流程](../references/manuscript-input.md)传入来源及差异。

## 5. `.bib` 批量与复查

```text
用 bilingual-reference-audit，按我上传的学校模板核对 reference.bib。中英文混排，先查版本与完整署名；只审不改，交 HTML。
```

**预期：** 有模板证据才判断格式；前一轮用过台账时，后续指定同一 `evidence.sqlite`，只补变更、过期或待证。脚本的 `plan` 输出计数和需复查的键；实取证后 `record` 再交报告。仅书目不声称核对了正文编号或论断。

## 6. DOI 或出版链接：有就复用，没才生成

```text
用 bilingual-reference-audit 准备入库：10.1287/mnsc.13.7.492。先查 main.tex 生效的文献库；
有同版就给原来的 \cite，未收录才给一条 BibTeX 和对应引用键。不要改文件。
```

**预期：** 如果库中已核实的同版条目键为 `dinkelbach1967`，返回 `\cite{dinkelbach1967}`；如果没收录，给经核实的单条 BibTeX 和不撞名的新键。如果该 DOI 在库中对应另一个题名，或同题名指向未确认的版本，报告冲突，不给替换稿。也可输入正式会议录文章链接；已核实同版但未找到该版 DOI 时，不借用预印本的 DOI。详见[证据输入与脚本用法](../references/citation-intake.md)。

## 7. 核查后，给能审阅的 `.bib` 补丁

```text
沿用本次核查的证据，给 reference.bib 生成修订补丁预览。
只修有证据的同版作者、题名或卷期页码等字段；保留原键，不应用。
```

**预期：** 如期刊正式版只需修页码，预览只列该键的 `pages` 旧值、新值、来源和差异；如果这条还存在版本歧义，则整条不修。如果库里已有 DOI 但指向另一篇，列在跳过项；已确认同版且原来没有 DOI 时，才可建议补登记号。教学夹具和命令见[字段级补丁预览](../references/bib-repair.md)。

**确认预览之后：**「应用刚才确认的修订，只改 `reference.bib`。」Skill 复验后只应用这一次预览中的更正，不改正文。如果预览后改过 `.bib`，即使只改了注释，也先停下，等新预览重新确认。
