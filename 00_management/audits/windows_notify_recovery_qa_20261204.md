# PR #85｜Windows SMB 链路诊断与通知恢复验收

日期：2026-12-04（北京时间）。测试在用户的 Windows 交互式桌面会话执行，Windows PowerShell 5.1.26100.9818。PR #85 保持 Draft，未合并、未关闭。

## 1. 拓扑与网络诊断

实际通知路径为 Windows ZeroTier 地址 `192.168.191.162` → 目标 `192.168.191.243:445` → Samba `[share]` → `researchops_notifications/v11_qa/qa_mutex_20261204_7f4e`。现有 SSH 别名 `sunyu-codex` 经 `192.168.191.239:22` 跳板连接目标内网 `10.63.77.78:22`；SSH 路径仅用于只读诊断，通知验收没有经 SSH 或隧道代替 Windows SMB。

| 检查 | 实测 |
| --- | --- |
| Windows → 跳板 `192.168.191.239:22` | 多次可连接，也出现短时超时；需要认证时由用户在本机 SSH 窗口输入，未收集密码。 |
| Windows → 目标 `192.168.191.243:22/445` | 19:40 前后均超时；19:47 左右恢复，两端口可连，QA UNC 连续三次可访问；测试结束后再次出现 SSH 超时和 SMB 枚举卡住，20:03 又恢复。链路存在间歇性不可达。 |
| 跳板 → 目标 `192.168.191.243:22/445` | 在跳板 `tiaoban` 用 Python socket 实测：22 端口连接 0.04 秒，445 端口连接 0.00 秒。诊断脚本在结果打印后因 CRLF 多出 bash 错误而 ExitCode=127；上述两次 socket 连接已在错误前完成。 |
| 目标 Samba | `smbd` 为 `active`；`ss -lntp` 显示 `0.0.0.0:445` 和 `[::]:445` 监听；`testparm -s` 成功，`[share]` 的 `path=/home/ubuntu/data/samba_share`。 |
| 目标 QA 目录 | `/home/ubuntu/data/samba_share/researchops_notifications/v11_qa/qa_mutex_20261204_7f4e` 存在；Windows 已实际读取该 UNC 中的文件并完成 SHA256 对比。 |
| 防火墙 | 目标 `ufw status` 为 `inactive`。后续尝试读取完整 `iptables`/`nftables` 规则时目标链路再次卡住，故不声称已排除全部防火墙规则。 |

分类：A（Samba 未监听）不成立；B（跳板无法访问目标 445）不成立；C（跳板可访问而 Windows 直连间歇失败）已观察到。证据指向 Windows→目标 ZeroTier 直连路径间歇失效；底层 UDP、NAT、对等节点或路由原因尚未定位，不能将其断言为具体配置错误。[ZeroTier 官方排障指南](https://docs.zerotier.com/faq/connectionissues/)建议在故障时同时检查两端 `zerotier-cli peers` 和 `info`。

用户在 Windows UAC 中同意仅执行只读 ZeroTier CLI 诊断。20:11 本机 `zerotier-cli info` 为 `ONLINE`，网络 `3efa5cb78abcda05` 为 `OK`，地址仍为 `192.168.191.162/24`；`peers` 共 101 个，其中 90 个 `DIRECT`、11 个 `RELAY`。本次未能从 Windows 输出唯一识别目标节点，因此**不能**推断目标本身处于 `RELAY`。同一时段目标 SSH 仍有超时，说明本机整体 `ONLINE` 状态不保证到该目标的持续可达。该只读提升权限由用户手动确认，不涉及配置变更。

本次没有修改 ZeroTier、Windows 网络、注册表、防火墙、Samba 或服务器防火墙。用户仅按测试提示手动临时断开并恢复 ZeroTier 连接。没有启用开机自启动、停止其他通知客户端、操作正式通知队列或科研实验。

SSH 1445 本地转发未用于验收。Windows 本机 445 已由 PID 4 监听，`LanmanServer` 正在运行；普通 UNC 路径不能直接指定 1445。当前 Windows 可用显式替代端口 SMB 映射，但[微软文档](https://learn.microsoft.com/en-us/windows-server/storage/file-server/smb-ports?tabs=powershell)要求支持的系统版本和管理员权限，并需显式映射；这会改变本次脚本使用的原始 UNC 路径，不能代替本次真实共享恢复测试。未更改本机 445、hosts 或 loopback 配置，也未假定 `\\localhost\share` 可用。

## 2. PR 版本与前置条件

测试开始时 PR head 为 `ef7c543268b7770fb75c60a98e614b06bad482f6`。首次实际运行发现 QA 控制脚本用 PowerShell 脚本块作为异步 stdout/stderr 回调，在 Windows PowerShell 5.1 中触发 `PSInvalidOperation` / `ScriptBlock.GetContextFromTLS`，控制进程 ExitCode=2；Windows Error Reporting 有对应记录。失败发生在 P1 启动后、事件提升前，事件仍是 `.pending`，没有 ACK。另一次记录输出的外层命令行触发了 QA 脚本宽泛的“已有客户端”匹配，ExitCode=1，也没有启动 P1/P2。已改为独立前台启动器，保留原测试逻辑。

仅修复 PR 的独立 QA 脚本异步输出回调：以 .NET 事件处理器入队，未修改正式通知客户端。修复提交 `f0939287c9929b8bfb384d09141258c5a917b608`。本机 PowerShell 5.1 解析 0 错误，独立子进程 stdout/stderr 捕获实测通过。重新从该提交下载并执行的 QA 脚本 SHA256 为 `A3F64109D9D5A8B385643C089B2C9566043E81EB29B598F26D3F8E20952B8BA9`，Git blob SHA 为 `d8363af75efce05ffa79cca98782366339765209`。

正式测试前，QA 队列可访问；事件 `77648ee1722ba332776e9f56.pending` 存在，同 ID `.json` 和 `.ack.json` 均不存在。共享中的 `windows_notify.ps1` 与该 PR head 中同路径文件逐字节相同，SHA256 均为 `A3BADBB6ECA466FC283E031378BC1C008D1F3AB92C449B7EF3E404208EA0C08B`。未使用共享目录里的旧版 QA 控制脚本。

## 3. P1、P2 与 ACK

| 阶段 | 实测结果 |
| --- | --- |
| P1 异常退出 | PID `21928`，启动 `2026-12-04T11:53:35.7622004Z`；成功横幅出现；存活时目标 Mutex 获取失败，证明 P1 持锁；只对本测试 P1 调用强制终止，ExitCode `-1`；退出后目标 Mutex 可重新获取。 |
| 事件准备 | P1 退出后，QA 事件从 `.pending` 提升为 `.json`，当时无客户端运行。 |
| 断网与 P2 | 用户手动断开 ZeroTier；Windows 确认 `QueueAccessibleOffline=False`。P2 PID `4624`，启动 `2026-12-04T11:56:07.2146726Z`，成功横幅出现，离线阶段持续运行并记录“Queue unavailable; retrying with backoff”。 |
| 恢复与 ACK | 用户手动恢复 ZeroTier；Windows 确认 `QueueAccessibleOnline=True`。同一 P2 PID `4624` 自动处理事件；ACK 的 `event_id=77648ee1722ba332776e9f56`、`channel=windows`、`status=DISPLAY_REQUESTED`、`received_at=2026-12-04T11:58:02.9525625Z`，文件修改时间约北京时间 19:58:03。只发现一份同 ID ACK。 |
| 清理 | QA 脚本 ExitCode `0`、输出 `QA PASS`；仅将本次 P2 终止，P2 ExitCode `-1`。事后 PID 21928/4624 均不存在，Mutex 可重新获取。 |

控制脚本记录了两进程启动时刻与退出状态、ExitCode，但没有记录精确退出时刻。P2 在 19:58:38 的前台测试结束前退出；不能把该上界当成精确退出时间。`DISPLAY_REQUESTED` 证明客户端发出了系统通知请求并写入 ACK，不等于本次用户再次人工确认弹窗或声音；先前独立的 `USER_CONFIRMED` 验收见原矩阵。

## 4. 资源实测

CPUSeconds 是进程累计 CPU 秒数；平均 CPU 百分比采用 QA 脚本按逻辑处理器数量归一化的两个采样点差值。

| 阶段 | UTC 采样时刻 | PID | CPUSeconds | WorkingSet | PrivateBytes |
| --- | --- | ---: | ---: | ---: | ---: |
| offline-1 | 11:56:07.768 | 4624 | 0.500000 | 86,155,264 B（82.16 MiB） | 72,204,288 B（68.86 MiB） |
| offline-2 | 11:56:22.858 | 4624 | 0.531250 | 86,192,128 B（82.20 MiB） | 72,171,520 B（68.83 MiB） |
| online-1 | 11:57:49.928 | 4624 | 0.578125 | 81,141,760 B（77.38 MiB） | 66,686,976 B（63.60 MiB） |
| online-2 | 11:58:20.382 | 4624 | 0.937500 | 89,743,360 B（85.59 MiB） | 68,820,992 B（65.63 MiB） |

离线平均 CPU `0.013%`，在线平均 CPU `0.074%`。离线 15.09 秒内 WorkingSet 增加 `0.035 MiB`、PrivateBytes 减少 `0.031 MiB`；在线 30.45 秒内 WorkingSet 增加 `8.203 MiB`、PrivateBytes 增加 `2.035 MiB`，期间处理了通知。未观察到异常高 CPU、明显持续内存攀升、恢复后的重复客户端或遗留进程；短时采样不能证明长期没有内存泄漏。

## 5. 判定与剩余事项

| 项目 | 判定 |
| --- | --- |
| Windows P1 异常退出、Mutex 释放与重新获取 | **PASS** |
| Windows P2 同 PID 断网恢复、真实 ACK | **PASS** |
| Windows 客户端短时 CPU/内存实测 | **PASS**；长期泄漏仍未验证 |
| Windows→目标 SMB 链路持续稳定 | **FAIL**；已观察到间歇性不可达，根因待定位 |
| 完整目标防火墙规则与两端 ZeroTier 对等状态在故障当下对照 | **NOT TESTED** |
| 真实 GPU 模型 smoke | **NOT TESTED**；正式启用仍 **BLOCKED** |

后续应在下次直连故障发生时同步采集 Windows 与目标的 ZeroTier `info`/`peers`、路由和目标 445 探测，确认是否为对等链路或 UDP 路径问题，再提交最小配置修改方案供用户批准。当前不开放 445、不改防火墙/注册表/ZeroTier/Samba、不使用 SMB 隧道替代原 UNC。PR #85 保持 Draft，等待代码审阅；不合并或关闭。
