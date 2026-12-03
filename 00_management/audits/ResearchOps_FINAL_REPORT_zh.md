# ResearchOps 最终目录整理与验收（2026-12-02）

## 迁移与当前目录

旧 `/home/ubuntu/data/project/implicit-content-research/` 是 PR #83 主 Git 工作副本，迁移前工作区干净、分支为 `infrastructure/researchops-reorganization-20261201`、HEAD 为 `b4e2f0e4562c892d6f682573fcde06cee95b7f32`，远端同 SHA。先用 `git worktree remove` 正常移除不再需要的 R8 detached worktree，再在同一文件系统移动主 clone 并执行 `git worktree repair`；迁移后 Git status、分支、SHA、远端连接均通过。新主工作副本为 `/home/ubuntu/data/my_project/repositories/implicit-content-research/`。旧 `project/` 已检查为空、无打开文件后 `rmdir`，**已删除**。从新目录启动只读 Codex，实际返回全局标记 `RESEARCHOPS_GLOBAL_V11_20261201` 与本地 registry 路径。

当前科研根目录如下；数字为本次 `du -sB1` 测得的分配空间快照，上下级不相加：

| 路径（均在 `/home/ubuntu/data/my_project/` 下） | 占用 | 用途 |
|---|---:|---|
| `AGENTS.md` | 4,608 B | 服务器科研规范 |
| `projects/` | 512 B | 已批准正式科研项目；当前为空 |
| `datasets/` | 9,384,025,600 B | VLSU、ImpForge、TriggerBench 共享版本；VLSU 部分图像、ImpForge 来源输入与作者图像、TriggerBench 完整 |
| `models/` | 512 B | 共享模型目录，目前为空 |
| `repositories/` | 36,614,656 B | GitHub 科研知识库唯一主工作副本 |
| `researchops/` | 39,293,440 B | runner、数据获取必要记录、保留的代表性 CPU/SSH/Codex/Windows QA 证据 |
| `registry/` | 27,648 B | 本地资产、通知维护配置和依赖索引 |

Samba `[share]` 实际映射 `/home/ubuntu/data/samba_share`，正式通知队列为其 `researchops_notifications/`，V1.1 QA 队列为 `researchops_notifications/v11_qa/`；本轮保持 UNC 路径不变。正式项目只进 `projects/`，临时 QA 只进 `researchops/`，没有新增顶层 `tmp/`，也未重复 clone 或下载数据/模型。

## 清理与保留

已关闭合成 Draft PR #84，未合并 main；远端测试分支已删除，本地独立 clone 已清理。删除分支后仍可通过固定 commit `b73765613eb974e38d987a03a73ece4d89d72e4c` 读取 inventory；PR #83 已保存 13 个来源文件的逐项 SHA256 与清单。R8 worktree 的唯一未跟踪内容是可再生 `node_modules`，先精确删除，再用 Git 命令移除 worktree。另清理 25 个无队列引用、无打开文件、无 Git 元数据的重复 QA 目录，6 个旧中间 stdout，以及一个 Python 缓存；逐项路径、文件数与安全门槛见 `qa_cleanup_execution_20261202.json`。

按删除前 `du`/分配块记录，本轮移除的占用合计 **112,546,816 B（约 107.3 MiB）**；这表示已删除路径的分配空间快照，文件系统实际可用空间还可能受硬链接、快照及并行写入影响。移动主 clone 本身不计释放。继续保留三套数据集、空模型目录、注册表、数据获取与完整性验证记录；`dataset_download` tmux 会话仍存在，未触碰其依赖。正式/QA 未完成通知事件也保留。保留的 QA 目录分别承载 Windows 实际 ACK、SSH/Codex 原始运行证据、最新 23 项 runner 回归及 11 项通知生命周期回归，不复制整套目录。正式科研结果、代码和日志未删除。

## Windows 与通知维护

首次桌面弹窗/声音的 `USER_CONFIRMED` 已在上轮核验。本轮直接读取服务器事件 `1bd84b4075268186569c741c` 及 ACK：run_id 为 `qa_windows_offline`，状态 `DISPLAY_REQUESTED`，渠道 `windows`，时间 `2026-12-02T07:56:54.3543833Z`，event_id 与 run 内事件相符。服务器只见一份 ACK；用户报告两次运行的 ACK 修改时间相同，文件去重通过。`DISPLAY_REQUESTED` 只表示 Windows 已请求显示，**不代表本次人工确认实际看见弹窗**，也无需重复首次声音测试。

通知维护配置在 `registry/notification_maintenance.json`，正式与 QA 队列实际运行 dry run 和 `--apply` 都保留了不满足门槛的事件，删除数 0；正式队列还由 `notify --maintenance-config` 实际触发维护。默认保留 7 天，SQLite 保存去重摘要；没有新事件时可手工调用同一子命令，未安装常驻服务。该机制只处理通知队列，`researchops.py cleanup --apply` 对正式 research 文件仍被禁止。网络断开、客户端异常退出与 Windows CPU/内存的合并测试事件 `0067e985234fe8a324461612` 已预置，**尚待 Windows 端回执**；操作见更新的通知客户端指南。

## 剩余验收与启用判断

逐项状态见 `acceptance_matrix.csv`。用户本人只需完成一次合并的 Windows 网络/异常退出/资源采样测试，并回传 ACK 与观测值；无须重复已通过的弹窗、声音或离线补发测试。真实 GPU 模型 smoke、科学指标和正式科研归档仅在首个用户批准的新项目中执行。本轮未启动 GPU 科研任务。

**目前仍不建议正式启用自动科研运行，不满足合并 main 条件。PR #83 保持 Draft。**
