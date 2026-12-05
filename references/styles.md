# 参考文献格式路由

## 两种使用场景，直接开始

| 用户的稿件 | 没有另指定规范时 | 报告注明 |
|---|---|---|
| 中文毕业设计／中文学位论文 | **GB/T 7714—2025，顺序编码制**。按文献类型核对责任者、题名、类型与载体标识、出版信息、页码或文章号、电子资源定位等。 | `中文毕业设计｜GB/T 7714—2025（顺序编码；通用核查）` |
| 英文写作／英文论文 | **IEEE 通用格式**。按文献类型核对作者缩写、题名、载体、卷期和位置、DOI、标点等。 | `英文写作｜IEEE（通用核查）` |

用户说出用途即可；不要要求提供校规、刊会指南或样式文件才能开始。可从明确的稿件用途、主文档和实际有效模板识别场景；不能从被引文献的语种、夹杂中文或英文、是否出现 DOI 或书目编号来猜。无场景线索时，只问一次是中文毕业设计还是英文稿，能核的事实先核；未知样式不判「符合」。单条生成也沿用这两种默认。中文默认依据[国标全文（高校转载）](https://yjs.sbs.edu.cn/docs/2026-03/02e54eca1c234744accb1fd2e3864542.pdf)第 7–9 章，英文默认依据下列 IEEE 指南。

## 已有明确要求时

用户给出的明确样式，或已知且确认适用的学校、刊会规范优先；如果只知道场景，不必调查是哪所学校或期刊。对学校／刊会有明示合规要求的任务，才核适用版本及特例；本机 `.bst`、`.bbx`、CSL 只说明如何排版，不自动证明符合校规或刊规。规范与模板冲突时在报告里点出差异，不擅自切换。默认只检查文末书目本身；孤立书目不能证明全文首引顺序或正文编号匹配，只有 `.bib` 时也不能判断成稿的字体、斜体和最终标点。

| 目标 | 权威入口与优先核对项 |
|---|---|
| IEEE 稿件 | [IEEE Reference Guide](https://journals.ieeeauthorcenter.ieee.org/wp-content/uploads/sites/7/IEEE_Reference_Guide.pdf)＋会议／期刊作者指南；也可参考 [IEEE 的网页范例](https://procomm.ieee.org/transactions-of-professional-communication/for-prospective-authors/guidelines-to-follow/guidelines-for-preparing-references/)。核对方括号编号、首引顺序、姓名首字母、期刊缩写、会议题名、`Art. no.` 与 `pp.` 的区别、DOI 位置。具体作者截断和题名大小写看适用范例。IEEE 不是所有英文投稿的默认样式。 |
| APA | [APA Style 官方示例](https://apastyle.apa.org/style-grammar-guidelines/references/examples)；APA 7 按作者—年份与文末排序规则核对正文和表尾，逐文献类型决定题名大小写、斜体、DOI URL 和日期。题名转写／英译看来源语种和适用指导，不能沿用 GB/T 类型码。 |
| ACM | [ACM 参考文献格式入口](https://www.acm.org/publications/authors/reference-formatting)＋目标会议／期刊的 `acmart` 配置；入口访问受限时可查 [ACM 的 LaTeX 指南](https://authors.acm.org/binaries/content/assets/publications/taps/latex-best_practices-06-may-2020.pdf)。不能把 ACM 的数字制默认写成 IEEE；确认目标是否要求作者—年份制和全名。 |
| Chicago、MLA、医学期刊及其他 | [Chicago 官方指南](https://www.chicagomanualofstyle.org/tools_citationguide.html)先区分注释—书目与作者—日期；[MLA Style Center](https://style.mla.org/works-cited/works-cited-a-quick-guide/)核对作品及其载体；医学期刊依目标说明查 [NLM Citing Medicine](https://www.ncbi.nlm.nih.gov/books/NBK7256/) 或其自定义变体。未列样式从发布方指南逐类型获取规则；如没有权威范例，标注待确认，不自行拼接。 |
| 明确要求学校专用格式 | 查学校、学院／校区与当届的正式指南，区分本科毕业设计和研究生学位论文；不把其他学校的例子当依据。 |

## GB/T 7714 与校级覆盖

- 区分 [GB/T 7714—2025](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C6CE52E55AC09B9C79A20AEA77CEDD14)、[GB/T 7714—2015](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=7FA63E9BBA56E60471AEDAEBDE44B14C)、校规适用版及项目实际模板版。只有“现行国标”、新交付届别或版次冲突时才查当天的官方状态与对应条文；学校明确采用旧版时记录该口径，不把旧版说成现行国标，不凭模板生成结果宣布符合新版。
- `[J]`、`[M]`、`[S]` 等文献类型标识及载体标识、作者省略、未知字段用法，按指定版本条款和学校范例落地。特别核对会议录与析出文章、在线优先与正式刊期、在线载体、文章号、标准编号的位置；不能把旧模板输出直接当新版规则。
- 已锁 2025 版时，标准、专利、数据集、预印本分别对照 8.9、8.10、8.14、8.15；各自的责任者、版本及标识不同。需要实物参照再按[真实范例索引](examples.md)取对应小节。
- 哈工大研究生查[研究生院发布通知](https://hitgs.hit.edu.cn/2025/0331/c17546a365618/page.htm)及对应类型、届别附件，并查更新／院系说明。[2025-03-31 理工类附件](https://hitgs.hit.edu.cn/_upload/article/files/9d/52/c937ab6d47bd85bb5cdb44910f27/8052359c-a3f5-4385-aecf-ab0824e08f13.doc)明确用 GB/T 7714—2015、顺序编码，可对照[真实范例](ieee-hit-examples.md)。本科另查教务与学院当届指南，[历年本科撰写规范](https://civil.hit.edu.cn/2018/0417/c8473a204530/page.htm)仅作检索起点。若任务确实是此工作区的 `RSMA-papers/thesis/`，先读其 `README.md`、实际生效的 `thesis.tex` 与 `.bst`；不要因国标换版擅自替换项目样式。

## 中英文混排

- 元数据层保留原文题名、完整署名、顺序、复姓、连字符、词缀、重音和团体名。正文及参考文献表的作者简称由目标规则生成。`等`／`et al.`、姓和名顺序、缩写、大小写、标点及是否分组都不按文稿语言一刀切。
- 中文原文保留汉字。英文稿需要罗马化或译名时，优先采用同一文献的官方英文元数据或原作者署名；样式明确允许自拟题名译文时，须征得同意并标记为译文，不冒充正式英文题名。已刊双语同篇通常是一条书目记录，按目标规则择一或双语展示；不要添加虚假的第二篇。
- TeX 不兼容时优先用等价转义保持字形。项目如明确要求只在渲染层 ASCII 化，先证实问题、保留正式署名的核验记录，并在交付时区分兼容写法与原名。
