# 数据结构与编号规则

## 历史馆藏文件

- `01_papers/archive/implicit_content/literature/papers.csv`：每个独立研究作品一行，`当前馆藏状态` 保留历史馆藏与当前研究映射，Paper ID 永久不随排序变化。P001–P003 已固定；新增论文取下一个未使用编号。空白元数据表示尚未在馆藏中确认。
- `01_papers/archive/implicit_content/literature/zotero_mapping.csv`：每条 Zotero 文献记录一行，连接 Paper ID、Item Key、Collection、附件 Key、重复证据、读取状态和当前/回收站状态。数据库中的历史 Collection 关系不得直接当作在用馆藏。已清理的历史 Item Key 仍保留作审计追踪，明确标为不可再访问；两组需保留批注或 PDF 版本的附件 Key 已转到当前主条目。
- `01_papers/archive/implicit_content/literature/sources.csv`：每个来源或版本一行，记录 DOI、官方 PDF 链接、馆藏状态和原文核验状态。`官方PDF链接`为空表示尚未确认；可读本地附件不等于研究内容已核验。
- `01_papers/archive/implicit_content/literature/cards/`：已核验的逐篇阅读卡片；`batches/` 保存阶段性总表和审计。

## 版本与证据

同 DOI、同标题、同作者及相同 PDF 正文可判为重复馆藏条目；字节不同但正文等价时保留差异说明。预印本与正式发表版在 `sources.csv` 分别成行，不混用其页码和实验数字。若不同版本的结论发生实质变化，先审查后决定是否建立新 Paper ID。

年份优先使用已核验的正式出版信息；馆藏日期与 PDF 日期冲突时在索引中标注待核验，不静默覆盖。作者、Venue、DOI 的来源可为 Zotero 元数据或已核验原文，缺失则留空。研究任务、机制和关联类型只在全文阅读后填写；标题推测不计为已分析。

## 当前结构（2026-12-04）

`01_papers/archive/implicit_content/synthesis/` 保存方法与机制综合；`01_papers/archive/implicit_content/survey/` 保存综述；`02_research_ideas/` 保存 Gap、迁移与候选/通过/排除创新点；`03_datasets/` 保存数据集研究和评测协议；`04_experiments/` 保存代码、配置及实验记录；`00_management/` 保存统一规范与注册表。论文写作材料按研究项目归档。详细规则见 [researchops.md](researchops.md)。

新论文 PDF、数据库、全文缓存、数据集、权重、凭据、账号信息和绝对本地路径不入库；已批准保留的历史 R8 正式综述 PDF 是例外。

当前研究的 45 条阅读清单见 `01_papers/current/papers.csv`；既有 P034/P037–P041 正式阅读卡位于 `01_papers/current/cards/`。新增条目应核验身份与来源，历史 Paper ID 不重编号。
