# ResearchOps V1 通用工具

`researchops.py` 使用 Python 标准库，部署副本在服务器 `researchops/`。仅接受已批准任务的 JSON spec；本轮测试使用无 GPU 合成命令，没有启动科研实验。子命令：`preflight`、`smoke`、`launch`、`status`、`validate`、`notify`、`publish`、`cleanup`。

spec 最小字段：`command`（argv 数组）、`cwd`、`timeout_seconds`、`expected_outputs`（相对 run 目录）。可加 `smoke_command`、`smoke_timeout_seconds`、`startup_marker`（首批有效计算后写入的相对文件）、`inputs`（路径与 SHA256）、`min_disk_free_bytes`、`dependencies`（Python 模块名数组）、`gpu_index`、`min_gpu_free_mib`、`notifications.windows_queue`、`notifications.codex_thread`。调用者负责对任务特定的数据、模型、GPU、样本数和指标建立额外门槛；没有这些证据不得用于正式研究运行。

示例流程：

```bash
python3 researchops.py preflight --spec task.json --output preflight.json
python3 researchops.py smoke --spec task.json --preflight preflight.json --dir smoke_001
python3 researchops.py launch --spec task.json --preflight preflight.json --smoke smoke_001/smoke_test.json --dir runs/run_001 --run-id run_001
python3 researchops.py status --dir runs/run_001
python3 researchops.py validate --dir runs/run_001
python3 researchops.py notify --dir runs/run_001 --windows-queue /path/to/shared/queue --codex-thread SESSION_UUID
python3 researchops.py publish --dir runs/run_001
python3 researchops.py cleanup --dir runs/run_001 --manifest cleanup_allowlist.json
```

`launch` 在独立 tmux 会话启动，见到 `startup_marker` 或到达有限等待时返回。终态写 `terminal_status.json`；退出码为 0 仍须验证预期输出。通知事件写 `notification_event.json`；Windows 客户端运行 `windows_notify.ps1 -QueueDirectory <共享路径>`，显示后写 `.ack.json`。无 ACK 时只能称 `QUEUED`。Codex 使用该 CLI 版本支持的 `codex queue --thread`，投递成功不等于会话已经处理。失败事件可重复调用 `notify` 以重试；`event_id` 保持不变。

清理只接受已完成 run 中显式列出的 `tmp/`、`cache/` 普通文件；默认 dry run，`--apply` 才删除。软链接、越界路径、正式输出和无终态 run 被跳过。`test_researchops.py` 运行 CPU 合成端到端测试。
