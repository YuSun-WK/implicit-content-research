# ResearchOps V1.1｜可靠性加固与正式启用验收报告

> 本文件记录迁移前的 V1.1 阶段性验收；2026-12-02 目录迁移、PR #84 收尾及 Windows 离线补发后的当前结论以 `ResearchOps_FINAL_REPORT_zh.md` 和 `acceptance_matrix.csv` 为准。

日期：2026-12-01—02。基线为 PR #83 的 `4605b130fcd7477aeb8e2d56a4fca2df01aa4d72`。本轮保持五目录布局，没有恢复旧实验、下载数据或模型、启动新的正式科研实验，未干扰其他训练进程。完整逐项结果见 `acceptance_matrix.csv`；下述 PASS 仅指已执行的合成或环境测试。

## 1. 实际可用功能

- 目录与注册表：已批准的五目录保持原状；本地 registry 当时尚无已批准项目/模型；当前已登记 3 个实存数据集版本与主仓库位置。Codex CLI 0.169.0 的网络 doctor 为 4/4 通过。从标准根目录、projects 隔离目录和树外非 Git 目录执行只读 Codex，均准确返回全局 AGENTS QA 标记与本地 registry 路径，确认本机的全局入口实际被加载。
- 单 worker CPU 合成 runner：`preflight → smoke → launch → status/validate`。23 项回归及独立残留进程测试覆盖 smoke 缺失、样本数、格式、可复算指标、启动 marker 缺失/延迟/立即退出、启动异常、退出码、超时、子进程残留、过期配置和输入、GPU 预留、PID 复用、清理边界及通知幂等。smoke 与正式输出目录隔离；launch 前重做 Git、配置、数据、模型 manifest、Python/依赖及 GPU 资源检查；多个本工具任务对同一 GPU 的原子预留发生冲突时拒绝后者。多 worker 明确拒绝。
- 独立运行：专用测试 SSH 连接中启动短 CPU 合成任务，连接关闭时 worker 仍 RUNNING；重新连接后取得 SUCCEEDED、退出码 0、日志和完整结果。临时 SSH QA 公钥已从 `authorized_keys` 移除。另用专用 Codex exec 会话启动 55 秒 CPU 合成任务；该会话退出时任务仍 RUNNING，之后 SUCCEEDED。两个测试均未终止当前主会话。
- Codex 通知：CLI 正式支持 `queue --thread --resume`。向已退出的独立测试会话投递合成终态事件后，会话自动恢复，检查终态和验证报告，并写匹配 event_id 的 `CONSUMED` 回执。模拟 CLI 故障测试通过失败重试、已排队去重及消费确认；不向 tmux pane 输入命令。
- GitHub 合成归档：独立 [Draft PR #84](https://github.com/YuSun-WK/implicit-content-research/pull/84) 存 13 个轻量合成文件，含任务、代码、配置、日志、smoke、manifest、终态、原始/汇总指标、预测、验证、中文报告与清单。敏感扫描拒绝密钥、私有绝对路径和权重；远端分支 SHA、PR Draft 状态、清单和文件哈希已核对。SSH 推送客户端因断线退出 128，但远端提交实际存在；`publish --recover` 使用远端 ref 快照恢复而未重复提交。
- 清理：默认 dry run。合成 QA 通过远端核验后，只删除 allowlist 的 `tmp/regenerable.txt`；依赖引用、打开的文件描述符、软链接、正式输出和越界路径均保留。错误远端 SHA 会阻止删除。正式 `research` 模式仍禁止 `--apply`，未启用自动删除。

## 2. 待处理与边界

- **Windows 首次桌面验收 PASS，后续可靠性测试 NOT TESTED**：服务器实际读取 Samba QA 事件及 ACK，event_id 与 run 内事件相符，`USER_CONFIRMED` 时间 `2026-12-02T06:17:50.3783421Z`，只找到一份 ACK。离线补发事件已预置，去重、异常退出和网络恢复仍待 Windows 实测；日常 `DISPLAY_REQUESTED` 不等于用户实际看见。
- **R8 PDF 构建 PASS**：新增只读 GitHub Actions QA，仓库权限为 `contents: read`，不自动 commit/push，也不覆盖历史 PDF。本轮 Actions 已成功完成，详见下节；旧 GPU 服务器的 Chromium 下载故障不再阻止采用 Actions 路径。
- **正式 GPU 研究任务 NOT TESTED**：本轮按指令不加载真实模型或运行真实样本。真实 5–10 样本/2–5 optimizer step smoke、梯度/显存/保存、科学指标与多 worker 都尚未验收。多 worker 启动被工具禁止；GPU 预留只能协调本工具的任务，并通过 `nvidia-smi` 拒绝已占用资源，不替代人工确认其他科研进程的 GPU 计划。
- **真实科研归档 NOT TESTED**：PR #84 仅验证合成路径。实际项目还需人工核对许可、脱敏、task approval、模型/数据来源与独立 Draft PR。`publish` 拒绝未经批准的项目名或敏感文件，不能将合成数字作为研究结果。

## 3. R8 只读 Actions QA

工作流：`.github/workflows/r8-readonly-qa.yml`，由本分支 push 触发。使用 Node 24、Pandoc、Noto CJK、Poppler 与 Playwright Chromium；构建后运行 `check_pages.cjs`、PDF 页数、图 1–5、表 1–7、九章、附录、50 条参考文献和指定文本检查，仅上传 7 天 artifact。运行链接：[R8 read-only QA](https://github.com/YuSun-WK/implicit-content-research/actions/runs/46662800705)。**PASS。** 运行 `46662800705` 完成且 job 全步骤成功。实际 PDF 46 页，图表检查 PDF 17 页；`check_pages.cjs` 验证图 1–5、表 1–7、九章、附录 A/B、50 条有序参考文献和非空页，文本检查也通过。临时 artifact `15495813410`（约 3.9 MB，保留 7 天）包含 PDF 与 QA 文件。运行后 main 仍为 `87311c53596ee5dde2b83f7683bf12ec35b6a923`，PR #83 当时 head 仍为 `0b7a2b1b2fb819134d8b00d3ec69660b01bc7a0e`，没有自动提交或覆盖历史 PDF。

## 4. 需要用户本人完成

首次弹窗/声音已由用户完成并获服务器侧 ACK 核验，不需重测。后续只需按更新的 `windows_notification_client_guide_zh.md` 对预置离线事件运行两次客户端，回传 ACK 与第二次去重结果；异常退出、网络恢复及资源占用需另行实测。

## 5. 正式启用与合并判断

**不建议正式启用自动研究运行或自动删除。** 首次 Windows 桌面确认已通过，CPU 合成通知生命周期与服务器盘点亦通过；离线/异常/网络端到端及首个批准科研项目的 GPU smoke 仍未齐。V1.1 可用于合成 QA 和准备已批准任务，不能把合成 PASS 推广为真实 GPU 科学运行通过。

**PR #83 暂不满足合并 main 的条件，保持 Draft。** 待补齐 Windows 可靠性实测和首个用户批准项目的真实 GPU smoke/归档；旧目录迁移另需用户确认，不与本次代码验收混淆。

## 6. 证据索引

- `researchops_v11_regression_evidence.json`：23 项 CPU 合成回归。
- `researchops_v11_ssh_evidence.json`：专用 SSH 断线/重连。
- `researchops_v11_codex_evidence.json`：Codex 退出续跑、自动恢复与消费 ACK。
- `researchops_v11_agents_evidence.json`：三个启动目录的全局规范加载。
- `researchops_v11_archive_evidence.json`：Draft PR #84 与远端 SHA。
- `researchops_v11_cleanup_evidence.json`：dry run、远端/依赖/打开文件/软链接边界。

## 7. V1.1-Final 服务器盘点与通知生命周期（2026-12-02）

- 服务器已盘点 73 项路径/类别，详情见 `server_asset_inventory_20261202.md` 与 CSV。旧 `/home/ubuntu/data/project/implicit-content-research` 是 PR #83 主 Git clone，约 37.1 MB；不是本轮重新创建，没有在旧目录开展新科研实验。它与 `my_project` 并存，是因为 V1 仅建立新科研根目录，尚未迁移仓库工作副本。主 clone 关联 R8 detached worktree；另有 PR #84 合成归档独立 clone。
- 实际逐文件清理本轮生成的两个 Python 字节码和五个失败启动准备文件（回归期间再次生成的字节码也已删除，不重复计入净释放），按分配块统计 **至少 118,272 B 净释放**；意外 QA `--help/` 目录也已逐文件删除，但删除前未记录块数，不计入精确释放量。未删除任何旧 clone、worktree、历史 QA、数据集、模型、正式日志或其他用户文件。待确认的候选上限约 112 MB（QA archive clone 21.6 MB、R8 worktree 73.2 MB、既有 QA 目录约 17.1 MB；后两者含待核查原始证据），不可直接批量清理。
- 建议只新增 `my_project/repositories/` 作为正式 Git clone 位置，临时 QA 统一用现有 `researchops/` 下的明确临时子目录；无需再新增顶层 `tmp/`。迁移旧 clone 前先提交本轮变更、核对进程/路径、修复 Git linked worktree 元数据与 QA clone origin。Samba 通知共享仍保留原位置，避免破坏 Windows UNC；本轮没有创建提议目录或执行正式迁移。
- 通知维护复用 `researchops.py notification-maintain`，默认 dry run，7 天可配置。正式任务须显式规定 Windows 有效 ACK；只有合法终态、Windows ACK、Codex CONSUMED、结果审计、GitHub 远端核验、无依赖、保留期到且时钟正常才清理共享队列事件和 ACK，run 内原始证据保留。单个 SQLite 历史库保留去重/审计摘要，已清理 ID 拒绝重发。合成 QA 独立测试删除 1 组（361 B）、保留 10 组，重复清理 0；正式科研文件 `cleanup --apply` 仍禁用。新通知或归档核验可顺带触发维护，仓库提供 `notification_maintenance.example.json`，服务器本地配置与依赖索引置于 `my_project/registry/`；未安装常驻服务。
- Windows 客户端更新为默认 15 秒轮询，网络异常退避至 300 秒，单实例 Mutex，通知对象释放，最多 10000 个已完成 ID 内存缓存，避免重复读取 ACK，不调用大模型且不写持续日志。未获得 Windows CPU/内存实测数值；性能风险主要在未完成事件积压或长时间共享不可用，仍需用户端采样。
- PR #84 合成树实际 14 个文件（13 个来源文件加 inventory），PR #83 保存流程和远端核验摘要。建议证据审阅完成后再决定关闭 PR #84 和删除测试分支；本轮保留。
- 详细清理、迁移及需批准事项见 `cleanup_migration_plan_20261202.csv`；Windows 初次 ACK 和合成生命周期证据见 `researchops_notification_final_evidence_20261202.json`。
