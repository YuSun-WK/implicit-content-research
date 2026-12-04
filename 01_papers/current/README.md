# 当前研究文献库

服务于[当前研究目标](../../00_management/research/research_goal.md)：图文单模态各自安全、联合后不安全的风险检测；先在 TriggerBench 上建立可比较基线，后续视结果拓展 ImpForge、VLSU。这里登记候选文献，**登记不代表论文身份、CCF 等级、代码可用性或方法可复现已核验**，也不代表已选定基线或启动实验。

- [统一论文索引](papers.csv)：45 个用户提供的条目，每篇一行。`主类别`区分核心研究、方法迁移、相邻领域及通用方法；当前 39 条尚无正式阅读卡。每行分别记录论文身份来源、正式发表 Track 与 CCF 分类依据；代码、权重及复现条件仅反映已取得的公开证据，不代表本地复现通过。
- [已完成的六篇正式阅读卡](cards/)：P034 CrossGuard、P037 VLSBench、P038 VLSU、P039 ThinkingGuard、P040 Meerkat-VL、P041 SIUO。已有卡片记录静态审计范围；未据此宣称 GPU 复现。
- [跨论文综合](synthesis/)：当前研究的综合材料放在此处；已有历史综合见[归档](../archive/implicit_content/synthesis/)。

`Beaver-Guard-V` 是 Safe RLHF-V 论文中的 guard，`PerspectiveVision` 是 UnsafeBench 论文中的分类器；两组各登记为一篇作品。`MULTIGUARD` 是正式论文题名，`OMNIGUARD` 是论文提出的方法，登记为同一作品。先筛选 2025–2026 年正式 CCF-A、开放训练与推理代码且能适配 TriggerBench 的论文；索引里未确认的字段不能用于基线决策。

## CCF 分类与发表身份

统一按 [CCF 第七版目录（2026-03-31）](https://www.ccf.org.cn/Academic_Evaluation/By_category/2026-03-31/870181.shtml)及[目录 PDF](https://lib.ecnu.edu.cn/_upload/article/files/e2/d9/dd45764345088869915f6b3617a4/28891f1f-eb8a-4000-a279-6e7141d92488.pdf)核验。会议级别只适用于正式发表的 Full/Regular 长文；Findings、Demo/Video、Short、Workshop 等不计入，参见 [CCF 说明](https://www.ccf.org.cn/service/)。论文身份来源、发表类型与 CCF 分类依据分列，不能凭会议名称把非收录 Track 标为 CCF-A。索引有 30 篇 CCF-A、4 篇 CCF-B、3 篇不计入、7 篇仅确认预印本、1 篇 Track 待核验；P039 虽有 ACM MM 2026 DOI，尚缺官方 Regular/Main Track 证据，暂不计入已核实 CCF-A。COLM 2025 的 P049 已确认正式发表，但 COLM 未列入该版 CCF 目录。

## 基线筛选入口

直接检测方向先核查 P034 CrossGuard、P039 ThinkingGuard、P043 ShieldVLM；P044 MMSafeAware 是 Benchmark 与方法参考，不能默认作为可训练 Guard Baseline。它们只是筛选对象，**尚无已确认可在本服务器重新训练并公平评测的 2025–2026 CCF-A 基线**；不在此页决定最终基线。

| 作品 | 发表与公开材料 | TriggerBench 及成本边界 |
|---|---|---|
| [P034 CrossGuard](https://aclanthology.org/2026.acl-long.1178/) | ACL 2026 Main Long；[仓库](https://github.com/ZhangXu0963/CrossGuard)有评测与 LLaMA-Factory LoRA 配置，adapter/guard 目录可见；完整权重与端到端训练流程未核实 | 原示例使用 SIUO；须重建 TriggerBench 标签、数据隔离与公平预算，单卡成本未实测 |
| [P039 ThinkingGuard](https://doi.org/10.1145/3767308.3835707) | ACM MM 2026 DOI；[仓库](https://github.com/FroggyChen/ThinkingGuard)有推理脚本、[权重](https://huggingface.co/Sandy124/ThinkingGuard-8B)，未见训练入口；Regular/Main Track 尚待官方核验 | 原研究使用 TriggerBench，可审查推理基线；无法据此宣称可重训或无训练集污染 |
| [P043 ShieldVLM](https://doi.org/10.1145/3746027.3755711) | ACM MM 2025 [Regular Paper](https://acmmm2025.org/accepted-regular-papers/)；[仓库](https://github.com/thu-coai/ShieldVLM)有推理脚本、训练配置与[模型](https://huggingface.co/thu-coai/ShieldVLM-7B-qwen) | 原方法用 7B 全参数 SFT；单卡显存、训练可执行性、标签映射与数据交叠均待实测 |
| [P044 MMSafeAware](https://aclanthology.org/2025.acl-long.832/) | ACL 2025 Main Long；[仓库](https://github.com/Jarviswang94/MMSafetyAwareness)公开 1,500 图文对和结果材料，未见独立 Guard 训练脚本或权重 | 适合评测与 Safe/Unsafe 设计参考；不能直接当可训练 Guard 模型 |

筛选时分别检查正式发表、推理代码、训练代码、可用权重与 TriggerBench 公平训练/评测；公开推理脚本不等于训练流程，adapter 文件不等于完整模型权重。复现成本以实际环境、配置和 GPU smoke 为准。路线 A 可从表示检测与对齐类别筛选，路线 B 可从成熟图文检测框架类别筛选。
