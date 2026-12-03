# 服务器文件资产盘点（迁移前快照，2026-12-02 UTC）

> 本盘点保留旧路径作为迁移前证据；当前目录、占用和清理结果见 `ResearchOps_FINAL_REPORT_zh.md`。

逐项清单见同目录 `server_asset_inventory_20261202.csv`：73 行，记录绝对路径、实际占用块数、条目数、mtime、可得的 birthtime、来源、用途、依赖、GitHub 状态、可再生性、重复性、建议与风险。大小按 `st_blocks × 512` 汇总，目录行包含子树，**上下级不可相加**。只盘点 `/home/ubuntu/data/project`、`my_project`、ResearchOps 通知共享及本人全局 AGENTS/QA 探针；未进入其他成员的私有实验目录。Linux 部分文件的创建时间不可得，表内标为 unavailable；mtime 不等于创建时间。

| 路径 | 实测占用 | 为什么存在 | 当前处理 |
|---|---:|---|---|
| `/home/ubuntu/data/project/implicit-content-research` | 37,240,832 B | 2026-12-01 已有的 PR #83 主 Git 工作副本；本轮在其上继续开发 | 保留，拟迁移需用户批准 |
| 其中 `.git` | 约 15 MB | Git 对象与 R8 linked worktree 元数据 | 保留 |
| `/home/ubuntu/data/my_project` | 9,545,241,088 B | 已批准科研根目录 | 保留 |
| `my_project/datasets` | 约 8.9 GB | registry 中 VLSU、ImpForge、TriggerBench 的本地版本；TriggerBench 已核验 5,637 文件 | 保留，不重复下载 |
| `my_project/models` | 空目录 | 已批准共享模型位置 | 保留 |
| `my_project/projects` | 仅规范加载 QA 探针 | 已批准项目位置，目前无正式新项目 | 保留 |
| `my_project/researchops` | 159,301,632 B | runner、历史 CPU QA、数据获取恢复记录、R8 构建 worktree 和合成归档 clone | 分类处理 |
| 其中 `qa_archive_checkout` | 21,613,568 B | PR #84 独立合成归档 clone，远端已核验 | 待确认关闭 PR 与清理 clone |
| 其中 `r8_build_qa` | 73,152,000 B | detached Git worktree、本地 R8 构建中间产物；含 51,742,720 B `node_modules` | 待确认移除或保留复现环境 |
| `samba_share/researchops_notifications` | 67,584 B | 正式 Windows 队列与 V1.1 QA 队列，Samba `[share]` 映射到 `/home/ubuntu/data/samba_share` | 原路径保留；事件按生命周期处理 |

Git 状态：主 clone 在 `infrastructure/researchops-reorganization-20261201`，基准为 `63b7caf`，本轮修改尚待提交；不是旧目录继续开展新科研实验。`qa_archive_checkout` 为独立 clone，origin 指向主 clone；`r8_build_qa` 是主 clone 的 detached linked worktree。未发现匹配这些路径的在运行 ResearchOps/R8 进程，但迁移前仍须重新核对全部打开文件、tmux、计划任务及外部配置。仓库中仅历史审计文本保留旧绝对路径；运行规范与 registry 未依赖旧路径。主 clone 不是本轮重新创建的，`project/` 之所以仍在，是 V1 迁移只建立了新科研根目录，尚未获准移动仓库工作副本。其 Git 跟踪文件在 PR #83；本轮未提交改动只在本地，提交前不可删除。旧 `project/` 最终可在工作副本迁移、worktree 修复、archive clone origin 更新、依赖复核后取消。

通知架构：正式队列在 `/home/ubuntu/data/samba_share/researchops_notifications/`，QA 队列在其 `v11_qa/`，两处各有一份同源客户端脚本以便 UNC 直接调用。每个 run 内 `notification_event.json`、`notification_receipts.json` 与 `codex_consumed_ack.json` 保留审计；现场在 ResearchOps QA 子树发现 91 个 event、80 个 receipts、11 个 Codex ACK。其余 `queue/` 是历史隔离 CPU QA 工作目录，不是活动正式通知服务。完成事件不再产生逐条清理报告，服务器用队列内单个 SQLite 历史库保留去重摘要。

`/tmp/researchops_qa_instruction_external` 是旧全局规范加载探针；未发现本轮相关下载 `.part`/`.crdownload`。旧数据获取目录可能含唯一恢复记录，本轮不清理。Samba 的 `zc_porject` 属于其他研究资料，不纳入本次逐项审查或清理。

PR #84 的合成归档树实测 **14 个文件**：任务、代码、配置、两种日志、smoke、manifest、终态、原始/汇总指标、预测、验证、中文报告与 inventory；旧 evidence 中的 `file_count=13` 指来源文件，不含自动生成的 inventory。PR #83 已保存归档流程、远端 SHA、清单核验与测试结论；PR #84 仍是独立远端验收对象。建议在审阅完证据后由用户确认是否关闭 PR #84 与删测试分支；提前删除分支会使远端 SHA/文件再次核验不便，本轮不操作。
