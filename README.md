# 隐晦信息检测研究知识库

这里是已确认科研资料的正式入口。研究聚焦语境、语用和图文组合中的隐晦信息与安全风险；文献静态审计、研究假设和模型实测分开记录。当前尚无获准启动的正式新实验。

| 查找内容 | 入口 |
|---|---|
| 当前执行与协作规范 | [AGENTS.md](AGENTS.md) · [ResearchOps 统一规范](00_management/standards/researchops.md) |
| 研究目标、进度与决策 | [科研管理](00_management/README.md) · [研究目标](00_management/research/research_goal.md) · [进度](00_management/research/progress.md) |
| 论文阅读卡与文献索引 | [论文索引](01_papers/literature/papers.csv) · [阅读卡](01_papers/literature/cards/) · [来源索引](01_papers/literature/sources.csv) |
| 跨论文综合 | [综合报告](01_papers/synthesis/) |
| 当前正式综述 | [R8 正式 PDF](01_papers/survey/R8_submission/Survey_R8_Full_Rewrite.pdf) · [可编辑正文](01_papers/survey/R5_full_draft/Survey_Full_Draft.md) · [构建源码](01_papers/survey/R7_submission/source/) · [R8 QA](01_papers/survey/R8_submission/R8_Full_Rewrite_QA_Report.md) |
| 创新点与否决结论 | [研究思路目录](02_research_ideas/README.md) · [SIJA 决策](02_research_ideas/rejected/SIJA_Research_Decisions.md) · [VLSU 候选](02_research_ideas/candidates/VLSU_Research_Decision.md) |
| 数据集 | [数据集说明](03_datasets/README.md) · [版本注册表](00_management/registry/datasets.yaml) |
| 正式实验 | [实验入口](04_experiments/README.md)；当前无正式新项目结果 |

**当前状态。** 已完成 27 篇正式定稿阅读卡及 R8 正式综述；[P042 SIJA](01_papers/literature/cards/P042_SIJA.md) 已全文精读，仍待用户审阅，不能算已批准定稿。SIJA 研究路线存在明确 NO-GO 和数据门阻塞；VLSU 闭环安全分类仅获有界数据审计的条件性建议，尚未验证创新收益。服务器共享资产登记有 VLSU（部分图像）、ImpForge（来源输入与作者图像）、TriggerBench（完整）；使用前核对本地 registry 当前状态。

**运行状态。** [ResearchOps 验收矩阵](00_management/audits/acceptance_matrix.csv) 中的 CPU 合成测试不等于真实 GPU 模型验收。正式科研自动运行、正式科研文件自动删除仍禁用。最新未完成的研究任务通过[活动 PR 列表](https://github.com/YuSun-WK/implicit-content-research/pulls)进入；任务结束后更新此处或项目原有任务记录。

原始数据、模型权重、checkpoint、凭据和无独有价值的临时文件不入库。历史版本与审计路径可通过 Git Commit 查看；不得以旧快照替代当前验收状态。
