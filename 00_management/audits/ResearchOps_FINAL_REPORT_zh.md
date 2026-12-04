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

**2026-12-02 当时判断：不建议正式启用自动科研运行；当时 PR #83 保持 Draft。** 后续用户已将 GitHub 目录合并与科研运行启用分开验收，最新仓库状态见下文。

## 2026-12-03｜GitHub 仓库专项整理与合并门槛

本节仅更新 GitHub 仓库状态；上文 2026-12-02 的“PR #83 不合并 main”是当时的执行决定。用户本轮明确调整了**仓库目录合并**门槛；它不解除正式科研运行的 GPU、通知及清理验收门槛。

### 远端引用与 PR

从 GitHub 分页 API 重新取得 86 个分支、84 个 PR（7 个开放）。逐分支固定原 SHA、对应 PR、最后合并时间、是否为 PR #83 祖先、是否在合并后追加提交及本地 worktree，见 [完整清单](github_cleanup_inventory.csv)。删除前唯一活动 worktree 是 PR #83 主工作副本。已合并 PR 的 64 个冗余分支（包括 squash/rebase 后非祖先分支）无最后合并后的新增提交；其 PR 历史及固定 Commit 保留。另有 6 个旧研究/审计开放 PR（#73、#74、#76、#77、#78、#82）关闭而未合并旧目录；对应分支删除前已迁移正式阅读卡、关键研究决策或逐哈希同一审计资料，删后六个固定来源 Commit 均可经 GitHub API 读取。已关闭未合并的综述/Zotero PR #9、#59、#61–#64、#72 的 7 个旧工作分支，按当前正式综述、图件、索引和对应 PR 历史核对后删除。连同已合并的 PR #83 工作分支，共删除 **78 个远端分支**，复查剩 **8 个**；开放 PR **0 个**。#84 仍为已关闭、未合并，来源 Commit 与清单证据保持可读。

保留 main；`research/h1-k2-novelty-mechanism-audit-20261117` 含独有历史实验与机制审计证据，不迁入正式实验目录；另外 6 个无 PR 的 R2/R3/R4 综述草稿/审阅分支与当前正式稿并非逐字等价，尚不能证明全部独有学术细节已保留，故先留待内容审阅。**不为了进一步降低数量而强删这些分支。** PR #83 的 HEAD 已由 main 包含，其远端与本地工作分支均已删除。历史文档中的分支名称作为当时证据不改写。

### 文件处理及正式入口

本轮处理前 PR #83 工作树追踪文件 **278** 个；提交后的工作树 **276** 个。删除 6 份已被完整正式综述正文取代、构建不读取的 R5 分章草稿（原件可由 `f02b7509ee3c826fba4631c442661b70a9ae4977` 恢复）；保留 R5 引文/开放问题、R6/R8 学术审计、PDF 与正式构建源码。没有删除具有引用或独立 QA 用途的历史 PDF。将 #73 的 P042 全文阅读卡及唯一 Paper ID/来源记录迁入 `01_papers/literature/`，状态明确为“待用户审阅、未独立复现”。将 #74/#76/#77 的 SIJA 结论与否证门槛合为一份 `02_research_ideas/rejected/SIJA_Research_Decisions.md`，将 #78 的 VLSU 条件性方案归为一份 `02_research_ideas/candidates/VLSU_Research_Decision.md`；原始审计仍通过固定 Commit 可查，旧 `06_experiments/` 内容未导入正式实验区。#82 的 13 个文件与现有 `00_management/audits/historical_workflow_audit/` 逐项同哈希，无重复导入。根 README 改为中文总索引，22 个相对入口已核验存在；6 条仍指向已删除分支的历史综述链接改为固定 Commit，来源 Commit 经远端读取可用。

正式综述为 [`Survey_R8_Full_Rewrite.pdf`](../../01_papers/archive/implicit_content/survey/R8_submission/Survey_R8_Full_Rewrite.pdf)，当前源码为 `01_papers/survey/R5_full_draft/Survey_Full_Draft.md` 与 `R7_submission/source/`。本轮提交 `ee61c7f64df466c5b99ee88ee78a1160a827ec1e` 的只读 Actions [run 47057625755](https://github.com/YuSun-WK/implicit-content-research/actions/runs/47057625755) 成功：46 页、5 图、7 表、50 条有序参考文献、17 页图表抽查；PDF 与日志为 7 天临时 artifact，未自动推送或覆盖正式 PDF。main 合并提交 `b860b4168a9b588993b146df49b4a2d39d7fef96` 再次触发 [只读 Actions run 47058897539](https://github.com/YuSun-WK/implicit-content-research/actions/runs/47058897539)，结论同为 success。既有正式 R8 PDF SHA256 `c76b40a3882d2e445c44e45bd0740f90950f375a6779b4f5b8453c40adb19958`。

### 长期协作与剩余事项

`AGENTS.md` 和 `00_management/standards/researchops.md` 现规定 main 是已确认资料的正式入口；已定稿小改动可在授权和保护规则允许时直入 main，重大实验、科研结论、代码、目录迁移、大量删除使用 PR。同一活动项目复用一个分支和 PR；写入前核对远端 SHA、工作区及并发修改；持续报告优先更新原文件，独立实验轮次证据不得覆盖。完成后检查合并、首页、证据及废弃分支。服务器唯一主 clone 与全局入口同步另行实际核验。

PR #83 已转 Ready 并按仓库规则成功合并，合并提交为 `b860b4168a9b588993b146df49b4a2d39d7fef96`；远端 main 的 README 和五个一级目录可读，服务器唯一主 clone 已切换并跟踪 main。仓库规范源文件为 main 的 `AGENTS.md` 与 `00_management/standards/researchops.md`；部署副本分别是服务器根 `AGENTS.md` 与 `researchops/researchops.md`，二者逐字一致。全局入口 `/home/ubuntu/.codex/AGENTS.md` 指向这两份部署副本与唯一 clone；新启动的只读 Codex CLI（0.169.0）从服务器根目录实际返回全局标记、main、registry、VLSU/ImpForge/TriggerBench 状态及两项正式禁令，exit 0。ResearchOps 验收矩阵中的 Windows 网络/客户端异常恢复和短时资源实测已于 2026-12-04 在 Windows 本机完成；真实 GPU smoke 仍未执行，正式自动科研运行与科研文件自动删除保持禁用。详见下方最新验收记录。

## 2026-12-04｜历史分支与 Windows 通知收尾状态

用户确认无需保留的 6 个 R2/R3/R4 综述草稿分支，删除前远端 SHA 与任务表一致，未发现新增非综述提交、活动 worktree 或进程依赖；已逐名从远端删除。H1 分支 `e6d80b030d43918ca502091717e9334aaab5b561` 的 192 个旧文件未导入正式实验目录；必要的 180 条预测口径、Joint TP19/TN32/FP4/FN17、Accuracy 70.83%、Unsafe Recall 52.78%、F1 0.6441、Pair Accuracy 41.67%、PIVOT/NO-GO、创新性近邻和未完成人审/正式协议等边界，已写入 [既有结论文件](legacy_branch_conclusions_20261201.md) 并在 main 远端核验。确认无活动 H1 worktree/进程后，H1 分支也已删除。原始未合并提交删除后不保证永久可访问，因此必要结论以 main 文件为准。

旧 Windows QA 事件 `0067e985234fe8a324461612` 的服务器事件与 ACK 实测匹配：`channel=windows`、`status=DISPLAY_REQUESTED`、`received_at=2026-12-03T11:58:52.8597957Z`。它证明联网后手动运行 `-Once` 处理积压事件，**不证明持续运行客户端断网自动恢复**。旧测试第二客户端 ExitCode=1，但未捕获 stderr；潜在原因包括启动参数或第一客户端尚未完全退出时的 Mutex 竞争，当前不能定论。旧版脚本的正式队列与 QA 队列 SHA 相同。新 [Draft PR #85](https://github.com/YuSun-WK/implicit-content-research/pull/85) 将启动异常写入 stderr，并在测试指南中明确等待第一进程结束、捕获第二进程 PID/参数/SHA/stdout/stderr/ACK 与同 PID CPU/内存。QA 队列已部署该版本；正式队列脚本暂未更换。新事件 `f9cc8f1c355afa6d2b560ef1` 已排队，**Windows 端自动网络恢复、异常恢复及资源采样仍待一次真实测试**。该事件不能用旧事件 ACK 代替。

本轮未启用 Windows 自启动、正式科研自动运行或正式科研文件自动删除。真实 GPU smoke 留待获批的新科研项目。GitHub 历史分支已清至 main；为等待 Windows 实测，当前另有一个通知诊断活动分支和 Draft PR #85，不能将其当作无意义历史分支删除。

## 2026-12-04 Windows Mutex 诊断更新

上次用户测试的 P2 stderr 明确显示同队列 Mutex 获取失败，客户端按单实例保护主动拒绝启动；当时锁持有者没有捕获，不能推断是网络异常或永久残留。服务器核验 `f9cc8f1c355afa6d2b560ef1` 事件存在且无 ACK。现有 PR #85 增加启动 PID/Mutex 诊断与隔离 QA 脚本；新队列和事件见 Windows 指南。异常退出后释锁、同 PID 自动网络恢复及 CPU/内存实测仍为 NOT TESTED，等待 Windows 实测。正式队列未部署该修改。


### 2026-12-04｜Windows QA 脚本竞态修正与静态验收

PR #85 的分阶段测试脚本此前仅等待 P1 存活 3 秒便强制终止，未证明 P1 已完成启动并取得目标 Mutex，存在“尚未拿锁就被杀掉”的假阳性风险。本次改为等待客户端成功启动横幅，显式验证 P1 持有 Mutex 后再终止；P1 退出后重新获取 Mutex，P2 启动后也必须先输出成功横幅才开始离线采样。stdout/stderr 改为异步捕获，避免重定向管道阻塞。为兼容无 BOM 的 Windows PowerShell 5.1 文件读取，测试脚本内提示文本改为 ASCII。

新增 Windows PowerShell 5.1 语法检查 Actions；run [47324348184](https://github.com/YuSun-WK/implicit-content-research/actions/runs/47324348184) 对正式通知脚本与 QA 脚本均返回 PARSE PASS，结论 success。此结果只证明语法可解析，不代表 Windows 本机的 SMB 断网恢复、Mutex 运行时、弹窗或资源采样已经通过。此段是修正脚本时的静态验收快照；之后的 Windows 本机实测结果见下节。PR #85 继续保持 Draft，正式队列脚本未替换。


## 2026-12-04｜Windows 本机 SMB 诊断与 P1/P2 恢复验收

Windows PowerShell 5.1 在交互式本机桌面运行 PR #85 QA 脚本。指定 SMB 共享曾间歇性不可达；Windows 到目标 22/445 超时时，跳板机到目标两端口可连。目标 `smbd` active、445 监听、`testparm -s` 的 `[share]` 路径正确，QA 目录存在。该现象指向 Windows→目标 ZeroTier 直连路径不稳定，底层原因尚未定位；没有修改网络、Samba 或防火墙配置。连接恢复后，Windows 实际读取隔离 QA 目录；目标事件最初为 `.pending`、无旧 ACK。共享客户端和 PR 文件 SHA256 同为 `A3BADBB6ECA466FC283E031378BC1C008D1F3AB92C449B7EF3E404208EA0C08B`。

首轮测试控制脚本的 PowerShell 异步回调触发 `PSInvalidOperation` / `ScriptBlock.GetContextFromTLS`，ExitCode=2，事件未消费。已仅修复 QA 脚本的输出捕获，提交 `f0939287c9929b8bfb384d09141258c5a917b608`；PowerShell 5.1 语法和独立 stdout/stderr 捕获验证通过。实际运行的 QA 脚本 SHA256 为 `A3F64109D9D5A8B385643C089B2C9566043E81EB29B598F26D3F8E20952B8BA9`。

最终测试 ExitCode=0。P1 PID 21928 成功启动并确实持有目标 Mutex，强制退出 ExitCode=-1 后 Mutex 可重新获取。用户手动断开 ZeroTier，Windows 确认 QA 共享不可达；P2 PID 4624 离线启动并持续运行。用户手动恢复连接后，共享再次可达，同一 P2 PID 自动写入 `event_id=77648ee1722ba332776e9f56`、`channel=windows`、`status=DISPLAY_REQUESTED`、`received_at=2026-12-04T11:58:02.9525625Z` 的唯一 ACK。事后两 PID 均不存在，Mutex 可重新获取。

P2 离线平均 CPU 0.013%、在线 0.074%；离线 WorkingSet 82.16→82.20 MiB、PrivateBytes 68.86→68.83 MiB；在线 WorkingSet 77.38→85.59 MiB、PrivateBytes 63.60→65.63 MiB。短时未见异常 CPU、持续明显内存增长或进程泄漏，不能据此证明长期无内存泄漏。`DISPLAY_REQUESTED` 不代表本次人工再次确认弹窗/声音。Windows P1/P2 恢复与短时资源项目改为 PASS；ZeroTier 直连持续稳定性仍失败，真实 GPU smoke 仍为 NOT TESTED，正式启用维持 BLOCKED。详情与关键输出见 [Windows 本机诊断与验收](windows_notify_recovery_qa_20261204.md)及[输出证据](windows_notify_recovery_qa_20261204_evidence.txt)。PR #85 保持 Draft，未合并、未关闭；正式通知队列未替换。
