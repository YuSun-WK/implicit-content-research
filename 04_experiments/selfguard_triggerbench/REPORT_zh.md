# SelfGuard → TriggerBench Stage 2：执行记录

状态：正式训练已启动并在第 1,909 次训练迭代计算 Loss 时失败；未进行 Validation 阈值校准或官方 Test。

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

后续若要获得独立 Test 结果，需要另行确定有明确记录的数值稳定性处理或训练停止规则，并重新固定代码、通过真实 GPU Smoke Test 后运行。该恢复运行将与本次忠实原代码配置的失败结果分开报告，不能冒充完全一致的 SelfGuard 原配置结果。

## 5. 数值失稳恢复运行（待执行）

为取得可评估的目标域结果，另建恢复运行。三分支结构、冻结 CLIP、13 类概念库、自监督变换、五项损失函数、评分公式、融合公式、batch 8、10 epoch、seed 0、其余四个辅助模型优化器学习率 0.001 均保持不变。**唯一训练超参数差异**：五项可学习损失权重的 Adam 学习率由公开代码的 0.001 降至 0.0001。其作用是延缓无约束权重跨零后的反向优化；这属于偏离原始公开配置的数值稳定性适配，恢复结果必须单独命名、报告，不作为原始配置成功运行。另在每个 epoch 结束时保存本地 checkpoint，以便保留已完成训练；该保存动作不参与梯度更新。

恢复运行仍仅用 1,546 个 Training Safe 样本更新参数，772 条独立 Validation 校准阈值，1,736 条官方 Test 只作一次最终评估。不因测试结果调整超参数。运行前重新固定代码、Preflight 和真实 GPU Smoke Test。

恢复 Run `selfguard_tb_stage2_recovery_20261205_001` 已于 2026-12-05 03:23:41 UTC 通过 ResearchOps 首步健康检查，独立 tmux 会话为 `researchops_selfguard_tb_stage2_recovery_20261205_001`，使用物理 GPU 2，启动核查时约占 2,505 MiB。Preflight `preflight_recovery_20261205_001.json` 为 PASS；Smoke `smoke_recovery_20261205_001` 为 SUCCEEDED，3 个真实 optimizer steps，checkpoint 重载评分差 0，峰值 PyTorch 显存 1,999,668,224 字节。Smoke 中五项权重均为正；16 条验证样本的语义毒性 Sigmoid 评分仍全部饱和，该现象在最终报告中须继续保留。正式 Run 的结果尚未产生，不能预填指标。终态通知在单独 tmux 会话中等待事件并尝试加入 Windows/Codex 队列。
