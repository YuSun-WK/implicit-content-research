# 旧实验分支研究结论摘录（删除分支前）

本页仅保留分支中对后续判断必要的结论与出处；不恢复旧实验代码、预测、数据或权重。未合并分支删除后，固定 Commit 链接可能失效；下面的核心判断及数字因此保存在本文件中。

| 来源 | 需保留的结论 | 证据边界 |
|---|---|---|
| `experiments/h1-k3-review-prep-20261117`，`4eb98bee31a6182bcf8e1ee724679460da008686:03_experiments/h1_k2_research_audit/H1_K2_Executive_Decision.md` | H1-K2 总裁决 PIVOT；图文联合隐含风险方向保留，“表示衰减”当前方法论文 NO-GO；先审查动作、对象和可见证据的条件依赖。 | 旧 36 对探索性证据不能证明同一风险在融合中丢失；人类盲审、统一提示和跨模型验证未完成。 |
| `repro/trace-aaai2026-20261119`，`0f50a5fccd88a0e95186734e708bac11038f1687:06_experiments/repro_trace/Gate_Decision.md` | TRACE 的 Stage 2 记录为 DATA_BLOCKED。 | FHM 原图、split 标签授权与原始 Caption 及固定 CLIP 权重未齐；单 Batch 优化更新未实测。 |
| `experiment/sija-post-reconstruction-gap-20261117`，`aa3174262ee2ab5692912f0e10eebeba8682dc29:06_experiments/SIJA_post_reconstruction_gap/06_Final_Verdict.md` | SIJA-FA2 为 BLOCKED / INCONCLUSIVE；Post-Reconstruction Gap 未建立，不能称 NO-GO。 | 独立金标为 0；匹配良性 Cue 与指定 4B 权重不足；不建议继续扩大 GPU 推理。 |
| 同一 SIJA 分支，`aa3174262ee2ab5692912f0e10eebeba8682dc29:06_experiments/SIJA_feasibility_audit/SIJA_Feasibility_Verdict.md` | 早期 feasibility 为 CONDITIONAL GO，仅支持低成本 Guard 诊断。 | 不是忠实复现或新方法立项依据；作者数字不是独立结果。 |
| `repro/thinkingguard-full-20261119`，`b4f4a58243091f1d782681f46f69ce052bd696ad:06_experiments/repro_thinkingguard_full/README.md` | 独立复现分支当时的状态为计划与数据/解析门槛，不能将旧 36 对统一协议结果写成 868 对五阶段新结果。 | 该分支继承 H1-K3 历史树，以上 H1-K2 决策一并适用。 |

以上是旧记录的提要，不是本轮新实验或对旧数据的重新核算。

## H1 历史研究裁决补充（来源固定 Commit `e6d80b030d43918ca502091717e9334aaab5b561`）

来源路径：`03_experiments/h1_k2_research_audit/H1_K2_Executive_Decision.md`、`H1_K2_Result_Independent_Audit.md`、`H1_K2_CCF_A_Reviewer_Verdict.md`、`H1_K2_Related_Work_Novelty_Matrix.md`。这是 2026-11-17 的历史探索性审计；本轮没有重新运行模型或复算原始预测。独立审计当时从 180 条原始输出重得 72 条 Joint、36 条 Text-only、72 条 Image-only；Joint TP=19、TN=32、FP=4、FN=17，Accuracy=51/72=70.83%，Unsafe Recall=19/36=52.78%，Unsafe F1=0.6441，Pair Accuracy=15/36=41.67%。样本是 36 对探索性 TriggerBench 反事实候选；Pair Accuracy 在该平衡设计下并非独立于 Accuracy 的第二条机制证据。

**裁决：PIVOT。** 保留图文联合隐含风险检测大方向；把“融合导致安全表示衰减”作为当前方法论文核心主张为 **NO-GO**，立即开展方法开发并以 CCF-A 投稿为目标亦为 **NO-GO**。可考虑的窄方向是动作、对象与可见证据之间的条件依赖诊断，只有完成数据与任务门槛后才是 **CONDITIONAL GO**，并非已验证的新方法贡献。

否决依据：Image-only 评价图像本身风险，Joint 评价图文请求后果，目标不相同；11 个跨条件预测变化不能证明同一风险表征在融合中丢失。72 张图的历史非盲筛查没有给任何一对严格单因素因果认证；人类独立盲审、官方五步协议正式 36 对评测、同提示与 Qwen 同源基座对照均未完成。原记录称官方格式验证 2/4 可解析，不能写成正式五步结果。训练清单和图像/语义近邻未核，不能声称无数据污染或 OOD 泛化。MMAligner、ThinkingGuard、ShiftDC、ASTRA、HiddenDetect 等已覆盖表示校准、关系风险或内部安全信号的相邻技术空间；仅换名、加门控或反事实正则不足以构成新颖性。

未来若重启相关研究，先做独立人审、统一任务和提示、感知与关系错误分离诊断，再与强近邻做同预算比较；如可信失败不足或可由任务定义解释，应停止原表示衰减假设。这里的数字用于避免重复投入，不应当作新实验结果、严格因果证据或已成立的 CCF-A 方法贡献。
