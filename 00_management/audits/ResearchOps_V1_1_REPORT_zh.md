# ResearchOps V1.1｜可靠性加固与正式启用验收报告

日期：2026-12-01—02。基线为 PR #83 的 `4605b130fcd7477aeb8e2d56a4fca2df01aa4d72`。本轮保持五目录布局，没有恢复旧实验、下载数据或模型、启动新的正式科研实验，未干扰其他训练进程。完整逐项结果见 `acceptance_matrix.csv`；下述 PASS 仅指已执行的合成或环境测试。

## 1. 实际可用功能

- 目录与注册表：已批准的五目录保持原状；本地 registry 仍为空。Codex CLI 0.169.0 的网络 doctor 为 4/4 通过。从标准根目录、projects 隔离目录和树外非 Git 目录执行只读 Codex，均准确返回全局 AGENTS QA 标记与本地 registry 路径，确认本机的全局入口实际被加载。
- 单 worker CPU 合成 runner：`preflight → smoke → launch → status/validate`。23 项回归及独立残留进程测试覆盖 smoke 缺失、样本数、格式、可复算指标、启动 marker 缺失/延迟/立即退出、启动异常、退出码、超时、子进程残留、过期配置和输入、GPU 预留、PID 复用、清理边界及通知幂等。smoke 与正式输出目录隔离；launch 前重做 Git、配置、数据、模型 manifest、Python/依赖及 GPU 资源检查；多个本工具任务对同一 GPU 的原子预留发生冲突时拒绝后者。多 worker 明确拒绝。
- 独立运行：专用测试 SSH 连接中启动短 CPU 合成任务，连接关闭时 worker 仍 RUNNING；重新连接后取得 SUCCEEDED、退出码 0、日志和完整结果。临时 SSH QA 公钥已从 `authorized_keys` 移除。另用专用 Codex exec 会话启动 55 秒 CPU 合成任务；该会话退出时任务仍 RUNNING，之后 SUCCEEDED。两个测试均未终止当前主会话。
- Codex 通知：CLI 正式支持 `queue --thread --resume`。向已退出的独立测试会话投递合成终态事件后，会话自动恢复，检查终态和验证报告，并写匹配 event_id 的 `CONSUMED` 回执。模拟 CLI 故障测试通过失败重试、已排队去重及消费确认；不向 tmux pane 输入命令。
- GitHub 合成归档：独立 [Draft PR #84](https://github.com/YuSun-WK/implicit-content-research/pull/84) 存 13 个轻量合成文件，含任务、代码、配置、日志、smoke、manifest、终态、原始/汇总指标、预测、验证、中文报告与清单。敏感扫描拒绝密钥、私有绝对路径和权重；远端分支 SHA、PR Draft 状态、清单和文件哈希已核对。SSH 推送客户端因断线退出 128，但远端提交实际存在；`publish --recover` 使用远端 ref 快照恢复而未重复提交。
- 清理：默认 dry run。合成 QA 通过远端核验后，只删除 allowlist 的 `tmp/regenerable.txt`；依赖引用、打开的文件描述符、软链接、正式输出和越界路径均保留。错误远端 SHA 会阻止删除。正式 `research` 模式仍禁止 `--apply`，未启用自动删除。

## 2. 待处理与边界

- **Windows 通知 BLOCKED**：服务器 Samba `[share]` 和 TCP 445 已核验，脚本与安全事件已放在共享队列。服务器无法确认 Windows 桌面实际弹窗、提示音或用户回执。普通模式的 `DISPLAY_REQUESTED` 仅表示 Windows API 请求，只有 `-ConfirmDisplay` 后用户选择 Yes 才写 `USER_CONFIRMED`。异常退出在弹窗与回执之间可能重显同一事件；已有回执后按 event_id 去重。离线重连补发逻辑已实现，桌面端尚未实测。
- **R8 PDF 构建 PASS**：新增只读 GitHub Actions QA，仓库权限为 `contents: read`，不自动 commit/push，也不覆盖历史 PDF。本轮 Actions 已成功完成，详见下节；旧 GPU 服务器的 Chromium 下载故障不再阻止采用 Actions 路径。
- **正式 GPU 研究任务 NOT TESTED**：本轮按指令不加载真实模型或运行真实样本。真实 5–10 样本/2–5 optimizer step smoke、梯度/显存/保存、科学指标与多 worker 都尚未验收。多 worker 启动被工具禁止；GPU 预留只能协调本工具的任务，并通过 `nvidia-smi` 拒绝已占用资源，不替代人工确认其他科研进程的 GPU 计划。
- **真实科研归档 NOT TESTED**：PR #84 仅验证合成路径。实际项目还需人工核对许可、脱敏、task approval、模型/数据来源与独立 Draft PR。`publish` 拒绝未经批准的项目名或敏感文件，不能将合成数字作为研究结果。

## 3. R8 只读 Actions QA

工作流：`.github/workflows/r8-readonly-qa.yml`，由本分支 push 触发。使用 Node 24、Pandoc、Noto CJK、Poppler 与 Playwright Chromium；构建后运行 `check_pages.cjs`、PDF 页数、图 1–5、表 1–7、九章、附录、50 条参考文献和指定文本检查，仅上传 7 天 artifact。运行链接：[R8 read-only QA](https://github.com/YuSun-WK/implicit-content-research/actions/runs/46662800705)。**PASS。** 运行 `46662800705` 完成且 job 全步骤成功。实际 PDF 46 页，图表检查 PDF 17 页；`check_pages.cjs` 验证图 1–5、表 1–7、九章、附录 A/B、50 条有序参考文献和非空页，文本检查也通过。临时 artifact `15495813410`（约 3.9 MB，保留 7 天）包含 PDF 与 QA 文件。运行后 main 仍为 `87311c53596ee5dde2b83f7683bf12ec35b6a923`，PR #83 当时 head 仍为 `0b7a2b1b2fb819134d8b00d3ec69660b01bc7a0e`，没有自动提交或覆盖历史 PDF。

## 4. 需要用户本人完成

在 Windows 桌面按 `windows_notification_client_guide_zh.md` 的命令连接 Samba 共享，运行 `-Once -ConfirmDisplay`，确认弹窗与提示音，并提供 `37d243811506a872cac1c707.ack.json` 的 `USER_CONFIRMED` 结果或失败现象。之后如需持续桌面通知，运行指南中的循环命令；尚未安装自启动服务。

## 5. 正式启用与合并判断

**不建议正式启用自动研究运行或自动删除。** 目录、CPU runner、独立 tmux、SSH 断线、全局规范、Codex 自动恢复和合成 GitHub 归档已有真实测试证据；Windows 桌面闭环及首个批准科研项目的 GPU smoke 未齐。V1.1 可用于继续做合成 QA 与准备已批准任务，不能把合成 PASS 推广为真实 GPU 科学运行通过。

**PR #83 暂不满足合并 main 的条件，保持 Draft。** 先收齐 Windows 用户确认，再在首个用户批准的新项目中验收真实 GPU smoke 与归档；如仍有失败，按 acceptance matrix 保留 BLOCKED/FAIL 和恢复步骤，不伪造成功。

## 6. 证据索引

- `researchops_v11_regression_evidence.json`：23 项 CPU 合成回归。
- `researchops_v11_ssh_evidence.json`：专用 SSH 断线/重连。
- `researchops_v11_codex_evidence.json`：Codex 退出续跑、自动恢复与消费 ACK。
- `researchops_v11_agents_evidence.json`：三个启动目录的全局规范加载。
- `researchops_v11_archive_evidence.json`：Draft PR #84 与远端 SHA。
- `researchops_v11_cleanup_evidence.json`：dry run、远端/依赖/打开文件/软链接边界。
