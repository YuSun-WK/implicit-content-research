# Windows 通知客户端操作与验收（ResearchOps V1.1）

服务器 Samba `[share]` 的 Linux 路径经 `testparm` 核验为 `/home/ubuntu/data/samba_share`。首次桌面事件 `37d243811506a872cac1c707` 的服务器 ACK 已核验为 `USER_CONFIRMED`，时间 `2026-12-02T06:17:50.3783421Z`；无需重测弹窗和声音。

## 已完成的一次性桌面验收（追溯命令）

在您已登录的 Windows 桌面打开 PowerShell，把以下命令中的 `<服务器地址>` 替换为平时访问该 Samba 共享的主机名或 IP。无需在命令中写密码；如共享需要登录，先按 Windows 提示使用已有账户连接。

```powershell
$queue = '\\<服务器地址>\share\researchops_notifications\v11_qa'
Test-Path -LiteralPath $queue
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$queue\windows_notify.ps1" -QueueDirectory $queue -Once -ConfirmDisplay
Get-Content -LiteralPath "$queue\37d243811506a872cac1c707.ack.json" -Raw
```

`Test-Path` 必须返回 `True`。客户端会播放系统提示音并请求显示通知气泡，然后弹出确认框；只有您选择 **Yes** 才写入 `USER_CONFIRMED` 回执。若未看到气泡或未听到声音，请选择 **No**，事件保留在队列以便重试，并告知实际现象。检查回执的 `event_id` 应与文件名一致、`status` 应为 `USER_CONFIRMED`。如 `Test-Path` 为 `False`，先确认共享路径、Windows 网络和 Samba 登录，再重试。

## 日常运行与离线补发

桌面验收通过后，在保持 PowerShell 窗口运行的前提下执行：

```powershell
$queue = '\\<服务器地址>\share\researchops_notifications'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$queue\windows_notify.ps1" -QueueDirectory $queue
```

客户端每 15 秒检查共享队列，不调用大模型。关机或网络断开时，服务器端 JSON 事件留在队列；重新连接并重启命令后，未回执事件会再次处理。客户端异常退出发生在弹窗请求与回执写入之间时可能重复弹窗；同一 `event_id` 有有效回执后会去重。普通循环模式写 `DISPLAY_REQUESTED`，表示 Windows API 已接受弹窗请求，**不等同用户实际看见**；本次验收使用 `-ConfirmDisplay` 获取人工确认。脚本从不执行事件中的命令。

当前未安装自启动服务或计划任务。完成桌面验收后，是否将客户端加入 Windows 自启动可另行决定；在那之前关闭 PowerShell 窗口就停止通知客户端，服务器事件仍保留。

## 离线补发和去重（已通过，以下为追溯命令）

服务器实际读取事件及 ACK：event_id 一致，状态 `DISPLAY_REQUESTED`，时间 `2026-12-02T07:56:54.3543833Z`。用户报告两次运行的 ACK 修改时间不变，服务器仅一份回执；该事件的文件去重通过，无需重做。

```powershell
$q='\\<服务器地址>\share\researchops_notifications\v11_qa'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$q\windows_notify.ps1" -QueueDirectory $q -Once
Get-Content -LiteralPath "$q\1bd84b4075268186569c741c.ack.json" -Raw
$before=(Get-Item -LiteralPath "$q\1bd84b4075268186569c741c.ack.json").LastWriteTimeUtc
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$q\windows_notify.ps1" -QueueDirectory $q -Once
$before; (Get-Item -LiteralPath "$q\1bd84b4075268186569c741c.ack.json").LastWriteTimeUtc
```

`DISPLAY_REQUESTED` 只说明 Windows 接受显示请求，本次不要求再次人工确认声音或弹窗。异常退出和网络恢复仍待专用事件实测。

新版客户端默认每 15 秒轮询，网络异常时退避到最多 300 秒；同一路径仅运行一个实例。通知图标在每条处理后释放，已完成 ID 缓存上限 10000，不调用大模型或写持续日志。服务器以回执、归档和保留期限清理队列。实际 Windows CPU/内存尚未测量。可在客户端运行时另开 PowerShell，隔 5–10 分钟两次执行并比较同一 PID：

```powershell
Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -like '*windows_notify.ps1*' } | Select-Object ProcessId,WorkingSetSize,UserModeTime,KernelModeTime,CommandLine
```

未经用户批准，不设置开机自启动、计划任务或服务。

## 2026-12-04｜单实例恢复与断网续跑专项 QA（待 Windows 实测）

上次事件 `f9cc8f1c355afa6d2b560ef1` **没有 ACK**。P2 的 stderr 明确显示同队列 Mutex 已被占用，故 P2 主动拒绝启动；失败当时的持锁进程尚未识别，后来的空进程列表无法回推当时状态。原测试将 P1 终止、P2 重启和断网合在一起，且没有独立队列与显式锁探针，不能据此认定网络异常是原因。现保留原事件供审计，不用它重复证明恢复。

新的隔离队列只用于本次 QA：`\\192.168.191.243\share\researchops_notifications\v11_qa\qa_mutex_20261204_7f4e`，事件 `77648ee1722ba332776e9f56`。服务器将事件预置为 `.pending`。测试脚本已修正启动竞态：先在联网状态启动 P1，必须等到客户端成功启动横幅，并验证 P1 确实持有目标 Mutex，才会终止 P1；随后验证进程退出且 Mutex 可重新获取。P2 在断网期间启动时也必须先出现成功启动横幅，之后才开始资源采样。恢复网络后等待**同一 PID**自动生成 ACK。脚本异步捕获 stdout/stderr、真实 ExitCode、PID、参数，并在断网和联网阶段分别两次采样 CPU/内存。若任何前置条件失败，它会立即停止，不继续混测。它只会结束自己启动的 P1/P2，不停止其他进程；不修改网络设置。正式通知队列脚本未替换。

**注意：不要运行服务器 QA 共享目录里可能仍是旧版的测试脚本。** 请先在已登录 GitHub 的浏览器中打开 [PR #85 最新测试脚本](https://github.com/YuSun-WK/implicit-content-research/blob/infrastructure/windows-notify-recovery-20261203/00_management/scripts/test_windows_notify_recovery.ps1)，点击 Raw，将文件保存为 `%USERPROFILE%\Downloads\test_windows_notify_recovery.ps1`。下载需在断网测试前完成。

在已登录的 Windows 桌面 PowerShell 复制下面**一段**；按两次提示手动断网、恢复网络。若队列已经存在 ACK，脚本会拒绝复测，避免把旧回执算作新证据。请回传命令输出，包含 `MutexProbe`、P1/P2 PID 与 ExitCode、两组资源采样、`QueueAccessible`、ACK 和错误信息（可遮盖本机用户名）。

```powershell
$q='\\192.168.191.243\share\researchops_notifications\v11_qa\qa_mutex_20261204_7f4e'; $src=Join-Path $env:USERPROFILE 'Downloads\test_windows_notify_recovery.ps1'; $t=Join-Path $env:TEMP 'researchops_notify_recovery_qa.ps1'; if(-not(Test-Path -LiteralPath $src)){throw '请先从 PR #85 下载最新 test_windows_notify_recovery.ps1 到 Downloads'}; Copy-Item -LiteralPath $src -Destination $t -Force; powershell.exe -NoProfile -ExecutionPolicy Bypass -File $t -QueueDirectory $q -EventId '77648ee1722ba332776e9f56'; $LASTEXITCODE
```

本次短时资源采样可判断当时是否明显占用 CPU/内存，不能证明长期无内存泄漏。首次弹窗、声音、人工确认、普通离线补发和 ACK 去重已经通过，不重复测试。未获批准前不配置开机自启动。
