# 已核验字段 → `.bib` 修订预览与确认后应用

只有用户要修订稿、补丁或明确说「先查再修」时使用。只要求检查时仍只交 HTML。先给用户「引用键｜字段｜原值 → 核实值｜来源」、差异和跳过原因。默认不写回；确认后也不编译、不改正文 `\cite{}`、不提交。

## 取证与预览

1. 用同一入口参数运行[增量核查](incremental.md)的 `plan --key`，保留该条目的 `fingerprint`、`bib_sha256` 和当前 `style_key`。优先复用已核实的来源；从正式出处确认是**同一刊载版本**。旧审计不能凭「须更正」自动生成补丁。
2. 按增量核查 `record` 的字段准备决策：`facts:"须更正"`、完整 `verified_record`、同版正式来源、适用时的 DOI 精确登记。另传 `bib_sha256` 和 `fix_fields`（数组）。每个字段都需对应一条 `checks`，其中 `field` 写 BibTeX 字段名（小写），`input` 写 `plan` 的原值（缺项填空串），`evidence` 写核实字段的精确新值，不写描述句；作者用 `group:"署名"`，其他用 `group:"书目信息"`。例如 `fix_fields:["pages"]`，对应差异为 `{"group":"书目信息","field":"pages","input":"15--19","evidence":"15--20","action":"按正式刊页改"}`，以上是[合成夹具](../scripts/fixtures/repair/preview.bib)，不是真实引文。
3. `repair-preview` 输出 JSON。`files[].changes` 是字段级更正和来源，`diff` 是同文件的统一差异，`before_sha256`／`after_sha256` 分别对应原始字节与模拟结果；`skipped` 保留因冲突、过期或证据不足而未提议的条目。每份受影响的 `.bib` 都会模拟变更并重新解析；无法确认只改目标字段则不交该文件的补丁。已生成预览不能视为授权写回。

```text
<PY> scripts/reference_review.py plan --bib reference.bib --key entry_key --ledger evidence.sqlite
<PY> scripts/reference_review.py record --bib reference.bib --ledger evidence.sqlite --decisions decisions.json
<PY> scripts/reference_review.py repair-preview --bib reference.bib --ledger evidence.sqlite --patch preview.json
<PY> scripts/reference_review.py repair-preview --bib reference.bib --ledger evidence.sqlite --against preview.json
```

`--patch preview.json` 输出创建预览 JSON 的补丁，用编辑工具保存为新文件，再向用户展示摘要。对比旧 JSON 用 `--against`，并保持正文主稿、样式、范围和所选键一致。源文件即使只改注释，旧差异也不再有效；可重新核对字段并在新快照上重新入账，不从旧预览复制到新文件。预览 JSON 含本地路径和书目差异，不提交或上传。

## 确认后应用一份

只有用户已看过具体预览、明确确认应用该次修订且目标无歧义时才使用。若预览有多份 `.bib`、没有可应用的字段，或只有旧版无绑定的 JSON，就先重出单文件预览并请用户确认。不得在收到「应用」后临时重建一份预览冒充已确认版本。

```text
<PY> scripts/reference_review.py repair-apply --bib reference.bib --ledger evidence.sqlite --against preview.json --target reference.bib --confirm
```

1. 在工作区根目录运行，输入参数与预览一致。命令重新读取书目、台账和样式，要求绑定一致，且只返回一个明确目标的编辑补丁；`written:false` 表示命令**本身没有写文件**。`--target` 用规范路径，不通过别名或符号链接。含 BOM、CRLF、无末尾换行或存在硬链接的文件只交预览，不通过本入口写回；不从旧预览原样取 diff 当成编辑指令。
2. 紧接着核对目标实际路径和 `before_sha256`（如 Windows 可用 `Get-FileHash -LiteralPath`），无变化才把返回的 `patch` 原样交编辑工具 `apply_patch`。不要并行改目标；任一步失败、源码已变或补丁被拒绝，不强制或重试旧补丁。
3. 应用后读取同一目标，核对实际 SHA-256 与 `after_sha256`。一致才报告已应用，并列已改字段和跳过项；不一致如实说明，停止后续操作，不擅自回滚或重写。命令行使用者若没有该编辑工具，则只获得已校验的补丁，不应把命令输出解读为已保存。

## 安全范围

- 白名单：署名、题名、出版年、卷／期、页码／文章号、已确认的缺失 DOI。只修改或补充明确批准的字段，不替换整个条目、删条目或变更键；不修样式、载体名、版本或任何正文。
- 已有错误／冲突 DOI、同 DOI 已在生效书目中、类型或版本不一致、重复键、未知宏或继承、来源不够，以及不支持的多行值／拼接／复杂 LaTeX，留待人工核对，不改变原文件。无共同 DOI 时，需要题名、正式载体和独立定位字段等交叉固定版本；仅同题不够。
- 有安全修订也有跳过项时，只交付或在确认后只应用可证实的差异，不称「整库已修好」。
