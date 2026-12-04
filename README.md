# 多模态大模型安全与图文联合隐含风险检测研究知识库

这里是科研资料的正式入口。当前核心方向为 **T Safe + I Safe → T+I Unsafe 的图文联合隐含风险检测**，重点研究独立 External Guard Model、表示层技术迁移与低成本检测方法。开始新科研任务前先阅读 [当前研究意图与约束](00_management/research/research_goal.md)，研究方向的历史变化见 [决策记录](00_management/research/decision_log.md)。文献静态审计、研究假设与模型实测分开记录；当前尚无获准启动的正式新实验。

| 查找内容 | 入口 |
|---|---|
| 当前执行与协作规范 | [AGENTS.md](AGENTS.md) · [ResearchOps 统一规范](00_management/standards/researchops.md) |
| 研究目标、进度与决策 | [科研管理](00_management/README.md) · [研究目标](00_management/research/research_goal.md) · [进度](00_management/research/progress.md) |
| 论文阅读卡与文献索引 | [当前论文索引](01_papers/current/papers.csv) · [六篇正式阅读卡](01_papers/current/cards/) · [文献导航](01_papers/README.md) |
| 近两年图文风险检测基线筛选（尚未选定） | [当前文献库与候选筛选条件](01_papers/current/README.md) · [统一索引](01_papers/current/papers.csv) |
| 表示检测、安全对齐与框架迁移 | [方法迁移条目](01_papers/current/papers.csv) · [研究路线](00_management/research/research_goal.md) |
| 跨论文综合 | [当前研究综合入口](01_papers/current/synthesis/) |
| 历史广义隐晦信息检测资料 | [归档入口](01_papers/archive/implicit_content/README.md) |
| 创新点与否决结论 | [研究思路目录](02_research_ideas/README.md) · [SIJA 决策](02_research_ideas/rejected/SIJA_Research_Decisions.md) · [VLSU 候选](02_research_ideas/candidates/VLSU_Research_Decision.md) |
| 数据集 | [数据集说明](03_datasets/README.md) · [版本注册表](00_management/registry/datasets.yaml) |
| 正式实验 | [实验入口](04_experiments/README.md)；当前无正式新项目结果 |

**当前状态（2026-12-04）。** 历史阶段已完成 27 篇正式定稿阅读卡及 R8 综述；当前研究清单登记 45 条，其中六篇多模态方向论文有正式阅读卡。R8 仅供导师了解前期调研，不作为当前主攻方向或投稿成果。[P042 SIJA](01_papers/archive/implicit_content/literature/cards/P042_SIJA.md) 已全文精读，仍待用户审阅，不能算已批准定稿。SIJA 研究路线存在明确 NO-GO 和数据门阻塞；VLSU 闭环安全分类仅获有界数据审计的条件性建议，尚未验证创新收益。

**当前执行顺序。** 先筛选一篇 2025–2026 年 CCF-A 轻量图文风险检测基础框架（尚未选定），再以 TriggerBench 建立开发基线、分析失败机制，之后才决定路线 A/B；后续再扩展 ImpForge 与 VLSU。不要把 CrossGuard、ThinkingGuard、ShieldVLM 等直接相关复杂方法误当作默认首篇复现对象。详细门槛见 [研究目标](00_management/research/research_goal.md)。

**运行状态。** [ResearchOps 验收矩阵](00_management/audits/acceptance_matrix.csv) 中的 CPU 合成测试不等于真实 GPU 模型验收。正式科研自动运行、正式科研文件自动删除仍禁用。PR #85 是独立的 Windows 通知恢复诊断 Draft PR；科研仓库精简另走独立 PR。原始数据、模型权重、checkpoint、凭据和无独有价值的临时文件不入库。