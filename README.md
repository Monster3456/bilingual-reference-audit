# Bilingual Reference Audit · 中英文参考文献核查

用于中文毕业论文与英文学术写作的参考文献检查、修订和样式转换。先确定目标学校或期刊的规范，不用稿件语言猜样式。

- **检查**：只交一份 HTML，不改原稿。默认只看格式、文献是否可证实／DOI 是否匹配、作者与题名等书目字段；逐条保留可展开的证据。
- **完善**：直接交所需的引文、BibTeX 或 LaTeX。缺证不补猜，查不到不判作虚构。
- **正文深查**：明确提出时，才逐条核对正文引注或论断与来源是否对应。

使用时把此仓库作为 `bilingual-reference-audit` 文件夹放入你的 Agent Skill 目录，由 [SKILL.md](SKILL.md) 入口加载。例如：「用 `bilingual-reference-audit` 检查附件的参考文献，按目标期刊规范，只审不改。」

脚本入口和数据格式见[增量核查](references/incremental.md)，多种类型和格式见[引文范例](references/examples.md)。在仓库根目录用环境指定的 Python 运行测试：

```text
<Python 解释器> -m unittest discover -s scripts -p "test_*.py" -q
```
