# Bilingual Reference Audit · 中英文参考文献核查

给一条中英文论文**题名**，生成有来源的引文；给一份 **PDF、LaTeX 或 `.bib`**，检查格式、文献／DOI 和书目字段。**检查交 HTML，生成与完善直接交引文；默认都不改稿。**

## 安装与快速开始

### 一条命令安装（Claude Code、Codex、Cursor、OpenCode）

先安装并启动过目标客户端。然后在**你的论文项目根目录**打开终端，任选对应的命令。以下命令使用 [Skills CLI](https://github.com/vercel-labs/skills)，需要 Node.js 22.20+、`npx` 和网络访问。

**Claude Code**

```sh
npx skills add Monster3456/bilingual-reference-audit --skill bilingual-reference-audit --agent claude-code
```

**Codex**

```sh
npx skills add Monster3456/bilingual-reference-audit --skill bilingual-reference-audit --agent codex
```

**Cursor**

```sh
npx skills add Monster3456/bilingual-reference-audit --skill bilingual-reference-audit --agent cursor
```

**OpenCode**

```sh
npx skills add Monster3456/bilingual-reference-audit --skill bilingual-reference-audit --agent opencode
```

- **作用范围**：默认只装到当前项目。要让同一个客户端在多个项目都能用，在对应命令末尾加 `--global`。不确定选哪个客户端时，可以省略 `--agent`，按安装提示选择。
- **Windows**：若 PowerShell 阻止运行 `npx.ps1`，把命令开头的 `npx` 换成 `npx.cmd`，无需更改执行策略。若无法创建符号链接，安装时加 `--copy`。
- **检查安装**：在项目根目录运行 `npx skills list`，全局安装用 `npx skills list --global`。然后在同一项目打开新的客户端会话。

### 不用 Node.js：用 Git 安装

在你的论文项目根目录执行对应的一条命令（目标目录应尚不存在）。分别对应 [Claude Code 的项目级 Skill 目录](https://code.claude.com/docs/en/skills)和 [Codex 的项目级 Skill 目录](https://developers.openai.com/codex/skills)。

**Claude Code**

```sh
git clone https://github.com/Monster3456/bilingual-reference-audit.git .claude/skills/bilingual-reference-audit
```

**Codex**

```sh
git clone https://github.com/Monster3456/bilingual-reference-audit.git .agents/skills/bilingual-reference-audit
```

也可下载仓库 ZIP，把解压后的**整个文件夹**放到对应位置并重命名为 `bilingual-reference-audit`。确认目录根部直接包含 [SKILL.md](SKILL.md)、`assets/`、`references/` 和 `scripts/`，不要只复制 `SKILL.md`。

### 安装后试一次

在 **Claude Code** 的对话中输入 `/bilingual-reference-audit`，在 **Codex** 中输入 `$bilingual-reference-audit`；也可以在客户端直接说「用 `bilingual-reference-audit` 查 `On Nonlinear Fractional Programming` 的 IEEE 引文」。

取证需要联网；已生成的 HTML 可离线阅读和筛选。脚本使用环境指定的 Python 3.9+。只有 PDF 提取需要与解释器兼容的 PyMuPDF，可在执行脚本的 Python 环境里安装：

```text
<PY> -m pip install pymupdf
```

把 `<PY>` 换成该环境的 Python 命令或解释器路径。手写 LaTeX 和 `.bib` 流程不需要 PyMuPDF。

| 要做的事 | 可直接复制的提示词 |
|---|---|
| 只给一个题名 | 用 `bilingual-reference-audit`：`On Nonlinear Fractional Programming` |
| 检查英文投稿 PDF | 用 `bilingual-reference-audit` 检查附件书目，按目标会议 IEEE 规则，只审不改，交 HTML。 |
| 检查中文毕业论文 | 按我上传的学校当届模板检查 `reference.bib`（中英文混排）；版次不明时先核事实，不判格式通过。 |
| 修正单条 | 核验这条引文后只给 IEEE 引文，作者、题名或 DOI 冲突时先列证据，不猜改值。 |
| 用核验结果修订书目 | 先给 `reference.bib` 的已核验字段修订预览。确认没问题后说「应用这次修订」，只更新这一份 `.bib`。 |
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
| `.bib` 核查后要修订 | [字段级修订](references/bib-repair.md)先列「键、旧值、新值、来源」，仅在确认后应用到单份 `.bib`；文件或核验结果变动时停止，冲突项不修改。 |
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
