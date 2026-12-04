# 当前研究文献库

服务于[当前研究目标](../../00_management/research/research_goal.md)：图文单模态各自安全、联合后不安全的风险检测；先在 TriggerBench 上建立可比较基线，后续视结果拓展 ImpForge、VLSU。这里登记候选文献，**登记不代表论文身份、CCF 等级、代码可用性或方法可复现已核验**，也不代表已选定基线或启动实验。

- [统一论文索引](papers.csv)：45 个用户提供的条目，每篇一行。`主类别`区分核心研究、方法迁移、相邻领域及通用方法；当前 39 条尚无正式阅读卡。每行分别记录论文身份来源、正式发表 Track 与 CCF 分类依据；代码、权重及复现条件仅反映已取得的公开证据，不代表本地复现通过。
- [已完成的六篇正式阅读卡](cards/)：P034 CrossGuard、P037 VLSBench、P038 VLSU、P039 ThinkingGuard、P040 Meerkat-VL、P041 SIUO。已有卡片记录静态审计范围；未据此宣称 GPU 复现。
- [跨论文综合](synthesis/)：当前研究的综合材料放在此处；已有历史综合见[归档](../archive/implicit_content/synthesis/)。

`Beaver-Guard-V` 是 Safe RLHF-V 论文中的 guard，`PerspectiveVision` 是 UnsafeBench 论文中的分类器；两组各登记为一篇作品。`MULTIGUARD` 是正式论文题名，`OMNIGUARD` 是论文提出的方法，登记为同一作品。首篇复现框架按下文的轻量化筛选标准确定；索引里未确认的字段不能用于基线决策。

## CCF 分类与发表身份

统一按 [CCF 第七版目录（2026-03-31）](https://www.ccf.org.cn/Academic_Evaluation/By_category/2026-03-31/870181.shtml)及[目录 PDF](https://lib.ecnu.edu.cn/_upload/article/files/e2/d9/dd45764345088869915f6b3617a4/28891f1f-eb8a-4000-a279-6e7141d92488.pdf)核验。会议级别只适用于正式发表的 Full/Regular 长文；Findings、Demo/Video、Short、Workshop 等不计入，参见 [CCF 说明](https://www.ccf.org.cn/service/)。论文身份来源、发表类型与 CCF 分类依据分列，不能凭会议名称把非收录 Track 标为 CCF-A。索引有 30 篇 CCF-A、4 篇 CCF-B、3 篇不计入、7 篇仅确认预印本、1 篇 Track 待核验；P039 虽有 ACM MM 2026 DOI，尚缺官方 Regular/Main Track 证据，暂不计入已核实 CCF-A。COLM 2025 的 P049 已确认正式发表，但 COLM 未列入该版 CCF 目录。

## 首篇轻量基础框架筛选（当前优先任务）

以[当前研究意图](../../00_management/research/research_goal.md)为准。开发基线与最终论文竞争基线分开管理。

- 优先寻找 2025–2026 年 CCF-A 正式发表的成熟图文风险检测方法，可扩展至广义多模态安全、表示检测、可迁移的有害 Meme 检测等领域；不限于本索引的 45 篇作品，不要求原任务即严格联合隐含风险。
- 优先冻结 MLLM/VLM + 轻量分类头/表示模块、简单 LoRA/PEFT、轻量对比学习等；输出 Safe/Unsafe 或短标签。第一阶段不选择依赖 RL、复杂 CoT、MCTS/多轮搜索、全参数微调或昂贵数据生成的完整方法作为重点复现对象。
- 核验公开实现、可训练性、目标任务映射、资源预算及模块扩展性。先在 TriggerBench 训练与测试建立开发基线，再探索路线 A/B，之后 ImpForge、VLSU。**尚无选定的首篇复现框架。** 不把下表作为首选复现 shortlist。

## 直接相关竞争基线及评测参考（非当前优先复现名单）

| 作品 | 已核实的公开材料 | 当前研究角色与限制 |
|---|---|---|
| [P034 CrossGuard](https://aclanthology.org/2026.acl-long.1178/) | ACL 2026 Main Long；[仓库](https://github.com/ZhangXu0963/CrossGuard)的 [run.yaml](https://github.com/ZhangXu0963/CrossGuard/blob/main/train_crossguard/run.yaml) 使用 ImpForge、SFT + LoRA；红队数据生成另含 PPO；公开评测示例为 SIUO | 暂缓首选复现完整框架，保留竞争对照；Guard 本身并非 RL 训练，完整权重、数据交叠及公平评测待核验 |
| [P039 ThinkingGuard](https://doi.org/10.1145/3767308.3835707) | ACM MM 2026 DOI；[仓库](https://github.com/FroggyChen/ThinkingGuard)有推理脚本及 [8B 权重](https://huggingface.co/Sandy124/ThinkingGuard-8B)，论文报告 SA-MCTS、DPO；公开训练入口和 Regular/Main Track 待核验 | 暂缓首选复现，保留公开权重推理竞争对照；其原研究使用 TriggerBench，须核验数据划分及重叠 |
| [P043 ShieldVLM](https://doi.org/10.1145/3746027.3755711) | ACM MM 2025 Regular Paper；[仓库](https://github.com/thu-coai/ShieldVLM)有推理脚本及训练配置，基于 Qwen2.5-VL-7B-Instruct 的 Full SFT；[权重](https://huggingface.co/thu-coai/ShieldVLM-7B-qwen)公开 | 暂缓首选复现，保留竞争对照；全参数训练成本未实测，标签及数据交叠待核验 |
| [P044 MMSafeAware](https://aclanthology.org/2025.acl-long.832/) | ACL 2025 Main Long；[仓库](https://github.com/Jarviswang94/MMSafetyAwareness)有 1,500 图文对和结果材料，未见独立 Guard 训练入口 | Benchmark 与 Safe/Unsafe 评测设计参考，不是现成可训练模型 |

竞争基线可采用公开权重公平评测，不要求完整重训。公开代码、训练入口、权重及可迁移性仍须分别核验。未实测的成本不写成已通过；论文直接相关程度与首篇轻量复现优先级无必然对应关系。
