# ResearchOps V1.1 运行工具

`researchops.py` 是单 worker、标准库实现的保守运行器。当前只用 CPU 合成任务验收；正式科研任务还需要用户批准具体项目、数据、模型、GPU 和任务协议，并完成真实 GPU smoke。本工具拒绝多 worker。

## Spec 门槛

JSON 必须显式提供 `mode` (`synthetic`/`research`)、`task_kind` (`inference`/`training`)、`cwd`、不同的 `command` 与 `smoke_command` argv 数组、两个正数 timeout、`startup_marker` 相对路径、`smoke_expect` 与 `result_expect`。各 expect 包括 `summary_path`、非空 `outputs`（路径、格式 `json/jsonl/csv/text`、最少记录数）、`min_samples` 或 `min_optimizer_steps`、可选 `required_metrics`。任务进程在 `RESEARCHOPS_OUTPUT_DIR` 指定的独立目录写输出，summary JSON 必须含 `format_ok: true`、样本数或优化步数、指标和逐项原始指标；汇总均值按容差复算。正式研究推理 smoke 至少 5 个样本，训练至少 2 个 optimizer step。训练任务还需自行记录反传、梯度、显存和保存证据；未做真实 GPU 验收前不得正式启用。

`research` 模式还要求已批准项目名与批准记录、固定 `expected_git_sha`、干净 Git 树、配置 SHA256、每个输入版本与 SHA256、模型版本与 manifest SHA256、GPU index 与最低空闲显存。可配置 Python 依赖和 GPU 既有计算进程上限。launch 重新做 preflight 并比较 Git、配置、输入、模型、Python 环境及依赖，GPU 预留文件采用原子创建。已有预留或资源不达标时拒绝启动，预留残留需人工审计后处理。

## 运行与状态

```bash
python3 researchops.py preflight --spec task.json --output preflight.json
python3 researchops.py smoke --spec task.json --preflight preflight.json --dir smoke_001
python3 researchops.py launch --spec task.json --preflight preflight.json --smoke smoke_001/smoke_test.json --dir runs/run_001 --run-id run_001
python3 researchops.py status --dir runs/run_001
python3 researchops.py validate --dir runs/run_001
```

启动 marker 是任务在首个有效样本或优化步完成后写入的 JSON，含 `run_id` 与 `completed_samples` / `completed_optimizer_steps`。launch 在有限时间内检查 marker、PID 的 Linux 启动时钟身份、终态及短暂存活窗口；失败返回非零并保留同一 run 的证据，不自动重试。tmux 会话 `researchops_<run_id>` 独立运行。worker 原子记录终态；无终态时 status 通过 PID 身份区分 RUNNING 与 UNKNOWN，不根据 PID 号存在直接推断成功。`validate` 独立核对退出码、产物、指标和启动健康；GitHub 上传另有状态。

## 通知与归档

```bash
python3 researchops.py notify --dir runs/run_001 --windows-queue /path/to/verified/share --codex-thread THREAD_ID --resume
python3 researchops.py ack --dir runs/run_001 --channel codex --event-id EVENT_ID
```

Windows 端见 `windows_notification_client_guide_zh.md`；队列 JSON 的唯一 event_id 与 ACK 防重复，离线保留。`codex queue --resume` 只在任务指定会话且已验证 CLI 支持时使用；返回 0 是排队，`codex_consumed_ack.json` 才是实际消费。失败可重新执行 notify，成功排队默认不再发送第二次。

正式任务若配置 Windows 通知，必须显式指定 `notifications.windows_ack` 为 `DISPLAY_REQUESTED` 或 `USER_CONFIRMED`；日常自动通知可用前者，不能据此宣称用户实际看见。`notifications.maintenance_config` 可指向服务器本地配置（包含 `queue`、`run_root`、`dependency_index`、`retention_days`），这样每次通知和远端归档核验后顺带检查旧通知。仓库内有 `notification_maintenance.example.json`，服务器实际配置位于 `my_project/registry/notification_maintenance.json`，依赖索引为同目录的 `notification_dependencies.json`（`referenced_event_ids` 数组）。也可手动运行：

```bash
python3 researchops.py notification-maintain --queue /home/ubuntu/data/samba_share/researchops_notifications --run-root /home/ubuntu/data/my_project --dependency-index /home/ubuntu/data/my_project/registry/notification_dependencies.json
```

默认 dry run；明确加 `--apply` 后仍需合法终态、匹配的 Windows/Codex 回执、结果审计、已核验归档、无其他任务依赖及默认 7 天保留期。仅删除共享队列事件与 ACK；run 证据保留。已清理 ID 记入单个 SQLite 历史库，重复通知被拒绝。合成 QA 使用 `notification_archive.json` 标记证据已归档；该标记不得替代正式任务的 GitHub `publish_receipt.json`。队列维护与正式实验文件 `cleanup` 是独立安全边界。

`publish` 从显式 allowlist 清单把代码、配置、任务、日志、smoke、manifest、终态、原始与汇总指标、预测、验证、中文报告复制到隔离 checkout，先拒绝权重、原始图像、大文件、凭据和私有绝对路径，再提交独立分支、推送。使用 GitHub 连接器建立 Draft PR；通过 PR 快照、远端 ref 快照、commit SHA 和每个文件哈希运行 `publish --verify`。若 SSH 推送回执断线而远端已成功，使用 `publish --recover` 加远端 ref 快照恢复，不重复提交。V1.1 合成流程已在独立 Draft PR 验收，正式任务仍需人工检查许可和脱敏。

`cleanup` 默认 dry run，要求已结束且科学验证通过、Draft PR 远端核验、依赖索引、无运行进程及显式 `tmp/` 或 `cache/` allowlist，逐文件检查软链接、越界、打开的文件描述符与依赖引用。正式 `research` 模式的 `--apply` 仍被禁止；只在合成 QA 中实测删除。不得清理共享数据、模型、正式日志、代码、指标和未上传证据。
