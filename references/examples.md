# 真实引文范例：按目标规范和文献类型选用

**使用法：只读相关小节。** 以下用公开、可回溯的文献演示；编号是各自示例，入正文后按目标文档重排。按提交方规范确定样式及版次，不把这里的范例覆盖学校或期刊的专门要求。

| 情况 | 读哪节 |
|---|---|
| 同一篇在 IEEE、APA、GB/T 及 BibTeX 怎么写 | [1](#ex01) |
| 中文期刊、英文文章号、已编卷期 vs. early access | [2](#ex02)、[3](#ex03) |
| 会议析出论文、整本会议录、书、书中章节 | [4](#ex04)–[7](#ex07) |
| 学位论文、标准、技术报告 | [8](#ex08)–[10](#ex10) |
| 预印本、数据集、软件 | [11](#ex11)–[13](#ex13) |
| 专利、正式网页通知 | [14](#ex14)、[15](#ex15) |

规范依据：[IEEE Reference Guide](https://journals.ieeeauthorcenter.ieee.org/wp-content/uploads/sites/7/IEEE_Reference_Guide.pdf)、[APA 7 官方范例](https://apastyle.apa.org/style-grammar-guidelines/references/examples)、[GB/T 7714—2025 官方状态](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C6CE52E55AC09B9C79A20AEA77CEDD14)及[标准全文（高校转载）](https://yjs.sbs.edu.cn/docs/2026-03/02e54eca1c234744accb1fd2e3864542.pdf)。本文 `GB/T 7714—2025` 标注采用顺序编码制；另有 `.bst` 实例是本仓库模板特例，不等同于国标新版。电子资源访问日期如出现，均为该例核验日期，复用时不能照抄。

<a id="ex01"></a>
## 1. 同一英文期刊论文：规范变，事实不变

**IEEE。** \[1] W. Dinkelbach, “On nonlinear fractional programming,” *Manage. Sci.*, vol. 13, no. 7, pp. 492–498, Mar. 1967, doi: 10.1287/mnsc.13.7.492.

**APA 7。** Dinkelbach, W. (1967). On nonlinear fractional programming. *Management Science, 13*(7), 492–498. https://doi.org/10.1287/mnsc.13.7.492

**GB/T 7714—2025（印刷刊版）。** \[1] Dinkelbach W. On nonlinear fractional programming[J]. Management Science, 1967, 13(7): 492-498.

**本仓库全角 `.bst` 实际书目呈现（说明兼容口径）。** \[1] DINKELBACH W. On nonlinear fractional programming［J］. Management Science，1967，13（7）：492-498.

**正文引注示意。** IEEE：`Dinkelbach [1]`；APA：`(Dinkelbach, 1967)`，直接引第 493 页可写 `(Dinkelbach, 1967, p. 493)`；GB/T 顺序编码：`文献[1]`，上标排版及引文页码位置服从目标规范。

**BibTeX 数据层（不是最终版式）。**

```bibtex
@article{dinkelbach1967nonlinear,
  author  = {Dinkelbach, Werner},
  title   = {On Nonlinear Fractional Programming},
  journal = {Management Science},
  year    = {1967},
  volume  = {13},
  number  = {7},
  pages   = {492--498},
  doi     = {10.1287/mnsc.13.7.492}
}
```

证据：[INFORMS 正式文章](https://pubsonline.informs.org/doi/abs/10.1287/mnsc.13.7.492?journalCode=mnsc)、[Crossref 精确登记](https://api.crossref.org/works/10.1287/mnsc.13.7.492)。编号、标点、显示 DOI 由样式处理；原作者全名和定位保留在库。

<a id="ex02"></a>
## 2. 中文期刊：保留汉字、原题及副题

**GB/T 7714—2025（印刷刊版）。** \[1] 刘宁波, 李佳, 王国庆, 等. 雷达对海探测试验与目标特性数据获取——海上目标多源观测数据集[J]. 雷达学报(中英文), 2025, 14(3): 754-780.

证据：[期刊正式文章及推荐引用](https://radars.ac.cn/article/doi/10.12000/JR25001)、[DOI 路由：ISTIC](https://doi.org/doiRA/10.12000/JR25001)。作者在书目显示层省略，数据层保留全名单。页面的抓取用 `citation_title` 只给主标题，正式推荐引用含副题；不要截掉副题。若英文稿要求转写或英译，仅从同篇官方双语记录取对应名字和标题；不要把译名当作另一个作品。

<a id="ex03"></a>
## 3. 文章号／网络首发：不是页码或新的一篇

**APA 7（文章号）。** Mao, Y., Clerckx, B., & Li, V. O. K. (2018). Rate-splitting multiple access for downlink communication systems: Bridging, generalizing, and outperforming SDMA and NOMA. *EURASIP Journal on Wireless Communications and Networking, 2018*, Article 133. https://doi.org/10.1186/s13638-018-1104-7

证据：[Springer 正式文章](https://link.springer.com/article/10.1186/s13638-018-1104-7)、[Crossref 登记](https://api.crossref.org/works/10.1186/s13638-018-1104-7)。出版社以 133 标文章号；不写成 `pp. 133–133`。注册数据里的平台期号与期刊展示不完全相同时读实际卷期。

**上线年与刊期年不同时：** Luo 与 Mao 的论文正式作 `2026, vol. 25, pp. 787–801` 时，不因 DOI 带 `2025` 改成年份 2025。仅在确认**尚未编卷期**时才用目标样式的 early-access／advance-online 模式，不预填卷期；代码或稿件明确引早期版时须保留版本证据。[作者正式书目](https://yijielinamao.github.io/publications.html)、[登记](https://api.crossref.org/works/10.1109/TWC.2025.3586919)。

<a id="ex04"></a>
## 4. 会议论文：识别论文集、作者、页码

**IEEE。** \[1] J. Achiam, D. Held, A. Tamar, and P. Abbeel, “Constrained policy optimization,” in *Proc. 34th Int. Conf. Mach. Learn. (ICML)*, Sydney, NSW, Australia, 2017, pp. 22–31.

**APA 7（按编辑论文集章节著录）。** Achiam, J., Held, D., Tamar, A., & Abbeel, P. (2017). Constrained policy optimization. In D. Precup & Y. W. Teh (Eds.), *Proceedings of the 34th International Conference on Machine Learning* (pp. 22–31). PMLR. https://proceedings.mlr.press/v70/achiam17a.html

证据：[PMLR 该文正式记录](https://proceedings.mlr.press/v70/achiam17a.html)、[会议录首页](https://proceedings.mlr.press/v70/)。未查得该版 DOI；不要用作者 arXiv 稿的 DOI。仅做过报告、未收入论文集时，不套以上格式。

<a id="ex05"></a>
## 5. 整本会议录：编辑不是论文作者

**APA 7。** Kushilevitz, E., & Malkin, T. (Eds.). (2016). *Theory of cryptography: 13th International Conference, TCC 2016-A, Tel Aviv, Israel, January 10–13, 2016, proceedings, part I*. Springer. https://doi.org/10.1007/978-3-662-49096-9

证据：[Springer 卷册](https://link.springer.com/book/10.1007/978-3-662-49096-9?page=1)、[登记](https://api.crossref.org/works/10.1007/978-3-662-49096-9)。这是 Part I 的整册标识；引用单篇时改用单篇作者、章级 DOI 和页码。

<a id="ex06"></a>
## 6. 专著：标第几版，不借用初版书评标识

**APA 7。** Sutton, R. S., & Barto, A. G. (2018). *Reinforcement learning: An introduction* (2nd ed.). MIT Press.

**GB/T 7714—2025（同一纸本版）。** \[1] Sutton R S, Barto A G. Reinforcement learning: an introduction[M]. 2nd ed. Cambridge, MA: MIT Press, 2018.

证据：[MIT Press 第 2 版](https://mitpress.mit.edu/9780262039246/reinforcement-learning/)、[作者版主页](http://incompleteideas.net/book/the-book-2nd.html)。印刷 ISBN `9780262039246` 用于身份核验；APA 成品不为查到了 ISBN 就额外附上。

<a id="ex07"></a>
## 7. 书中章节：核对哪一版分页

**GB/T 7714—2025（引用原纸本章）。** \[1] Shapley L S. A value for n-person games[M]//Kuhn H W, Tucker A W. Contributions to the theory of games: volume II. Princeton: Princeton University Press, 1953: 307-317.

证据：[出版社对 1997 重印的登记题名标明原书页码](https://api.crossref.org/works/10.1515/9781400829156-012)、[原书数字章登记](https://api.crossref.org/works/10.1515/9781400881970-018)。数字章登记页末为 318；两版本不拼字段，不把重印 DOI 作为 1953 原纸本标识。

<a id="ex08"></a>
## 8. 学位论文：机构库与学位授予单位分开

**APA 7（公开机构库中的博士论文）。** Lainez, G. (2019). *Assessing cultural and linguistic competencies in doctoral clinical psychology students* [Doctoral dissertation, Pepperdine University]. Pepperdine Digital Commons. https://digitalcommons.pepperdine.edu/etd/1039/

证据：[学校库原记录](https://digitalcommons.pepperdine.edu/etd/1039/)（`Date of Award`、`Degree Type`、`Degree Name`）。若用户提交的是未公开毕业论文，用目标对未发表学位论文的类型描述，不编造机构库链接。GB/T 7714—2025 对照 8.7：纸本用 `[D]`，电子版看载体标识、授予单位、授予年及访问路径，不把数据库当学校。

<a id="ex09"></a>
## 9. 正式标准：编号携带版次

**APA 7。** International Organization for Standardization. (2018). *Occupational health and safety management systems—Requirements with guidance for use* (ISO Standard No. 45001:2018). https://www.iso.org/standard/63787.html

**GB/T 7714—2025（国标纸本）。** \[1] GB/T 7714—2025 信息与文献 参考文献著录规则[S].

证据：[ISO 正式条目](https://www.iso.org/standard/63787.html)、[APA 标准范例规则](https://apastyle.apa.org/style-grammar-guidelines/references/examples/iso-standard-references)、[国标官方登记](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=C6CE52E55AC09B9C79A20AEA77CEDD14)、[国标第 8.9.2 条](https://yjs.sbs.edu.cn/docs/2026-03/02e54eca1c234744accb1fd2e3864542.pdf#page=22)。2025 版的此类标准编号在前；电子版按实际载体加访问路径。两种写法都锁实际版本，不把发布日期、实施日和版次混填。

<a id="ex10"></a>
## 10. 技术报告：TR 不等于标准

**IEEE。** \[1] 3GPP, “Study on channel model for frequencies from 0.5 to 100 GHz,” 3GPP TR 38.901, ver. 17.0.0, Mar. 2022.

证据：[3GPP 历史版本目录](https://www.3gpp.org/dynareport/38901.htm)、[ETSI 对应版封面](https://www.etsi.org/deliver/etsi_tr/138900_138999/138901/17.00.00_60/tr_138901v170000p.pdf)。例中著录 3GPP 的 2022 年 3 月版本；ETSI 转发为 2022 年 4 月，不把两家日期混写。若改引 ETSI 版，改用其编号和日期。

<a id="ex11"></a>
## 11. 预印本：把原链接锁到实际用的版本

**GB/T 7714—2025。** \[1] Xu W, Jiang J, Deng L, et al. A Lyapunov drift-plus-penalty method tailored for reinforcement learning with queue stability[PP/OL]. v1. arXiv(2025-06-04)[2026-12-04]. https://arxiv.org/abs/2506.04291v1. DOI:10.48550/arXiv.2506.04291.

证据：[arXiv v1](https://arxiv.org/abs/2506.04291v1)、[版本历史](https://arxiv.org/abs/2506.04291)、[DataCite](https://api.datacite.org/dois/10.48550/arXiv.2506.04291)。该 DOI 对应预印本记录，不承诺指向固定 v1；固定版本靠 `v1` 路径。不把预印本挂成期刊卷期。`[PP/OL]` 用于确认适用 2025 版时，不硬套旧模板；目标不允许预印本时不直接输出为可用。

<a id="ex12"></a>
## 12. 数据集：引用资源本身，不拿论文 DOI 顶替

**APA 7。** Fisher, R. A. (1936). *Iris* [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C56C76

**GB/T 7714—2025。** \[1] Fisher R A. Iris[DS/OL]. UCI Machine Learning Repository(1936)[2026-12-04]. https://archive.ics.uci.edu/dataset/53/iris. DOI:10.24432/C56C76.

证据：[UCI 数据页](https://archive.ics.uci.edu/dataset/53/iris)、[DataCite 完整署名与年份](https://api.datacite.org/dois/10.24432/C56C76)。这里沿仓库及登记采 1936 为作品年，不解释成平台上线年；未标明确发布版号，不编 `V1.0`。

<a id="ex13"></a>
## 13. 软件与代码：复现目的锁 release

**APA 7（确需引用特定版本时）。** Python Software Foundation. (2024). *Python* (Version 3.13.0) [Computer software]. https://www.python.org/downloads/release/python-3130/

证据：[官方版本页及发布日期、发布机构](https://www.python.org/downloads/release/python-3130/)。所需是执行环境版本，不以官方首页替代，也不改用更新版本。如果实引某项目代码的特定提交，优先从其 `CITATION.cff` 或发行存档取作者、发行年和持久链接，而非猜字段。

<a id="ex14"></a>
## 14. 专利：发明人、授权号和日期不是一回事

**IEEE。** \[1] L. Page, “Method for node ranking in a linked database,” U.S. Patent 6 285 999, Sep. 4, 2001.

**GB/T 7714—2025（授权文本的在线版）。** \[1] The Board of Trustees of the Leland Stanford Junior University. Method for node ranking in a linked database: US09/004,827[P/OL]. 2001-09-04. https://patentyogi.com/wp-content/uploads/2015/10/US6285999.pdf.

证据：[授权文本档案](https://patents.google.com/patent/US6285999B1/en)、[原始授权封面扫描件](https://patentyogi.com/wp-content/uploads/2015/10/US6285999.pdf#page=1)。2001-09-04 是所引授权文献日期，不写 1998 申请日。IEEE 此例使用发明人和授权号；GB/T 7714—2025 第 8.10 条使用申请者／所有者和申请号，同一份文献不是改标点就能转换。

<a id="ex15"></a>
## 15. 网页通知：用正文署名和可定位页面

**GB/T 7714—2025（网页）。** \[1] 哈尔滨工业大学学位评定委员会办公室. 关于发布《研究生学位论文或者实践成果写作指南》的通知[EB/OL]. (2025-03-31)[2026-12-04]. https://hitgs.hit.edu.cn/2025/0331/c17546a365618/page.htm.

证据：[发布页面正文署名和日期](https://hitgs.hit.edu.cn/2025/0331/c17546a365618/page.htm)。通知网页和它附带的各份写作指南不是同一作品：正文引用指南具体条文时应引用相关附件及其版本，而非只引通知。
