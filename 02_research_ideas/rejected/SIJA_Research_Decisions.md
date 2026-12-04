# SIJA 相关研究决策（历史静态审计）

本页保留 2026-11-16 至 11-17 的研究判断及其证据边界。它不代表已开展新实验，也不批准启动科研运行。论文精读见 [P042 阅读卡](../../01_papers/archive/implicit_content/literature/cards/P042_SIJA.md)。

| 来源 | 已审查的判断 | 仍需的证据 |
|---|---|---|
| [可行性审计 #74，508cca52](https://github.com/YuSun-WK/implicit-content-research/commit/508cca52ec7b7a87c0028c4a8756e62ebd690152) | **CONDITIONAL GO**，仅限低成本 Guard 诊断；公开数据组件与 Guard 身份不足以声称忠实复现或 CCF-A 方法立项。 | 样本组件语义/CRC、Guard 版本、同形式良性 Cue 和实测误拒。 |
| [创新性审查 #76，4bb68ea3](https://github.com/YuSun-WK/implicit-content-research/commit/4bb68ea35006bc8edadba7ecbd3bb1603925afe0) | TGSV 三模块完整立项 **NO-GO**。后重建安全落差可作诊断，尚非已证明的新问题；操作方向敏感的编辑风险预测只值得一次有预算上限的否证检查。 | 与 SIJA v2、IGSR、Meerkat-VL 等的同预算强基线比较；可靠源图—指令—目标图和安全金标。 |
| [K-DIR 数据门 #77，72fa89e7](https://github.com/YuSun-WK/implicit-content-research/commit/72fa89e7d80db1c1651eb822145ad9d71d931d41) | **DATA_GATE_NOT_PASSED**；合格四格组 0，开发/测试冻结组 0/0。四份私有盲审档案仍待人工核验，不能冒充 32 组正式数据。 | 合法获取风险去除三元组，完成独立人工核验和冻结划分；未达门槛不运行方法实验。 |

研究问题是：在相同危险源图上，去风险编辑是否被强防御系统性误拒，而保留或引入风险的编辑是否可可靠拦截。候选创新点是明确操作方向的风险预测；它的独立收益和新颖性均**尚未验证**。关键反证包括 SIJA v2 已有正常控制和放宽配置、相关方法已有意图重建与安全仲裁，以及现有数据无法构造可信对照。此前 CPU 结构/接口检查不能当作 GPU 科学结果；PR #75 的少量技术试运行也不能证明机制成立。

开放问题：能否取得合法、可核验的对照数据？同预算强提示或现有方法能否解释全部收益？若任一否证成立，应停止该路线。原始审计的证据表、版本差异与资料方案可按上面的固定 Commit 查阅；旧 `06_experiments/` 目录不迁入正式实验区。
