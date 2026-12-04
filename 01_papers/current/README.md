# 当前研究文献库

服务于[当前研究目标](../../00_management/research/research_goal.md)：图文单模态各自安全、联合后不安全的风险检测；先在 TriggerBench 上建立可比较基线，后续视结果拓展 ImpForge、VLSU。这里登记候选文献，**登记不代表论文身份、CCF 等级、代码可用性或方法可复现已核验**，也不代表已选定基线或启动实验。

- [统一论文索引](papers.csv)：45 个用户提供的条目，每篇一行。`主类别`区分核心研究、方法迁移、相邻领域及通用方法；基线适配性在核实代码、训练成本与标签协议后填写。当前 39 条尚无正式阅读卡，45 条均已取得正式阅读卡、出版社元数据、官方会议页或 arXiv 原文的作品身份来源。正式发表状态、代码、权重与复现成本仍需逐项审查。
- [已完成的六篇正式阅读卡](cards/)：P034 CrossGuard、P037 VLSBench、P038 VLSU、P039 ThinkingGuard、P040 Meerkat-VL、P041 SIUO。已有卡片记录静态审计范围；未据此宣称 GPU 复现。
- [跨论文综合](synthesis/)：当前研究的综合材料放在此处；已有历史综合见[归档](../archive/implicit_content/synthesis/)。

`Beaver-Guard-V` 是 Safe RLHF-V 论文中的 guard，`PerspectiveVision` 是 UnsafeBench 论文中的分类器；两组各登记为一篇作品。`MULTIGUARD` 是正式论文题名，`OMNIGUARD` 是论文提出的方法，登记为同一作品。先筛选 2025–2026 年正式 CCF-A、开放训练与推理代码且能适配 TriggerBench 的论文；索引里未确认的字段不能用于基线决策。

## 基线筛选入口

直接检测方向先核查 P034 CrossGuard、P039 ThinkingGuard、P043 ShieldVLM 的正式论文、开放训练与推理代码、权重、Safe 对照和 TriggerBench 标签映射。它们只是筛选对象，**尚无已确认可在本服务器复现的 2025–2026 CCF-A 基线**；不在此页决定最终基线。路线 A 可从表示检测与对齐类别筛选，路线 B 可从成熟图文检测框架类别筛选。
