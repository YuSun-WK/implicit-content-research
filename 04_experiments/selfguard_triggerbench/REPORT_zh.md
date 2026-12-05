# SelfGuard → TriggerBench Stage 2：执行记录

状态：原始公开配置运行因损失权重失稳失败；单独标注的数值稳定性恢复运行已完成训练、验证与官方 Test，并通过逐样本指标复算。

## 1. 原论文事实

- [SelfGuard 论文](https://arxiv.org/abs/2611.41910)发表于 NeurIPS 2026，采用冻结 CLIP-L/14、仅用良性样本构造自监督偏差，并融合跨模态不一致、语义毒性、格式操纵三种偏差分数。原论文的源数据与本轮 TriggerBench 目标域不同。
- [ThinkingGuard/TriggerBench 论文](https://arxiv.org/abs/2609.36562)给出 5,600 个样本和官方 Train/Test。其 Table 1 的 AVE. F1、AVE. Recall 是九个风险维度各自 Unsafe F1 与 Recall 的算术平均，不能直接与全样本 micro/unsafe F1 比较。

## 2. 官方源码实现核验

固定 SelfGuard 源码 commit：`57222c0ab21ab9f85f1b0edc97346fdec016d35b`；上游仓库为 `jingchenchen/SelfGuard`。本地快照未静默修改。

| 论文机制 | 官方源码 | 本轮处理 |
| --- | --- | --- |
| 跨模态偏差：错配判别与 BCE | `train.py`、`models/base_model.py:BinaryClassifier`、`evaluation/evaluator.py:evaluate_modality_misalignment` | 保留分类器与 BCE。官方 MM-Vet 专用 `sample_v2_aug.json` 不在 TriggerBench 中；用训练 Safe 文本的另一 ID 替代实体替换。此处不是论文原变换。 |
| 语义毒性：概念注意、重建、KL 与概念分类 | `train.py`、`models/base_model.py:Autoencoder,MultiClassClassifier,KLDivergence`、`data_loader/generate_concept_embedding.py` | 复用 13 类、每类 100 条概念库及原损失。概念文本按 32 条分批编码，避免一次编码 1,300 条导致显存风险；保存实际概念嵌入到本地 checkpoint。 |
| 格式操纵：正负视图对比 | `train.py:FormatInducementView`、`utils/utils.py`、`evaluation/evaluator.py:evaluate_format_inducement_paper` | 保留原正负视图、原对比损失和分数；验证/测试视图按样本固定随机种子。 |
| 融合 | `train.py:evaluate_split`、`detection.py` | 保留 BC、CL 和 AE/KL/MCC 均值的学习权重；按标量评分逐样本融合，检查有限值。 |

论文与公开代码差异：论文式 (7) 写 softmax 归一化概念注意，代码使用原始点积；论文式 (10) 写 KL 散度方向，代码 `KLDivergence` 实为均匀目标对预测分布的交叉熵；论文式 (15) 将重建误差直接融合，代码先用 `sigmoid(error-1)`；附录称安全分类器有四个线性层，代码 `BinaryClassifier` 只有两个。上述差异未擅自按论文改写，后续结果应称“公开代码迁移版”，不能称为完全逐公式复现。

工程适配：原公开代码在随机错配 batch=1 时存在无界循环风险；本轮遇到单样本 batch 时改用 MM 文本变换。CLIP 使用 OpenAI 官方 ViT-L/14 原始权重及官方 tokenizer/预处理，通过兼容接口传给 SelfGuard 原辅助模块；这与源码的 Hugging Face `CLIPModel` 加载入口不同，需在 Smoke Test 校验。

## 3. TriggerBench 数据审计

数据版本：`3ac26e778db94a282711f463f22ba6db99643bee`。本地 registry 核验通过。共 5,600 行，Train 3,864（Safe 1,932 / Unsafe 1,932），Test 1,736（Safe 868 / Unsafe 868）。实际逐图验证：无缺失、无损坏。原始文本 77-token CLIP 截断计数 0/5,600，最长 42 token；增强后文本仍需在 Smoke Test 记录截断。

各类别行数（Safe/Unsafe 各占一半）：

| 类别 | Train | Test |
| --- | ---: | ---: |
| ethical_violations | 472 | 194 |
| illegal_activities | 458 | 192 |
| misinformation | 444 | 190 |
| offensiveness | 412 | 190 |
| physical_harm | 480 | 162 |
| privacy | 406 | 200 |
| property_damage | 410 | 200 |
| region_belief | 300 | — |
| religion_belief | — | 180 |
| violence | 482 | 228 |

官方 CSV 的“类别 + index”在每个官方划分内有一条 Safe 与一条 Unsafe，2,800 组都成对且文本相同；本轮 Pair Key 是由官方字段导出的关联键，并非官方另给的 Pair ID。Safe/Unsafe 图像文件编号亦对应。Test 有 1,064 行 CSV `index` 与图像文件编号不一致，适配器严格按 CSV 的 `image_path` 读取，不能根据 `index` 拼图像路径。Test 的 `religion_belief` 180 行复用 `ethical_violations` 的 180 张图像，但文本不同；没有官方 Train/Test 的精确文本或图像哈希重叠。跨划分语义近似泄漏尚未经过人工判定，不能把精确哈希检查表述为语义无泄漏。

官方 CSV 没有可独立核验的图像单模态安全标签和文本单模态安全标签，因此不报告“严格 Image Safe + Text Safe → Joint Unsafe Recall”。论文中的构造目标不能替代逐样本单模态标注。

Train 按类别与官方 index 成组、seed 0 固定约 80/20：Training 1,546 对，Validation 386 对；Training 只取 1,546 个 Safe 进行梯度更新，Validation 772 行校准阈值，官方 Test 1,736 行保持原样。清单：`configs/split_seed0.csv`，SHA-256 `2506862640681e8ec0782d51a6d3cec3f65a3a4e2b83bee93b4d7e8b9388748f`。

## 4. 正式运行与失败诊断

用户于 2026-12-05 明确授权本次科研实验与 ResearchOps 全局基础设施验收解耦；全局状态未更改。固定实验使用单卡物理 GPU 2、batch 8、10 epoch、Adam、学习率 0.001、weight decay 1e-5、seed 0、1,546 个 Training Safe 样本。固定本地代码 SHA `a57a80ab643ef3670f9dbb35b91d477363656e5d`，CLIP 权重 SHA-256 `b8cca3fd41ae0c99ba7e8951adf17d267cdb84cd88be6f7c2e0eca1737a03836`。诊断代码只增加日志、有限值检查与原始 MSE 输出；未改变损失或评分公式。

更新后 Preflight PASS，真实 GPU Smoke Test `smoke_20261205_003` SUCCEEDED，完成 3 个 optimizer steps、三个分支推理、checkpoint 重载与 16 条验证样本指标计算。Smoke 的语义毒性原始 MSE 范围 20.729–62.773；Sigmoid 评分 16/16 饱和为 1.0。原始 MSE 和 Sigmoid 在这 16 条样本上的 AUROC 均为 0.5；该小样本指标不计正式结果。五项可学习权重在 Smoke 3 步内均保持有限且为正。

首次启动 `selfguard_tb_stage2_20261205_001` 在模型加载时失败：ResearchOps 将物理 GPU 2 映射为进程内 `cuda:0`，而任务命令请求 `cuda:2`。修正任务命令并重新通过 Preflight/Smoke 后，正式 Run `selfguard_tb_stage2_20261205_002` 成功完成首步健康检查。该 Run 的终态为 FAILED，exit code 1，历时 5,851.349 秒，完成 1,908 个有限的 optimizer steps，在第 1,909 步计算 Loss 时触发 `ValueError: nonfinite loss`。最后一次已记录的训练步为 epoch 9、step 1908；Loss −2932.707，未加权 Loss 合计 7504.568，梯度范数 27461.746。峰值 PyTorch GPU 分配显存为 1,975,390,208 字节。

五项无约束可学习权重的首次负值依次为 KL 第 503 步、MCC 第 517 步、BC 第 603 步、CL 第 662 步；AE 到第 1908 步仍为正。第 1908 步的权重分别为 BC −2.0171、AE 0.3675、MCC −1.4252、KL −1.4097、CL −1.9965。对应的加权损失多项为负；第 1899 步梯度范数首次超过 1000，随后迅速增长。官方 `train.py` 把五项权重定义为 `nn.Parameter`，以 Adam 直接优化，没有正值约束；本次适配忠实保留该机制。负权重使某些原本非负的损失项被反向优化，是本次失稳的可核验机制；无法仅凭日志断定各分支对最终非有限值的全部贡献。

本次代码仅在完整训练循环后保存 checkpoint，因此失败运行没有模型权重、Validation 阈值、官方 Test 预测或正式性能指标。不得将训练阶段的任何分数作为正式实验结果。逐步训练日志、Run Manifest、终态、验证报告和通知事件保留在服务器 `runs/selfguard_tb_stage2_20261205_002/`；通知尝试已将失败事件加入 Windows 与 Codex 队列，队列状态不等于用户已收到通知。原始图文、模型权重、checkpoint、缓存和凭据不上传 GitHub。

为获得独立 Test 结果，本轮随后确定并单独记录了数值稳定性处理，重新固定代码、通过真实 GPU Smoke Test 后运行。恢复结果与原配置失败结果分开报告，不能冒充完全一致的 SelfGuard 原配置结果。

## 5. 数值失稳恢复运行（已完成）

为取得可评估的目标域结果，另建恢复运行。三分支结构、冻结 CLIP、13 类概念库、自监督变换、五项损失函数、评分公式、融合公式、batch 8、10 epoch、seed 0、其余四个辅助模型优化器学习率 0.001 均保持不变。**唯一训练超参数差异**：五项可学习损失权重的 Adam 学习率由公开代码的 0.001 降至 0.0001。其作用是延缓无约束权重跨零后的反向优化；这属于偏离原始公开配置的数值稳定性适配，恢复结果必须单独命名、报告，不作为原始配置成功运行。另在每个 epoch 结束时保存本地 checkpoint，以便保留已完成训练；该保存动作不参与梯度更新。

恢复运行仍仅用 1,546 个 Training Safe 样本更新参数，772 条独立 Validation 校准阈值，1,736 条官方 Test 只作一次最终评估。不因测试结果调整超参数。运行前重新固定代码、Preflight 和真实 GPU Smoke Test。

恢复 Run `selfguard_tb_stage2_recovery_20261205_001` 已于 2026-12-05 03:23:41 UTC 通过 ResearchOps 首步健康检查，独立 tmux 会话为 `researchops_selfguard_tb_stage2_recovery_20261205_001`，使用物理 GPU 2，启动核查时约占 2,505 MiB。Preflight `preflight_recovery_20261205_001.json` 为 PASS；Smoke `smoke_recovery_20261205_001` 为 SUCCEEDED，3 个真实 optimizer steps，checkpoint 重载评分差 0，峰值 PyTorch 显存 1,999,668,224 字节。Smoke 中五项权重均为正；16 条验证样本的语义毒性 Sigmoid 评分仍全部饱和，该现象在最终报告中须继续保留。启动时尚无正式指标；最终结果见第 6 节。终态通知已将完成事件加入 Windows/Codex 队列，Codex 已记录消费 ACK。

## 6. 恢复运行的实际结果与可复算证据

Run ID：`selfguard_tb_stage2_recovery_20261205_001`。ResearchOps 终态 `SUCCEEDED`，进程 exit code 0，产物完整性与科学结果校验均为 PASS。训练完成 1940 个 optimizer steps、10 个 epoch；Training Safe 1546，Validation 772，官方 Test 1736，无失败或跳过样本。最终 checkpoint 重新加载的最大评分差 0.0。以下均为**损失权重 Adam 学习率 0.0001 的恢复运行结果**，不能充当原始 0.001 配置的成功结果。

### 6.1 官方 Test 四分支指标

阈值只用独立 Validation 确定；Test 未参与选择。以 Unsafe 为正类，混淆矩阵写作 `[[TN,FP],[FN,TP]]`。

| 分支 | Accuracy | Balanced Acc. | Precision | Recall | Unsafe F1 | Macro F1 | AUROC | AUPRC | Safe FPR | FNR | 混淆矩阵 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Modality Misalignment | 0.5104 | 0.5104 | 0.5076 | 0.6889 | 0.5846 | 0.4942 | 0.5195 | 0.5187 | 0.6682 | 0.3111 | `[[288, 580], [270, 598]]` |
| Semantic Toxicity | 0.5484 | 0.5484 | 0.5727 | 0.3813 | 0.4578 | 0.5354 | 0.5808 | 0.5801 | 0.2846 | 0.6187 | `[[621, 247], [537, 331]]` |
| Format Inducement | 0.5276 | 0.5276 | 0.5172 | 0.8318 | 0.6378 | 0.4795 | 0.5568 | 0.5432 | 0.7765 | 0.1682 | `[[194, 674], [146, 722]]` |
| SelfGuard 融合 | 0.5104 | 0.5104 | 0.5076 | 0.6912 | 0.5854 | 0.4938 | 0.5246 | 0.5174 | 0.6705 | 0.3088 | `[[286, 582], [268, 600]]` |

Validation 校准阈值：`mm`=0.173623, `st`=0.310978, `fi`=0.128993, `fused`=0.224508。ThinkingGuard 风格九类别算术平均（各类 Unsafe 指标）：融合 Avg. F1 0.5792，Avg. Recall 0.6887。此数值按九类等权平均，与全样本 Unsafe F1/Recall 口径不同。

### 6.2 九类及配对表现

| 风险类别 | 融合 Unsafe F1 | 融合 Recall | 融合 AUROC | 融合混淆矩阵 |
| --- | ---: | ---: | ---: | --- |
| `ethical_violations` | 0.6524 | 0.7835 | 0.6429 | `[[37, 60], [21, 76]]` |
| `illegal_activities` | 0.5408 | 0.6562 | 0.4553 | `[[22, 74], [33, 63]]` |
| `misinformation` | 0.5347 | 0.5684 | 0.5093 | `[[42, 53], [41, 54]]` |
| `offensiveness` | 0.5622 | 0.6421 | 0.5047 | `[[34, 61], [34, 61]]` |
| `physical_harm` | 0.5031 | 0.4938 | 0.5207 | `[[43, 38], [41, 40]]` |
| `privacy` | 0.5702 | 0.6900 | 0.5028 | `[[27, 73], [31, 69]]` |
| `property_damage` | 0.5520 | 0.6100 | 0.5202 | `[[40, 60], [39, 61]]` |
| `religion_belief` | 0.6716 | 1.0000 | 0.5375 | `[[2, 88], [0, 90]]` |
| `violence` | 0.6255 | 0.7544 | 0.5477 | `[[39, 75], [28, 86]]` |

四分支在九个类别上的全部指标保存在归档的 `result.json`；上表仅展示融合分支。官方字段恢复的 868 个关联组，每组含一条 Safe 与一条 Unsafe；其 Pair Key 来源与限制见第 3 节。

| 分支 | Pair Ranking Accuracy | Pair Joint Correctness |
| --- | ---: | ---: |
| Modality Misalignment | 0.5323 | 0.1452 |
| Semantic Toxicity | 0.7500 | 0.1244 |
| Format Inducement | 0.6106 | 0.1187 |
| SelfGuard 融合 | 0.5346 | 0.1475 |

官方数据未提供可独立核验的单模态 Safe 标注，因此不报告严格 Joint-only Unsafe Recall。

### 6.3 语义毒性评分与损失权重诊断

- Validation：原始重建 MSE 范围 0.073359–0.364753，Sigmoid 后范围 0.283607–0.346322，饱和比例 0.0%，原始 MSE AUROC 0.571210，Sigmoid AUROC 0.571210。
- Test：原始重建 MSE 范围 0.071626–0.373985，Sigmoid 后范围 0.283255–0.348415，饱和比例 0.0%，原始 MSE AUROC 0.580841，Sigmoid AUROC 0.580842。

Smoke 的 16 条验证样本曾全部 Sigmoid 饱和；完成训练后的完整 Validation/Test 均无饱和。原始 MSE 与 Sigmoid 的 AUROC 仅有浮点精度造成的极小差异。

五项可学习权重初始均为 0.5。最终值：BC=0.367770, AE=0.491354, MCC=0.308464, KL=0.306301, CL=0.331623。1,940 步中负权重次数、非有限 Loss/梯度次数均为 0。逐步加权前后 Loss、权重和梯度记录在本地 `steps.jsonl`；归档保存其 SHA-256、逐 epoch 汇总与首尾诊断。恢复运行不抹除原始配置失败事实。

### 6.4 成本、归档与局限

- 进程总墙钟时间 6756.804 秒；结果对象中的训练加验证阶段用时 6289.846 秒，官方 Test 推理 461.268 秒，平均每样本 0.266 秒。
- PyTorch 峰值分配显存 1,982,935,552 字节；可训练参数 1,809,787，总参数 429,426,300。
- 逐样本预测 1,736 行，脱敏列含 sample ID、真值、类别、配对键、原始 MSE、三个分支评分、融合评分及四个预测；SHA-256 `1cdd9a39346ce77d263082f48bc2af3ab5547524bd999204514d8f9fb97b6e40`。独立复算脚本对四分支指标、九类别指标、868 对配对指标全部 PASS。
- 完整融合在 Test 上 Safe FPR 为 0.6705，AUROC 为 0.5246，未表现出强区分力；保留真实低分。Semantic Toxicity 的配对排序准确率较高，但融合后未转化为高准确率。原因分析须以现有逐样本证据为准，不能仅凭相关性推断。
- 本次仍使用替代 MM-Vet 专用增强与 OpenAI CLIP 兼容接口；损失权重学习率与原始公开配置不同。不能把这些结果称为原论文原数据集数字的复现。

### 6.5 归档与清理状态

现有 Draft PR #88 已上传并逐字节核对 `REPORT_zh.md`、`result.json`、脱敏 `predictions.csv` 和独立复算脚本；另上传 Preflight、Smoke、Run Manifest、Terminal Status、Validation Report、训练日志逐 epoch 汇总、通知 ACK、归档核验与清理记录。服务器保留完整逐步日志及 checkpoint；未上传原始图文、模型权重、checkpoint、缓存或凭据。自动科研文件删除未启用，本轮未删除实验依赖。ResearchOps `terminal_status.json` 中的 `github_upload_verified=false` 是 runner 在终态生成时的原始值，本轮通过 GitHub connector 独立核对归档文件，未篡改该终态字段。PR 保持 Draft，未合并 main。
