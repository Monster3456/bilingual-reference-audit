# 真实范例：IEEE 投稿／哈工大理工类研究生学位论文

按下表只读对应一节。每节给**可复制的文末文本、同一条 LaTeX 的键和核验来源**。例中不写真实编号；放入正文后由项目按首引顺序编号。访问日期是本例的，不要复制为自己的访问日期。

- **IEEE** 依据 [IEEE Reference Guide](https://journals.ieeeauthorcenter.ieee.org/wp-content/uploads/sites/7/IEEE_Reference_Guide.pdf)（[可读镜像](https://haldus.taltech.ee/sites/default/files/2025-04/IEEE%20Reference%20Style%20Guide%20for%20Authors-1.pdf)）。以具体刊会的作者指南为准。
- **哈工大** 下文简称 **HIT**，指研究生院 [2025-03-31 发布通知](https://hitgs.hit.edu.cn/2025/0331/c17546a365618/page.htm)所附的[理工类指南](https://hitgs.hit.edu.cn/_upload/article/files/9d/52/c937ab6d47bd85bb5cdb44910f27/8052359c-a3f5-4385-aecf-ab0824e08f13.doc)“参考文献”和附录 5：GB/T 7714—2015、顺序编码。下文给指南示例口径，不等同于特定项目的全角 `.bst`、哈工大本科毕业设计或通用 GB/T 7714—2025。
- 姓名和题名按同版正式来源；样式决定缩写与标点。`[J]` 等是文献类型，不是编号。文本若作斜体（如 IEEE 刊名），Word 中也应保留。`.bib` 是数据，最终效果看后端，不能与规范文本画等号。

## 选例与复制源码

手写项目从 [IEEE `ieee-manual.tex`](../examples/ieee-hit/ieee-manual.tex) 或 [HIT `hit-manual.tex`](../examples/ieee-hit/hit-manual.tex) 只复制对应 `\bibitem{键}`；`thebibliography` 环境只需一个。正文 `\cite{键}`。使用 `.bib` 的项目读[兼容性与编译](#compile)，不要把 `\bibitem` 塞进 `.bib`。

| 文献类型 | 键 | 经典 BibTeX 示例 |
|---|---|---|
| [英文期刊：连续页码](#journal) | `xu2025maxmin` | 有，注意 DOI 与刊名显示 |
| [中文期刊：双语元数据、文章号](#chinese) | `pan2024quantum` | 必须确认文章号及语言支持 |
| [英文期刊：文章号](#article-id) | `mao2018rsma` | 必须确认文章号支持 |
| [会议论文](#conference) | `achiam2017constrained` | 有，注意出版地和会议地 |
| [学位论文](#thesis) | `ho2024control` | 此例优先手写或文本 |
| [专著](#book) | `sutton2018reinforcement` | 有 |
| [书中章节](#chapter) | `schulz2019standards` | 有，注意 DOI 与在线标识 |
| [标准](#standard) | IEEE `rfc8259standard`／HIT `gbt25100standard` | 此例优先手写或文本 |
| [技术报告](#report) | `etsi2022channel` | 此例优先手写或文本 |
| [预印本](#preprint) | `xu2025lyapunov` | 核对接受政策和固定版本 |
| [网页](#web-page) | `langa2019pep602` | 核对访问日期 |
| [软件](#software) | `psf2024python` | 核对版本和正式发布链接 |
| [数据集](#dataset) | `fisher1936iris` | 核对数据 DOI，不借论文 DOI |

<a id="journal"></a>
## 1. 期刊：卷期年不从 DOI 推断

**IEEE**　J. Xu and B. Clerckx, “Max-min fairness and PHY-layer design of uplink MIMO rate-splitting multiple access with finite blocklength,” *IEEE Trans. Commun.*, vol. 73, no. 5, pp. 3671–3682, May 2025, doi: 10.1109/TCOMM.2024.3490492.

**HIT（引用正式编卷期版）**　XU J, CLERCKX B. Max-min fairness and PHY-layer design of uplink MIMO rate-splitting multiple access with finite blocklength[J]. IEEE Transactions on Communications, 2025, 73(5): 3671-3682.

来源：[IEEE ComSoc 正式刊期第 12 页](https://www.comsoc.org/system/files/2025-06/Publications_Contents_Digest_2025_May.pdf#page=12) · [Crossref](https://api.crossref.org/works/10.1109/TCOMM.2024.3490492)。DOI 中有 `2024`，文末使用该版正式刊期 2025。真正仍是 early access 的作品另按目标指南标注，不能先填预计的卷期页码。

<a id="chinese"></a>
## 2. 中文期刊：官方英文题名不是第二篇

**IEEE**　J.-W. Pan, “Quantum information technology: Current status and prospects,” (in Chinese), *Acta Phys. Sin.*, vol. 73, no. 1, Jan. 2024, Art. no. 010301, doi: 10.7498/aps.73.20231795.

**HIT**　潘建伟. 量子信息科技的发展现状与展望[J]. 物理学报, 2024, 73(1): 010301.

来源：[正式中文页](https://wulixb.iphy.ac.cn/article/doi/10.7498/aps.73.20231795) · [同文英文页](https://wulixb.iphy.ac.cn/en/article/doi/10.7498/aps.73.20231795) · [Crossref](https://api.crossref.org/works/10.7498/aps.73.20231795)。期刊双语引文认定一位作者；Crossref 另把两条机构字段误列进作者数组，不能照抄。保留文章号前导零；它不是 `010301-1` 至 `010301-8` 的内部页码。

<a id="article-id"></a>
## 3. 文章号：不用 `pp. 133`

**IEEE**　Y. Mao, B. Clerckx, and V. O. K. Li, “Rate-splitting multiple access for downlink communication systems: Bridging, generalizing, and outperforming SDMA and NOMA,” *EURASIP J. Wireless Commun. Netw.*, vol. 2018, May 2018, Art. no. 133, doi: 10.1186/s13638-018-1104-7.

**HIT**　MAO Y, CLERCKX B, LI V O K. Rate-splitting multiple access for downlink communication systems: bridging, generalizing, and outperforming SDMA and NOMA[J]. EURASIP Journal on Wireless Communications and Networking, 2018, 2018: 133.

来源：[Springer 正式文章](https://link.springer.com/article/10.1186/s13638-018-1104-7) · [Crossref](https://api.crossref.org/works/10.1186/s13638-018-1104-7)。这里卷号确为 `2018`；原刊以 133 定位，不将数据库平台期号或内部 PDF 页数混入。

<a id="conference"></a>
## 4. 会议论文：会议版与预印本分开

**IEEE**　J. Achiam, D. Held, A. Tamar, and P. Abbeel, “Constrained policy optimization,” in *Proc. 34th Int. Conf. Mach. Learn.*, Sydney, NSW, Australia, 2017, pp. 22–31.

**HIT**　ACHIAM J, HELD D, TAMAR A, et al. Constrained policy optimization[C]//PRECUP D, TEH Y W. Proceedings of the 34th International Conference on Machine Learning. [S.l.]: PMLR, 2017: 22-31.

来源：[会议正式单篇](https://proceedings.mlr.press/v70/achiam17a.html) · [同卷目录](https://proceedings.mlr.press/v70/)。Sydney 是会议举行地。示例按正式会议录著录，出版地未查明，不代填 Sydney；该版没有查到 DOI，不借 arXiv 标识。HIT 文末省略第四位作者，库中仍保留全部四人。

<a id="thesis"></a>
## 5. 学位论文：授予信息以题名页为准

**IEEE**　D. Ho, “Control of unknown dynamical systems: Robustness and online learning of feedback control,” Ph.D. dissertation, California Inst. Technol., Pasadena, CA, USA, 2024, doi: 10.7907/fb64-vk24.

**HIT**　HO D. Control of unknown dynamical systems: robustness and online learning of feedback control[D]. Pasadena: California Institute of Technology, 2024.

来源：[Caltech 题名页](https://thesis.caltech.edu/16177/03/thesis.pdf#page=1) · [学校档案](https://thesis.caltech.edu/16177/) · [DataCite](https://api.datacite.org/dois/10.7907/fb64-vk24)。作者按题名页及登记的 Dimitar Ho；学校档案的完整姓名带 Mi，是同一记录的署名变体。封面论文年是 2024，不用 2023 答辩年。学校档案的 Option 不等于院系，不猜填。

<a id="book"></a>
## 6. 专著：版次和印刷标识对应

**IEEE**　R. S. Sutton and A. G. Barto, *Reinforcement Learning: An Introduction*, 2nd ed. Cambridge, MA, USA: MIT Press, 2018.

**HIT**　SUTTON R S, BARTO A G. Reinforcement learning: an introduction[M]. 2nd ed. Cambridge, MA: MIT Press, 2018.

来源：[作者版次页](http://incompleteideas.net/book/the-book-2nd.html) · [美国国会图书馆印刷版书目](https://lccn.loc.gov/2018023826/mods)。2018 是第二版印刷出版年；作者页上的公开 PDF 文件名带 2020，但不代表正式版年。这里不借其他载体的 DOI。引整本不写任意页码；确引一段再按目标规则给定位。

<a id="chapter"></a>
## 7. 书章：章节作者不是整书编辑

**IEEE**　S. Schulz, R. Stegwee, and C. Chronaki, “Standards in healthcare data,” in *Fundamentals of Clinical Data Science*, P. Kubben, M. Dumontier, and A. Dekker, Eds. Cham, Switzerland: Springer, 2019, pp. 19–36, doi: 10.1007/978-3-319-99713-1_3.

**HIT**　SCHULZ S, STEGWEE R, CHRONAKI C. Standards in healthcare data[M]//KUBBEN P, DUMONTIER M, DEKKER A. Fundamentals of clinical data science. Cham: Springer, 2019: 19-36.

来源：[Springer 章记录](https://link.springer.com/chapter/10.1007/978-3-319-99713-1_3) · [同版书及编者](https://link.springer.com/book/10.1007/978-3-319-99713-1) · [章 DOI 登记](https://api.crossref.org/works/10.1007/978-3-319-99713-1_3)。章首次上线于 2018 年末；这里引用编入 2019 年书的章节，不换成整书 DOI。

<a id="standard"></a>
## 8. 标准：先锁定正式编号和版本

**IEEE（Internet Standard）**　*The JavaScript Object Notation (JSON) Data Interchange Format*, Internet Standard 90 (RFC 8259), Dec. 2017. [Online]. Available: https://www.rfc-editor.org/info/std90

**HIT（不同文献，国标纸本）**　全国信息与文献标准化技术委员会. 信息与文献 都柏林核心元数据元素集: GB/T 25100—2010[S]. 北京: 中国标准出版社, 2010.

来源：[RFC Editor 标准登记](https://www.rfc-editor.org/info/std90) · [RFC 8259 正式文本](https://www.rfc-editor.org/rfc/rfc8259.html) · [RFC DOI 登记](https://api.crossref.org/works/10.17487/RFC8259)；HIT 据[指南附录 5](https://hitgs.hit.edu.cn/_upload/article/files/9d/52/c937ab6d47bd85bb5cdb44910f27/8052359c-a3f5-4385-aecf-ab0824e08f13.doc)的同版纸本例，示例引整份不带摘引页码。不是所有 RFC 都是 Internet Standard，也不能把技术报告写为标准。旧版本的例子不宣称是现行版本。

<a id="report"></a>
## 9. 技术报告：出版机构不同就看相应版次

**IEEE**　ETSI, “5G; study on channel model for frequencies from 0.5 to 100 GHz,” ETSI, Sophia Antipolis, France, Tech. Rep. ETSI TR 138 901, ver. 17.0.0, Apr. 2022.

**HIT**　ETSI. 5G; study on channel model for frequencies from 0.5 to 100 GHz: ETSI TR 138 901 V17.0.0[R/OL]. Sophia Antipolis: ETSI, 2022[2026-12-05]. https://www.etsi.org/deliver/etsi_tr/138900_138999/138901/17.00.00_60/tr_138901v170000p.pdf.

来源：[ETSI 同版报告封面及出版信息](https://www.etsi.org/deliver/etsi_tr/138900_138999/138901/17.00.00_60/tr_138901v170000p.pdf)。引用 ETSI 2022 年 4 月版，不把 3GPP 源版编号和历史日期拼在一起；HIT 条目指向在线报告。

<a id="preprint"></a>
## 10. 预印本：标明实际用的版本

**IEEE**　W. Xu, J. Jiang, L. Deng, and D. H.-K. Tsang, “A Lyapunov drift-plus-penalty method tailored for reinforcement learning with queue stability,” 2025, arXiv:2506.04291v1.

**HIT（只有院系接受预印本时才复用）**　XU W, JIANG J, DENG L, et al. A Lyapunov drift-plus-penalty method tailored for reinforcement learning with queue stability[Z/OL]. arXiv(2025-06-04)[2026-12-05]. https://arxiv.org/abs/2506.04291v1. DOI: 10.48550/arXiv.2506.04291.

来源：[arXiv v1](https://arxiv.org/abs/2506.04291v1) · [DataCite](https://api.datacite.org/dois/10.48550/arXiv.2506.04291)。`v1` 路径锁版本，DOI 对应整个预印本记录。附录 5 未独列预印本；这里按旧版「其他在线资源」示范，不套用 2025 版 `[PP/OL]`，不当作该校保证收录的类别。

<a id="web-page"></a>
## 11. 网页：用网页作者，不用站点代署名

**IEEE**　Ł. Langa. “PEP 602 – Annual release cycle for Python.” Python Enhancement Proposals. Accessed: Dec. 5, 2026. [Online]. Available: https://peps.python.org/pep-0602/

**HIT**　LANGA Ł. PEP 602: annual release cycle for Python[EB/OL]. (2024-05-28)[2026-12-05]. https://peps.python.org/pep-0602/.

来源：[PEP 正式网页](https://peps.python.org/pep-0602/)（页首作者、页尾修改日期）。这里引用的是文档网页，不是 Python 发行版。

<a id="software"></a>
## 12. 软件：发布版号与日期成对

**IEEE**　Python Software Foundation. *Python 3.13.0*. (Oct. 7, 2024). Python.org. Accessed: Dec. 5, 2026. [Online]. Available: https://www.python.org/downloads/release/python-3130/

**HIT**　Python Software Foundation. Python[CP/OL]. 3.13.0. (2024-10-07)[2026-12-05]. https://www.python.org/downloads/release/python-3130/.

来源：[Python 官方发布页](https://www.python.org/downloads/release/python-3130/)。按发布版引用软件，不能把版本替换成当前最新版或用项目首页顶替。HIT 用附录 5 计算机程序标志；目标若另有软件规范，以其为准。

<a id="dataset"></a>
## 13. 数据集：DOI 应落在数据记录

**IEEE**　R. A. Fisher, 1936, “Iris,” UCI Machine Learning Repository, doi: 10.24432/C56C76.

**HIT**　FISHER R A. Iris[DS/OL]. UCI Machine Learning Repository, 1936[2026-12-05]. https://archive.ics.uci.edu/dataset/53/iris. DOI: 10.24432/C56C76.

来源：[UCI 数据记录](https://archive.ics.uci.edu/dataset/53/iris) · [DataCite](https://api.datacite.org/dois/10.24432/C56C76)。按仓库建议引用及登记记录采用 1936，不将它解释为平台上线年。不猜发布版号。

<a id="compile"></a>
## 兼容性与最小编译

| 文件 | 看到的结果与适用范围 |
|---|---|
| [`ieee-manual.tex`](../examples/ieee-hit/ieee-manual.tex) / [`hit-manual.tex`](../examples/ieee-hit/hit-manual.tex) | 两份各 13 条，保留所示字段和样式；HIT 用最小中文文档演示上标方括号，非完整校级模板。手写条目适合已有手写书目的项目。 |
| [`common.bib`](../examples/ieee-hit/common.bib) + [`ieee-bib.tex`](../examples/ieee-hit/ieee-bib.tex) | 期刊／书／章／会议 4 条共用数据。实测 `IEEEtran.bst` 1.14 不输出期刊和章节的 `doi`，保留 `journal` 全称，会议不补会址。投稿要求缩写、DOI 或会址时须另核输出；不能用改坏元数据的办法强行补齐。 |
| [`common.bib`](../examples/ieee-hit/common.bib) + [`hit-bib.tex`](../examples/ieee-hit/hit-bib.tex) | 用实际项目的 `gbt7714-numerical-quanjiao.bst` 对照。实测它输出全角标点，带 DOI 的期刊／章节分别标 `［J/OL］`／`［M/OL］`、附 DOI；带 URL 的会议标 `［C/OL］`。这是该 `.bst` 的结果，不是指南纸本范例。 |

文章号例没有把编号冒充 `pages`，也没有把 `biblatex` 的 `eid` 塞给不读它的 `.bst`。专门类型或语言超出实际模板支持时，先交正确文本；仅在手写书目或用户确认改用手写后交 `\bibitem`。不同 LaTeX 后端不共用同一个「万能」条目。

**复现**：把 [`examples/ieee-hit/`](../examples/ieee-hit/) 的文件复制到独立目录后执行。IEEE 样例需 TeX 发行包安装 `IEEEtran`，HIT 样例需 `ctex`／`natbib`／Fandol。`hit-bib` 另需项目的同名 `.bst`（在搜索路径或编译目录），仓库不分发用户的模板。

```sh
pdflatex -halt-on-error ieee-manual.tex
pdflatex -halt-on-error ieee-manual.tex
xelatex -halt-on-error hit-manual.tex
xelatex -halt-on-error hit-manual.tex

pdflatex -halt-on-error ieee-bib.tex
bibtex ieee-bib
pdflatex -halt-on-error ieee-bib.tex
pdflatex -halt-on-error ieee-bib.tex

# 仅在已配置项目 .bst 时：
xelatex -halt-on-error hit-bib.tex
bibtex hit-bib
xelatex -halt-on-error hit-bib.tex
xelatex -halt-on-error hit-bib.tex
```

查看最终 PDF 以及 `.bbl`，核对编号、字形、文章号、DOI、访问日期和版次。能编译仅证明源码可运行，不能代替同版核验和目标样式判定。APA、通用 GB/T 7714—2025、专利和整本会议录等进阶情形见[其他范例](examples.md)；不要把另一版的类型码直接搬进校级模板。
