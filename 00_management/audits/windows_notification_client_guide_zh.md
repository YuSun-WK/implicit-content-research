# Windows 通知客户端操作与验收（ResearchOps V1.1）

服务器 Samba 配置中的共享名是 `share`，目录映射为服务器数据共享；TCP 445 已监听。V1.1 专用测试队列在 `share\researchops_notifications\v11_qa`，预置安全 CPU 合成事件 `37d243811506a872cac1c707`。服务器无法直接看到您的 Windows 桌面，因此目前**尚无弹窗、声音、用户确认或回执**。

## 一次性桌面验收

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
