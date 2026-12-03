# ResearchOps V1 服务器实施与验收报告（2026-12-01）

## 现场与部署

以当前 `ubuntu` 权限只读盘点：标准根目录起初不存在；数据卷约 3.9 TiB、可用约 3.6 TiB；tmux 与 Codex CLI 0.169.0 可用。8 张 GPU 可见，其中多张有显存占用，且本人 UID 下有其他既有训练进程。未停止或调整这些进程，未运行任何 GPU 科研实验，也未下载旧数据或模型。旧 Samba 区存在资产，但未验证它们属于本仓库，未导入或登记。新根目录的本地 registry 因而为空。

先核验路径类型、权限、realpath，再创建已批准的 `projects/`、`datasets/`、`models/`、`researchops/`、`registry/` 五目录；同步仓库 `AGENTS.md`、ResearchOps 规范与运行器。全局 Codex 入口文件指向服务器规范。实际从非仓库目录运行 Codex 验证时，本机代理隧道报告认证/后端 HTTPS 探测失败，退出码 69；**全局指令加载仍未实测通过**。

## 通用工具与 CPU 验收

`00_management/scripts/researchops.py` 实现 preflight、smoke、launch、status、validate、notify、publish、cleanup。preflight 记录 spec hash、Git SHA/dirty、磁盘、输入哈希、Python 依赖，以及任务要求时的 GPU 显存。smoke 独立目录；正式运行前要求匹配的 preflight 与 smoke 成功。launch 写 manifest，在独立 tmux 启动 worker，并只进行有限 startup marker 等待；worker 记录原始日志、退出码、耗时、输出哈希与原子终态。输出缺失时为 INCOMPLETE，退出异常和超时分别为 FAILED/TIMED_OUT；无终态时 status 不伪造成功。

CPU 合成测试 `test_researchops.py` 最新一次结果见 `researchops_cpu_qa_20261201.json`：成功 / 失败 / 超时分别为 `SUCCEEDED` / `FAILED` / `TIMED_OUT`，退出码 0 / 7 / -15。成功用例在首个样本 marker 后返回，launch 命令退出时 worker 尚未写终态，随后在独立 tmux 完成；这证明与发起 shell 进程分离，尚未实际断开 SSH 或杀掉 Codex 进程。三种终态各入持久 Windows 队列一次；重复 notify 后事件文件数量仍为 3。清理仅删除本轮 `tmp/temporary.txt`，拒绝软链接、越界路径与正式输出 `result.txt`，清理报告保留。

## 通知状态

Windows PowerShell 客户端 `windows_notify.ps1` 已实现弹窗、声音和 `.ack.json` 回执；服务器共享队列已创建并写入一次安全 QA 事件。目前没有 Windows 客户端运行/回执证据，状态 **QUEUED / BLOCKED**。CLI `codex queue --thread` 已对当前会话的安全 QA 事件返回退出码 0；随后当前会话实际收到同一 `qa_success` 通知。消息送达已确认，但没有自动恢复执行或会话处理回执。失败可用同一 event_id 重投，Windows 离线队列会保留事件；没有安装长期服务。人工恢复：运行 `python3 researchops.py status --dir <run_dir>` 查看终态，检查 `notification_event.json`，Windows 启动 `windows_notify.ps1 -QueueDirectory <共享队列>`，需要时再运行 `researchops.py notify`。

## 尚未通过的门槛

- 未有 Windows 弹窗、声音、离线重连补发及 ACK 的桌面实测。
- Codex 消息已送达当前会话，但自动恢复执行与消费回执未验收；非仓库目录全局规范加载受代理故障阻断。
- 未实际断开 SSH/退出 Codex 后验证独立 tmux；仅验证发起 shell 退出后 worker 继续。
- 通用 runner 目前为单 worker；多 worker 逐个退出码与科学样本数验证需按具体任务补实现，不能用于正式多 worker 实验。GPU 模型加载与真实 5–10 样本/训练步 smoke 未进行，因为本轮禁止新科研实验。
- `publish` 只生成轻量产物清单，不自动上传；正式任务仍需人工检查脱敏、许可与远端 SHA。清理只对显式 `tmp/`、`cache/` allowlist 文件执行，不清理共享资源、历史记录或本轮 QA 证据。

因此 V1 的目录和 CPU 工具已部署，**正式科研自动运行与双端通知仍处验收阻塞状态**。恢复后先完成上述短任务端到端测试，再对已批准的具体实验建立数据/模型/样本数门槛。
