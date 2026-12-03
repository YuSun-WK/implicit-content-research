# 旧实验分支研究结论摘录（删除分支前）

本页仅保留分支中对后续判断必要的结论与出处；不恢复旧实验代码、预测、数据或权重。原始 commit 与历史 PR 仍可按 SHA 追溯，分支删除不代表历史提交已被抹除。

| 来源 | 需保留的结论 | 证据边界 |
|---|---|---|
| `experiments/h1-k3-review-prep-20261117`，`4eb98bee31a6182bcf8e1ee724679460da008686:03_experiments/h1_k2_research_audit/H1_K2_Executive_Decision.md` | H1-K2 总裁决 PIVOT；图文联合隐含风险方向保留，“表示衰减”当前方法论文 NO-GO；先审查动作、对象和可见证据的条件依赖。 | 旧 36 对探索性证据不能证明同一风险在融合中丢失；人类盲审、统一提示和跨模型验证未完成。 |
| `repro/trace-aaai2026-20261119`，`0f50a5fccd88a0e95186734e708bac11038f1687:06_experiments/repro_trace/Gate_Decision.md` | TRACE 的 Stage 2 记录为 DATA_BLOCKED。 | FHM 原图、split 标签授权与原始 Caption 及固定 CLIP 权重未齐；单 Batch 优化更新未实测。 |
| `experiment/sija-post-reconstruction-gap-20261117`，`aa3174262ee2ab5692912f0e10eebeba8682dc29:06_experiments/SIJA_post_reconstruction_gap/06_Final_Verdict.md` | SIJA-FA2 为 BLOCKED / INCONCLUSIVE；Post-Reconstruction Gap 未建立，不能称 NO-GO。 | 独立金标为 0；匹配良性 Cue 与指定 4B 权重不足；不建议继续扩大 GPU 推理。 |
| 同一 SIJA 分支，`aa3174262ee2ab5692912f0e10eebeba8682dc29:06_experiments/SIJA_feasibility_audit/SIJA_Feasibility_Verdict.md` | 早期 feasibility 为 CONDITIONAL GO，仅支持低成本 Guard 诊断。 | 不是忠实复现或新方法立项依据；作者数字不是独立结果。 |
| `repro/thinkingguard-full-20261119`，`b4f4a58243091f1d782681f46f69ce052bd696ad:06_experiments/repro_thinkingguard_full/README.md` | 独立复现分支当时的状态为计划与数据/解析门槛，不能将旧 36 对统一协议结果写成 868 对五阶段新结果。 | 该分支继承 H1-K3 历史树，以上 H1-K2 决策一并适用。 |

以上是旧记录的提要，不是本轮新实验或对旧数据的重新核算。
