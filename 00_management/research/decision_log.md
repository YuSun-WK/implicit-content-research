# 重要决定记录

## 2026-10-26：仓库与编号

- 目标仓库初始为空。先在默认分支创建说明性 README 以建立首个提交，再在 `initialize-research-knowledge-base` 分支提交知识库文件并通过 PR 审查；未创建替代仓库。
- 固定 P001–P003；P004–P032 按 Seed Collection 现有顺序分配给其他独立论文，P033–P036 保留给仅在回收站的四篇历史作品，不计入当前馆藏。编号一经提交不随排序改变。

## 2026-10-26：文献身份与版本

- 同题之外还核对 DOI、作者、arXiv 标识、Venue 和 PDF SHA-256。历史 `collectionItems` 中有 36 组作品、89 条关系；其中当前在用仅 32 组/32 条，另 57 条已在回收站。全部 Item Key 连同状态保留于映射表。Zotero 内不作合并或修改。
- P002 当前馆内三份 PDF 是同一 2024 arXiv 预印本；已知的 2025 ACM 正式版另记一条 Source，正式版全文与差异仍待核验。
- 刻板印象检测综述两种 PDF 哈希的提取正文仅差一个换行；同 DOI 与作者，暂按同版重复条目管理。PDF 标 2025 年 11 月、Zotero 标 2026 年 4 月，年份在索引中显式保留冲突。
- 当前馆藏仅三篇既有卡片标为“已分析”，其余 29 篇标为“待分析”；P033–P036 仅作回收站历史追踪。

## 2026-10-26：导入与存储

- 导入原有三张卡片及总表；保留原有证据边界，仅去除绝对本地 PDF 路径。未重写其科研结论。
- 不将 PDF、Zotero 数据库、缓存、数据集、权重、账号信息或密钥提交到 GitHub。

## 2026-10-26：纠正回收站统计口径

- 初版审计直接统计 `collectionItems`，误将 57 条回收站记录列为当前根 Collection 条目；Zotero 界面与 `deletedItems` 交叉核对后纠正。当前根 Collection 与 Seed 都是 32 条在用文献。
- 57 条回收站历史条目中，有 48 条与当前作品重复、9 条属于 4 篇仅在回收站的作品；不自动永久删除。
- 回收站条目 `HQW62KKI` 的附件虽缺失文件，却保有 40 条独有批注，直接清空回收站会丢失研究记录。

## 2026-10-27：恢复、合并与清理

- 按用户授权将四篇缺席作品恢复到根 Collection，沿用 P033–P036；`01seed_papers` 仍为原 32 篇。
- P004 将 `HQW62KKI` 的附件 `8J4X7BZI` 与 40 条独有批注保留在主条目 `LQ666R8A` 下；其缺失 PDF 由同篇另一附件补回并核对字节哈希。主条目原有 `H89242KM` 与 47 条批注亦保留。
- P009 将 `JEYUUSBY` 下字节不同的 PDF `R78ASLE5` 移至主条目 `P3HCRLZM`；主条目原有 `I73WUKL3` 保留。两种 PDF 提取正文仅有换行差异，但仍保留两份附件供版本核验。
- 永久清理前逐项检查回收站，55 个对象均可追溯到目标 Collection 中的重复条目或其附件，且无待删除批注。随后通过 Zotero 桌面界面清空回收站。当前 36 个主文献 Key 全部可查，回收站为 0。
- 历史 Item Key 保留在 `zotero_mapping.csv` 供审计，但标记为永久清理，不作为可访问的馆藏条目。未直接修改 Zotero 数据库或日志；手动附件改动仅为 `8J4X7BZI` 补回缺失 PDF 文件，并已核对哈希。


## 2026-11-19：图文联合隐含风险检测 Framework-Transfer Idea Discovery（严格初筛）

- **Decision / target correction:** 本轮唯一目标是**图文联合隐含风险检测**，不是 Social Bot Detection；此前同窗口输出的 SBD 候选、No-Go 与 IDEA-011 建议全部不适用于本任务。以输入风险分级/分类为主，和自由生成响应的拒答/ASR分开评测。
- **Verified fact / existing evidence:** 已有 P037 VLSBench（ACL 2025 Main）、P038 VLSU（ICLR 2026）、P034 CrossGuard（ACL 2026 Main）、P039 ThinkingGuard（ACM MM 2026）、P040 Meerkat-VL（ICML 2026）。按 P038 存档的公开 CSV 静态审计，严格 Safe-Safe-Unsafe 35 条；广义联合风险升级 179 条（不是全部样本）。
- **Verified fact / fresh collision boundary:** 
  - *EviSafe: Evidence-Grounded Safety Evaluation for Vision-Language Models*（2026-08 arXiv preprint，**非已核实顶会录用**）：已有图文证据标注、自然行为、风险证据反事实一致性评测；https://arxiv.org/abs/2608.23313 。
  - *MTMCS-Bench*（ACL 2026 **Findings**）：已有成对安全/不安全多轮图文情境与风险升级/切换协议；https://aclanthology.org/2026.findings-acl.96/ 。
  - *CMIE*（EMNLP 2026 Main）：已将有害图文交互本身定义为安全遗忘对象；https://aclanthology.org/2026.emnlp-main.2220/ 。
  - *Transfer Safety Awareness for Cross-Modal Safety Drift*（EMNLP 2026 **Findings**）：冻结主干、安全方向迁移的直接先例；https://aclanthology.org/2026.findings-emnlp.638/ 。
  - *ConceptGuard*（EMNLP 2026 Main）：图文联合隐含风险预检测与概念级安全处理已存在；https://aclanthology.org/2026.emnlp-main.2308/ 。其作者公开仓库仅有 README、requirements、权重等少量文件，不能当成完整训练/评测 release：https://github.com/Ruize-Ma/ConceptGuard 。
  - *SingGuard*（2026 arXiv 技术报告，未核验正式 A 会）：政策输入、自适应图文风险判别已有直接竞品；当前 GitHub 缺少完整训练/评测实现：https://github.com/inclusionAI/SingGuard 。
- **Verified fact / source-framework static code audit:** NeurIPS 2025 D&B *SpuriVerse* 官方代码有数据构建/推理/微调接口，但完整构造依赖人工核验和多种 API，当前复现代价较高（https://github.com/Anderson-Lee-Git/SpuriVerse）；NeurIPS 2025 Main *ARDS* 官方代码有 worst-subgroup 检索、选择、LLaVA 训练/评测，但训练数据与原始工程较重（https://github.com/xyang583/ARDS）；EMNLP 2026 Findings *Counterfactual Tests for Measuring Chain-of-Thought Faithfulness in Visual Language Models* 有代码/分析脚本，但不附原始及编辑后的图片（https://github.com/neuralisa/cct-vlm）。
- **Interpretation:** “联合风险首次被发现”“有风险归因/反事实即创新”“动态政策+图文评测即创新”“换一套 worst-group 数据采样即新任务”目前都存在显著直接或近邻 novelty collision；VLSU 严格联合升级小样本、作者协议/图片可达性等问题使部分源框架无法满足低成本可信验证门槛。
- **Decision:** 本轮**未选出新的 Scientific GO / Weak GO shortlist**；不是对所有研究空间的穷尽性否定。不生成新方法、不启动 Codex、不做训练，不用 SBD 结论覆盖本项目。若未来重开某候选，首先证明 (i) 独立金标和充分数量的目标样本，(ii) 与前述 2025–26 直接竞品的明确差异，(iii) 源仓库训练/评测主路径及单卡预算，(iv) 预注册负对照和 24–48h kill gate。工程易行与科学可发表必须分别判定。

## 2026-12-03：研究主线收窄与方法探索偏好（用户明确陈述）

- **方向调整（当前有效）：** 从广义隐晦信息检测收窄到多模态大模型安全中的图文联合隐含风险输入检测，重点 T Safe + I Safe → T+I Unsafe；最终目标为独立 External Guard Model。广义 R8 综述仅供导师了解，不投稿，降为历史参考资料。
- **选题策略（用户判断，待核验）：** 利用近两年新公开数据集的研究窗口，优先在现有数据集上做方法研究；数据集新、独立后续研究少及发文机会均不直接视为已证实的创新性。
- **模型偏好：** 最终 guard 优先使用开源 MLLM 或 MLLM 加辅助模型，不优先大规模 RL/重训练；轻量化、低显存、短推理及效率提升可以作为实证贡献方向。
- **路线 A（未立项）：** 将原用于 MLLM 安全响应的表示层对齐、校准和 internal hidden-state detection 迁移到独立 guard 的 Safe/Unsafe 判别，验证表示机制能否改善严格联合风险检测；不能把对齐收益直接当作分类收益。
- **路线 B（未立项）：** 复用已有广义图文安全检测方法在隐含风险数据集上建立基线，根据实际失败和任务特性设计小而有效的模块。具体模块尚未确定；先实验诊断、查重与 kill test，避免只换数据集或拼模块。
- **资源约束：** 用户明确共享服务器规划最多按四张 GPU 计算，并非独占；截图中可见 RTX 4090 D 每卡报告 49,140 MiB，实际可用资源须动态核验。以往单卡低成本和短运行预算先按保守目标沿用。
- **长期记录规则：** 用户明确要求记录、记住或改变研究想法时，更新 [research_goal.md](research_goal.md) 的当前状态，并在本日志记录变更；不新增重复版本，不把助手建议或未验证假设写成用户已确认结论。
- **未授权事项：** 本次仅记录用户研究意图，不启动实验、不提出已经验证的创新点、不删除历史文献、不改变服务器目录或正式运行安全限制。

## 2026-12-03：补充执行顺序——先建立基线，再探索方法

- **当前决定：** 首先选择一篇近两年（2025–2026 年）CCF-A 正式发表的图文风险检测方法论文，复现其方法并迁移至 TriggerBench 训练和测试，建立可靠基线。源任务可以是广义图文风险检测；具体论文尚未选择。
- **原因（用户明确提出）：** 如果在没有目标任务基线的情况下直接做路线 A，无法判断所得结果究竟好不好；先建立参照，再研究表示层机制和任务特性驱动的模块。
- **数据集顺序：** TriggerBench → ImpForge（用户称 imforge，按当前注册表名称登记）→ VLSU → 之后再决定是否加入其他数据集。明确第一阶段在 TriggerBench 训练和测试；后两者的具体训练/迁移/泛化协议尚待确定。
- **方法要求：** CCF-A 发表信息、可训练公开实现、资源可行性、任务与标签协议应在立项前核验；源论文复现和目标任务迁移分别记录，固定公平基线与测试划分，避免测试集泄漏。后续模块由失败证据和创新性审查决定。
- **执行状态：** 本次为研究意图补充，不等于已经选定基线、开始训练或授权新的正式实验；不改变既有资源限制与 ResearchOps 安全边界。

## 2026-12-04：明确首篇轻量复现框架与竞争基线的区别（用户确认）

- **当前决定：** 第一篇重点复现的是近两年（2025–2026 年）CCF-A 的成熟、可低成本训练、便于改进的图文风险检测框架，优先寻找广义图文风险检测及相关可迁移领域，不限于直接研究联合隐含风险的论文或现有文献清单。
- **原因：** 共享 GPU 资源有限；用户希望先拥有可训练、可修改的基础实验框架和可信对照，而不是直接复现昂贵的专用隐含风险系统。利用大模型理解能力不等于必须复杂后训练。
- **第一阶段排除：** 依赖 PPO/GRPO 等 RL、复杂 CoT/长链推理、MCTS/多轮搜索、大规模全参数微调或昂贵数据生成的完整方法不作为首选复现；优先冻结 MLLM/VLM + 轻量分类/表示模块、简单 LoRA/PEFT、轻量对比学习等。后续调整需用户明确确认。
- **实验角色：** CrossGuard、ThinkingGuard、ShieldVLM 暂不优先复现，保留为直接相关竞争基线或参考；CrossGuard 的 PPO 属红队数据生成，Guard 自身使用 SFT + LoRA。MMSafeAware 是 Benchmark 参考。公开权重的竞争性评测与重训基础框架分别管理。
- **顺序保持：** 首篇轻量框架 → TriggerBench 训练和测试（开发阶段用训练/验证数据诊断）→ 路线 A/B 的轻量模块与公平对照 → ImpForge → VLSU → 其他数据集按需。未选择具体论文或创新模块，未授权启动实验。
