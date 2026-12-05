# SelfGuard TriggerBench Stage 2 任务

- 项目名：`selfguard_triggerbench`；2026-12-05 用户在本任务明确指定并授权。
- 唯一目标：原始 SelfGuard 三分支良性样本自监督方法直接迁移到 TriggerBench Train/Validation/Test，单 seed 0；不运行 Stage 1，不引入新模型或监督式训练。
- 官方 SelfGuard commit：`57222c0ab21ab9f85f1b0edc97346fdec016d35b`。
- TriggerBench 版本：`3ac26e778db94a282711f463f22ba6db99643bee`；官方 Test 保留。
- 代码 SHA：`7797510a00edd496d3c49929b2c33d37c07fbdc7`（Smoke 时固定）。
- 当前阶段：数据审计和真实 GPU Smoke Test 通过；正式 ResearchOps 启用门槛 BLOCKED，故未启动正式 run。
- 审查与合并权限：Draft PR 中审查；不直接合并到 main，等待用户授权。
