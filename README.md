# Bilingual Reference Audit · 中英文参考文献核查

写完论文后，你可能想确认两件事：**文末的参考文献是不是真的查得到，写法又是否规范？** `bilingual-reference-audit` 就是用来做这一步的。把论文 PDF、LaTeX 主稿、`.bib` 文件或粘贴的参考文献交给它，它会逐条核查，并把需要处理的问题汇总到一份 HTML 报告里。**原稿不会被修改。**

## 快速开始

完成[安装](#安装)后，在助手的对话框里附上论文或书目，然后告诉它这是**中文毕业设计**还是**英文论文**。不用先找学校的格式文件，也不必知道标准编号。

### 中文毕业设计

```text
这是我的中文毕业设计。请用 bilingual-reference-audit 核查附件文末的参考文献，
看看每条文献能不能查到、作者和出版信息有没有写错、格式是否规范。
请保留原编号，给我一份带来源的 HTML 报告，不改论文。
```

没有另行指定时，按 **GB/T 7714—2025 顺序编码制**核查。不论条目本身是中文还是英文，都是按这份中文稿采用的规则检查。

### 英文写作

```text
这是我的英文论文。请用 bilingual-reference-audit 核查文末的 References。
重点看看 DOI 有没有指错、作者和卷期页码是否准确，以及参考文献格式是否统一。
请保留原编号，给我一份带来源的 HTML 报告，不改论文。
```

没有另行指定时，按 **IEEE 通用参考文献格式**核查，并在报告里注明。两种默认口径都用于常规检查，不代表某所学校或某家期刊的验收结论。如果你已经明确要按专用规则核查，可以直接说明。标准出处见[格式依据](references/styles.md)。

## 报告里会看到什么

| 检查项 | 报告回答的问题 |
|---|---|
| 文献与 DOI | 是否有可追溯的正式出处？DOI 是不是指向同一篇、同一版本？没有 DOI 的文献若能从正式出处确认，也可以核实。 |
| 书目信息 | 作者和署名顺序、题名、发表年份、卷期、页码或文章号是否和正式出处一致？错在哪里，应该改成什么？ |
| 参考文献格式 | 按本次选用的标准，字段顺序、作者写法、标点、文献类型标识等是否正确？ |

例如，一篇论文确实存在，但条目漏了标准要求的文献类型标识：报告会写「**文献已证实、书目信息一致、格式须改**」，不会把它当成假文献。DOI 能打开、却指向另一篇作品，则会单独标作冲突。只是一时查不到正式出处时，标「待确认」，不下「虚构」的结论。

[查看 HTML 报告演示](assets/audit-report.html)（下载后用浏览器打开）。报告可以筛选「可用」「须更正」「待确认」，也能展开核验来源。**格式结论以实际看到的条目和适用条款为依据**；只给 `.bib` 仍可核实文献和字段，但不能判成稿格式通过。默认不检查正文是否正确引用这些文献。两套规则的常见区别见[格式核对表](references/format-checklist.md)。

如果你不是要检查已有书目，而是**想引用一篇新文献**，也可以发题名、DOI 或该篇 PDF，说明想要 Word 文本还是 LaTeX 条目。详见[使用指南](docs/usage.md)和[各类文献的格式范例](references/examples.md)。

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

## 怎么调用

在客户端发送[快速开始](#快速开始)里的话即可。**Claude Code** 支持在对话中使用 `/bilingual-reference-audit`，**Codex** 使用 `$bilingual-reference-audit`。这些是对话入口，不是在终端里运行的命令。

### 运行要求

在线核验需要网络。已生成的 HTML 报告可离线打开。本地脚本需要 Python 3.9 或更高版本；用脚本提取 PDF 时还需要 PyMuPDF，核查 `.bib` 或手写 LaTeX 不需要它。

## 命令行参考（可选）

不需要运行脚本也可以在对话中使用本 Skill。如需直接运行，在 **Skill 仓库根目录**执行以下命令；将 `<PY>` 替换为 Python 解释器命令或路径，按需替换输入文件名。检索或 `plan` 只提供候选或待查清单，不代表完成核验。

```text
<PY> -m pip install pymupdf
<PY> scripts/find_title.py "On Nonlinear Fractional Programming"
<PY> scripts/manuscript_refs.py plan paper.pdf --profile en-paper
<PY> scripts/reference_review.py plan --bib references.bib --profile zh-thesis --ledger evidence.sqlite
<PY> -m unittest discover -s scripts -p "test_*.py" -q
```
