# Bilingual Reference Audit · 中英文参考文献核查

用于撰写、核查和修订中英文参考文献。支持文献题名、DOI、出版链接以及 PDF、LaTeX 和 BibTeX 文件。**生成引文时返回可粘贴的条目；核查已有书目时交付 HTML 报告。默认不修改原文件。**

## 快速开始

完成[安装](#安装)后，在助手的**对话框**中发送以下请求。无需记忆固定指令；说明**要做什么、处理哪份材料、按什么规范、需要什么结果**即可。

### 示例一：根据 DOI 生成一条参考文献

```text
请使用 bilingual-reference-audit 核验 DOI 10.1109/TCOMM.2024.3490492。
请按 IEEE 通用格式生成一条可粘贴到 Word 的参考文献，附核验来源，不添加文献编号。
```

**输出示例**

> J. Xu and B. Clerckx, “Max-min fairness and PHY-layer design of uplink MIMO rate-splitting multiple access with finite blocklength,” *IEEE Trans. Commun.*, vol. 73, no. 5, pp. 3671–3682, May 2025, doi: 10.1109/TCOMM.2024.3490492.

核验来源：[IEEE 正式刊期目录，第 12 页](https://www.comsoc.org/system/files/2025-06/Publications_Contents_Digest_2025_May.pdf#page=12) · [Crossref DOI 登记](https://api.crossref.org/works/10.1109/TCOMM.2024.3490492)。

### 示例二：核查论文已有的参考文献

将需要核查的文件和格式指南提供给助手，再发送以下请求：

```text
请使用 bilingual-reference-audit，按随附的学校学位论文指南核查 reference.bib。
请检查格式、文献是否可查、DOI 是否指向该文献，以及作者、题名和出版信息是否正确。
请提供带核验来源的 HTML 报告，不修改原文件。
```

**输出：** 一份 HTML 核查报告，可按「可用」「须更正」「待确认」筛选。查不到可靠来源的条目会标为待确认，不会仅因 DOI 能打开就判为正确。查看 [HTML 报告演示](assets/audit-report.html)时，请下载文件并在浏览器打开；其中的输入字段仅供演示。

### 选择任务

| 你的目标 | 需要提供 | 收到的结果 |
|---|---|---|
| 引用一篇文献 | 题名、DOI、出版链接或待引用的 PDF；目标样式 | 一条参考文献，可选文本、BibTeX 或手写 LaTeX |
| 核查已有参考文献 | `.bib`、LaTeX、含参考文献的 PDF 或粘贴的条目；对应格式指南 | 一份 HTML 报告，不改原稿 |
| 为 LaTeX 书目准备条目 | DOI 或出版链接；主文件或正在使用的 `.bib` | 已有正确的同版条目就返回原引用键；未收录则提供新增条目 |
| 修订已核查的 `.bib` | 目标文件和已核查的范围 | 新旧字段、依据和修订预览；确认后才写回 |

**PDF 的两种用法：**「生成附件论文的参考文献条目」是引用附件这篇作品；「核查附件文末的参考文献」是检查附件已经引用的其他作品。

更多可直接复制的请求与输出见[使用示例](docs/usage.md)；期刊、会议、专著、标准、数据集等的成品格式见 [IEEE 与哈工大理工类范例](references/ieee-hit-examples.md)和[其他样式范例](references/examples.md)。

## 安装

### 使用 Skills CLI 安装

先安装并启动目标客户端。在**论文项目根目录**打开终端，只运行对应客户端的一条命令。以下命令使用 [Skills CLI](https://github.com/vercel-labs/skills)，需要 Node.js 22.20+、`npx` 和网络访问。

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

### 使用 Git 安装（无需 Node.js）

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

## 使用说明

### 调用与格式依据

在客户端中发送[快速开始](#快速开始)中的请求即可。在 **Claude Code** 中也可以用 `/bilingual-reference-audit`，在 **Codex** 中可以用 `$bilingual-reference-audit`，然后说明任务。这些调用方式用于对话，不是终端命令。

- **投稿或学位论文：** 优先提供投稿刊会的作者指南、学校当届规范或实际使用的模板。中文或英文是文献的语言，不代表应采用哪一种格式。没有足够依据时会请你确认，不会默认生成两套格式。
- **LaTeX：** 使用 `.bib` 的项目，需要的是 BibTeX 条目和 `\cite{…}`；只有书目直接写在 `.tex` 的 `thebibliography` 环境中时，才通常需要 `\bibitem`。
- **核验：** 以正式出版或发布记录为依据；文献有 DOI 时，再核对该 DOI 是否对应同一作品和版本。查不到或存在冲突时会说明原因，不用其他版本的 DOI 补齐。

### 运行要求

在线核验需要网络。已生成的 HTML 报告可离线打开。本地脚本需要 Python 3.9 或更高版本；用脚本提取 PDF 时还需要 PyMuPDF，核查 `.bib` 或手写 LaTeX 不需要它。

## 命令行参考（可选）

不需要运行脚本也可以在对话中使用本 Skill。如需直接运行，在 **Skill 仓库根目录**执行以下命令；将 `<PY>` 替换为 Python 解释器命令或路径，按需替换输入文件名。检索或 `plan` 只提供候选或待查清单，不代表完成核验。

```text
<PY> -m pip install pymupdf
<PY> scripts/find_title.py "On Nonlinear Fractional Programming"
<PY> scripts/manuscript_refs.py plan paper.pdf --style IEEE
<PY> scripts/reference_review.py plan --bib references.bib --style IEEE --ledger evidence.sqlite
<PY> -m unittest discover -s scripts -p "test_*.py" -q
```
