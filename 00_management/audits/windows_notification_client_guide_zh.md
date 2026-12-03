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

## 最后一次合并测试（网络/异常退出/资源，待用户执行）

专用事件 `0067e985234fe8a324461612` 已在同一 QA 队列排队。以下整段只结束自身启动的两个测试进程；先从共享复制客户端，因此断网后仍能启动。按提示手动断开、恢复网络，不修改 Windows 网络配置。完成后回传 ACK、两次资源值和是否重复通知。

```powershell
$q='\\<服务器地址>\share\researchops_notifications\v11_qa'
$local=Join-Path $env:TEMP 'researchops_notify_v11.ps1'
Copy-Item -LiteralPath "$q\windows_notify.ps1" -Destination $local -Force
Read-Host '请先断开 Windows 网络，再按 Enter'
$arguments='-NoProfile -ExecutionPolicy Bypass -File "'+$local+'" -QueueDirectory "'+$q+'"'
$p1=Start-Process powershell.exe -ArgumentList $arguments -PassThru
Start-Sleep -Seconds 5
Stop-Process -Id $p1.Id -Force
$p2=Start-Process powershell.exe -ArgumentList $arguments -PassThru
try {
  Read-Host '请恢复网络，确认共享可访问后按 Enter'
  $before=Get-Process -Id $p2.Id | Select-Object Id,CPU,WorkingSet64
  Start-Sleep -Seconds 120
  $after=Get-Process -Id $p2.Id | Select-Object Id,CPU,WorkingSet64
  $before; $after
  Get-Content -LiteralPath "$q\0067e985234fe8a324461612.ack.json" -Raw
} finally {
  Stop-Process -Id $p2.Id -Force -ErrorAction SilentlyContinue
}
```

该事件日常有效回执是 `DISPLAY_REQUESTED`，无需人工重复确认弹窗或声音。若 ACK 缺失，保留原始队列与客户端窗口错误信息，不标记通过。
