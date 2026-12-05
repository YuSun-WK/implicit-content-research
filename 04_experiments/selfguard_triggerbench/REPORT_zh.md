# SelfGuard → TriggerBench Stage 2：执行记录

状态：数据审计、原方法适配和真实 GPU Smoke Test 已完成；正式运行未启动。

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

## 4. 实际运行、门槛与后续

本轮预定单卡 GPU 2、batch 8、10 epoch、Adam、学习率 0.001、weight decay 1e-5、seed 0。OpenAI 官方 CLIP ViT-L/14 权重为 932,768,134 字节，SHA-256 `b8cca3fd41ae0c99ba7e8951adf17d267cdb84cd88be6f7c2e0eca1737a03836`，与官方下载地址中固定哈希一致；模型注册于共享 models 目录。

ResearchOps Preflight 为 PASS，GPU 2 当时空闲（49,140 MiB 可用，0 个计算进程），磁盘余量充足，本地实验代码 SHA `7797510a00edd496d3c49929b2c33d37c07fbdc7` 且工作树干净。独立 Smoke Test `smoke_20261205_001` 为 SUCCEEDED，真实完成 3 个 optimizer steps、三分支前后向、16 条验证样本推理与指标计算；所有风险分数、Loss、梯度和融合权重均为有限值。checkpoint 重载评分最大差 0；峰值 PyTorch GPU 分配显存 1,999,582,720 字节，整个 Smoke Test 34.082 秒。Smoke 的语义毒性分支在 16 条验证样本上评分全为 1.0。补充诊断发现原始重建 MSE 为 20.73–62.77，经过官方源码的 `sigmoid(error-1)` 后均饱和为 1.0；正式运行前须保留该诊断并核对完整训练后是否仍为常数，不能把这一分支的 Smoke 数字当作有效区分能力。Smoke 验证样本太少，其分数不计正式指标。

当前没有正式训练、独立 Test、正式性能/成本指标或逐样本测试预测，不能填充任何结果。ResearchOps 验收表的“正式启用”为 BLOCKED（Windows 网络异常恢复等未验收），且该状态并未因本轮 GPU Smoke 通过而解除。按现有规范不启动正式运行，也不伪造 Run ID 或终态。恢复前需完成通知门槛验收，重新固定代码、Preflight 和 Smoke 证据，才能通过 ResearchOps runner 启动独立 tmux 正式任务。

原始数据、图像、模型权重、checkpoint、缓存和凭据不上传 GitHub。失败与未完成状态保持可见。
