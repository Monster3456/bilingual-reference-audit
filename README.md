# Bilingual Reference Audit · 中英文参考文献核查

给一条中英文论文**题名**，生成有来源的引文；给一份 **PDF、LaTeX 或 `.bib`**，检查格式、文献／DOI 和书目字段。**检查交 HTML，生成与完善直接交引文；默认都不改稿。**

## 安装与快速开始

有仓库访问权限的用户，可克隆或下载后，把**整个** `bilingual-reference-audit` 文件夹放进客户端的项目级或个人 Skill 目录，确保 [SKILL.md](SKILL.md) 在目录根部，`assets/`、`references/`、`scripts/` 一并保留。需联网取证；已经生成的 HTML 可离线阅读与筛选。脚本使用环境指定的 Python 3.9+；PDF 提取额外需要与解释器兼容、可导入 `pymupdf` 的依赖，不需要为手写 LaTeX 或 `.bib` 安装 PDF 工具。

| 要做的事 | 可直接复制的提示词 |
|---|---|
| 只给一个题名 | 用 `bilingual-reference-audit`：`On Nonlinear Fractional Programming` |
| 检查英文投稿 PDF | 用 `bilingual-reference-audit` 检查附件书目，按目标会议 IEEE 规则，只审不改，交 HTML。 |
| 检查中文毕业论文 | 按我上传的学校当届模板检查 `reference.bib`（中英文混排）；版次不明时先核事实，不判格式通过。 |
| 修正单条 | 核验这条引文后只给 IEEE 引文，作者、题名或 DOI 冲突时先列证据，不猜改值。 |
| 用核验结果修订书目 | 只为已证实的同版字段更正生成 `.bib` 差异预览，保留所有原键，不写回。 |
| 从 DOI 准备入库 | 检查这个 DOI 是否已在本项目的 `.bib`。有就给原引用键，没有就给核实后的 BibTeX 和 `\cite{新键}`；不写回。 |
| 复查修改过的书目 | 用同一证据台账复查这份 `.bib`，优先处理变更、过期和待证项，交精简 HTML。 |

更完整的输入和输出见 **[使用范例](docs/usage.md)**。期刊、会议、专著、章节、标准、数据集等格式对照见[真实引文范例](references/examples.md)。

## 怎么选入口、怎么看结果

| 输入 | 交付与边界 |
|---|---|
| 单个中文或英文题名 | 唯一核实作品和版本才出引文；无目标样式时给 GB/T 7714—2025 与 IEEE 通用格式各一条，有模板或指定样式就只给对应格式。没有可靠对应时给候选或待证原因，不写假引文。 |
| 单个 DOI／出版链接 + 项目书目 | [单条引用入库](references/citation-intake.md)：查重后复用原键或给一条新增建议；冲突不覆盖，默认只读。 |
| 带编号的文本 PDF（含常见双栏）／手写 `thebibliography` | 保留 PDF 原编号或 LaTeX 引用键。先对照原稿确认数量和边界，再出 HTML；扫描件、提取不可靠时标待确认。详见[文稿书目提取](references/manuscript-input.md)。 |
| `.bib`／可静态定位 `.bib` 的 LaTeX 项目 | 从[增量核查](references/incremental.md) `plan → record → report/improve` 复用证据；不通过条目不会伪装为可用。 |
| `.bib` 核查后要修订 | [字段级补丁预览](references/bib-repair.md)列「键、旧值、新值、来源」；最新快照不同时先复核，冲突项不生成差异。 |
| 粘贴单条／几条参考文献 | 要「检查」则出 HTML；要「完善」则出指定格式，不附默认报表。 |

报告里把**格式、文献／DOI、书目字段**分开看：`待证` 是材料不足，`冲突` 是 DOI 或来源无法对应，`须更正` 是已有证据能指出差异。来源点开可查。只返回注册库匹配不能放行；找到的 DOI 若属于其他作品或版本，不借用。英文论文也可以按中文论文的校规著录，不因规则切换而改造事实。只有明确提出，才加查正文引注编号或论断归因。

## 本地脚本

在仓库根目录把 `<PY>` 替换为环境允许的解释器。前两条仅发现线索或拆分，**不会自动宣称核验通过**：

```text
<PY> scripts/find_title.py "On Nonlinear Fractional Programming"
<PY> scripts/manuscript_refs.py plan paper.pdf --style IEEE
<PY> scripts/reference_review.py plan --bib references.bib --style IEEE --ledger evidence.sqlite
<PY> -m unittest discover -s scripts -p "test_*.py" -q
```
