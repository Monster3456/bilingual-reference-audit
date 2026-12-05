# 项目增量核查

`scripts/reference_review.py`（Python 3.9+，标准库）。由 Skill 代选参数，不要求用户记命令。`<PY>` 用项目允许的解释器。默认只读；取证仍按[放行规则](verification.md)，工具不做联网事实裁决。

## 1. 计划与项目口径

```text
<PY> scripts/reference_review.py plan --project <主稿.tex 或目录> --ledger <任务目录>/证据台账.sqlite
<PY> scripts/reference_review.py plan --project <主稿.tex> --scope cited --ledger <同一台账>
<PY> scripts/reference_review.py plan --bib <库.bib> --profile zh-thesis --ledger <同一台账>
```

- 目录里能唯一定位才自动选择主稿；多个主稿不猜。识别 `\bibliography` / `\addbibresource`、实际样式和现存 `.bbl`，不等于已编译或核过样式。按[格式路由](styles.md)选 `--profile zh-thesis`（中文毕业设计）或 `--profile en-paper`（英文写作）；已有明确规范时用 `--style "规范及版次"` 代替。场景和样式都未知则只核事实，不给「样式符合」。各阶段保留相同参数；默认口径或模板变化不可复用原样式结论。
- 默认 `--scope all`；说「只检查正文引用」才用 `--scope cited`。后者看主稿及包含文件的显式 `\cite` 类命令，排除 `\nocite`，未知构造要求确认，不能以 `.bbl` 当引用真相。只对经典单书目 `.bbl` 显示现存编号；提示可能过期，不重排、不编译。
- `plan` 默认输出计数与几条示例。`--queue` 列出所有需处理键；`--key` 允许重复，只展开需要解释的条目。已核实的用同一个台账中的证据，无需为保留结果重复搜；`--fresh` 强制重新核查；`--ttl` 缺省 30 天，是复用策略，不承诺该期间没有勘误。

## 2. 入账与续跑

把实际取证结果组成 JSON，按同一项目、同一 `--scope` / `--style` 运行 `record --decisions <JSON 路径>`；默认也接受 stdin。可按小批记录。`plan / report / improve` 不创建台账；只有 `record` 写 SQLite。与已有 DOI 注册缓存分开，不把旧 HTML 或历史注册成功整批导入为已核验。每次续跑**复用同一路径的台账**，入口 `.tex` 或显式 `.bib` 也保持一致。

输入 `{"example":false,"rows":[...]}`，每条含：

| 字段 | 用法 |
|---|---|
| `id`, `fingerprint`, `style_key` | 从本轮 `plan --key` 原样取；不能把旧结论挂到新指纹。 |
| `checked_on`, `facts`, `style`, `identity` | `YYYY-MM-DD` 事实核验日；两轴状态同[交付约定](delivery.md)；身份须写实引版本，采用 DOI 时另给 `doi`。 |
| `sources[]`, `checks[]` | 来源含 `kind,label,url,where`；`正式来源`必须实际读过；采用 DOI 时，给同一 DOI 的 Crossref `/works/`、DataCite `/dois/` 或 DOI Foundation `/doiRA/` 精确地址。机构路由本身不提供作品元数据；`格式依据`可附具体条款，不能代替正式文献来源。差异含 `group,field,input,evidence,action`，`group` 取 `身份`、`署名`、`版本`、`书目信息`、`样式`。无证据不填建议值。 |
| `style_review` | 用 `--profile` 时，判「符合」或「须改」需要实际核看的条目位置和 `格式依据`，见[交付约定](delivery.md#填写-audit-data)。只有 `.bib` 的事实可以核实，不能据此标成稿格式符合。 |
| `verified_record` | 已核验／须更正必填 `{ "type": "article", "fields": {...} }`。从链接证据独立摘录**完整**字段，不从候选成品倒填：小写 BibTeX 字段名，值用非空字符串；完整署名按原顺序用 ` and ` 分隔，团体名用花括号保护。至少有 `title`、完整责任者、`year` 或 `date`；期刊/析出作品给载体；按实际类型给 DOI、版本、卷期、页码/文章号、ISBN 等。arXiv 要锁 `version:vN`、版本化 URL 及对应版本页；通用 DOI 不是版本链接。 |
| `generate` / `outputs`（可选） | `output_checked:true` **不单独放行**。优先 `generate:["bibtex"]`；或 `outputs:{"bibtex":"..."}` 供逐字段比对。保留原键、同类型、不能隐含外部宏，也不能增删核实字段。文本/LaTeX 只在有确定性生成器时放行，目前内置显式 `--style full-fields`（中性字段清单，不是投稿样式）；IEEE、APA、GB/T 等手工成品无需删除其规范或样例，但不得以未绑定文本冒充该机器核验出口。 |

- 字段／来源文件变更、过期、待证都进入队列。变更时列出触发字段（如 `version`、`url`、`author`）。键和书目内容不变、只是版式口径变化时保留事实、使原样式结论及成品失效。只复查样式可用 `mode:"style"`；交 `id,fingerprint,style_key,style`、新的 `style_review` 和 `sources`（此处只收 `格式依据`），可附 `checks`（只收样式组）、`output_checked,outputs`。工具保留旧事实日期及事实来源，不借排版给证据续期。旧通用报告的样式结论缺这些依据时重新核样式，不丢弃仍有效的事实。
- 改编号、移动行或调整选中范围不重查事实；重复键、未定义引用、未展开宏或继承不放行。核验状态分开读，不要把程序接收记录当作独立验证了内容。
- 旧台账没有 `verified_record` 的记录不删除：保留证据和日期，排入结构化复核，禁用成品；不用一次性重查全库。出报表／导出时重新校对绑定，失败只显示待证，不开放复制。

## 3. 从同一台账交付

```text
<PY> scripts/reference_review.py report --project <主稿.tex> --ledger <同一台账> --patch <新的报告路径.html>
<PY> scripts/reference_review.py improve --project <主稿.tex> --ledger <同一台账> --key <键> --kind bibtex
```

- 检查命令从台账自动按范围组装 HTML；`--patch` 返回完整 `apply_patch` 补丁，原样应用即交付，不手填报告 JSON 或复刻样式。不写草稿也可省略此参数在 stdout 预览 HTML。输出路径应独立，不覆盖原稿或已有报告。
- 完善用 `--kind text|bibtex|latex`。退出码 `0` 表示所选范围全部完成，`4` 部分完成、`3` 无成品、`2` 运行错误。默认有缺项时 stdout 不返回替换稿；stderr 为结构化缺项清单，必须在对话里转述。仅明确允许部分交付才用 `--allow-partial`；正文／文件首行带「部分结果／不可替换原库」，逐条列缺失键，文件名注明「部分」。部分仍返回 `4`。换格式时复用同版事实并完成样式复查，不写回原 `.bib`。
- 报表先列身份／署名／版本风险，再列书目信息与样式。每条显示为何复查或沿用、何时核过、证据来源，以及有证据的原值—改值；只对已审成品开放复制。
