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

## 2026-12-04｜一次诊断网络与异常恢复（待 Windows 实测）

事件 `0067e985234fe8a324461612` 的服务器事件与 `DISPLAY_REQUESTED` ACK 已核对，时间为 `2026-12-03T11:58:52.8597957Z`。联网后手动 `-Once` 成功只能证明积压通知可处理；此前持续运行子进程 ExitCode=1 的根因仍未知。原命令在结束第一个进程后立即启动第二个进程，存在单实例 Mutex 尚未释放的可能，但没有 stderr 证据，不能定论。

新事件 `f9cc8f1c355afa6d2b560ef1` 已在原 QA 队列排队。新脚本将初始化错误写入 stderr；正式队列脚本暂未更换。请在**已登录的 Windows 桌面 PowerShell** 一次复制下面整段。网络由您手动断开及恢复，命令只停止自己启动的两个进程，不改网络设置。过程可能等候最多约 6 分钟以覆盖 300 秒退避；若第二客户端提前退出，会立即显示错误，不空等。输出中的命令行可能包含本机 TEMP 路径，回传前可遮盖用户名；不含账号密码。

```powershell
$q='\\192.168.191.243\share\researchops_notifications\v11_qa'
$id='f9cc8f1c355afa6d2b560ef1'
$local=Join-Path $env:TEMP 'researchops_notify_recovery_qa.ps1'
Copy-Item -LiteralPath (Join-Path $q 'windows_notify.ps1') -Destination $local -Force
$sha=(Get-FileHash -LiteralPath $local -Algorithm SHA256).Hash
$stamp=Get-Date -Format 'yyyyMMdd_HHmmss'
$out1=Join-Path $env:TEMP "researchops_qa_${stamp}_p1.out"
$err1=Join-Path $env:TEMP "researchops_qa_${stamp}_p1.err"
$out2=Join-Path $env:TEMP "researchops_qa_${stamp}_p2.out"
$err2=Join-Path $env:TEMP "researchops_qa_${stamp}_p2.err"
$argv=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$local+'"'),'-QueueDirectory',('"'+$q+'"'))
Write-Host "ScriptSHA256=$sha Args=$($argv -join ' ')"
Read-Host '请手动断开 Windows 网络，然后按 Enter'
$p1=Start-Process powershell.exe -ArgumentList $argv -PassThru -RedirectStandardOutput $out1 -RedirectStandardError $err1
Write-Host "P1 PID=$($p1.Id) Start=$($p1.StartTime)"
Start-Sleep -Seconds 5
Stop-Process -Id $p1.Id -Force -ErrorAction SilentlyContinue
if (-not $p1.WaitForExit(10000)) { throw 'P1 did not exit; P2 was not started' }
Write-Host "P1 Exit=$($p1.ExitCode)"
$p2=Start-Process powershell.exe -ArgumentList $argv -PassThru -RedirectStandardOutput $out2 -RedirectStandardError $err2
Write-Host "P2 PID=$($p2.Id) Start=$($p2.StartTime)"
try {
  Start-Sleep -Seconds 15
  $p2.Refresh()
  if ($p2.HasExited) { Write-Host "P2 early exit=$($p2.ExitCode)" }
  else {
    $a=Get-Process -Id $p2.Id
    $t1=Get-Date
    Start-Sleep -Seconds 15
    $p2.Refresh()
    if ($p2.HasExited) { Write-Host "P2 exit during offline sampling=$($p2.ExitCode)" }
    else {
      $b=Get-Process -Id $p2.Id
      $t2=Get-Date
      $avg=(($b.CPU-$a.CPU)/($t2-$t1).TotalSeconds/[Environment]::ProcessorCount)*100
      Write-Host "OfflineSamples PID=$($p2.Id) Seconds=$([Math]::Round(($t2-$t1).TotalSeconds,1)) CPU1=$($a.CPU) CPU2=$($b.CPU) AvgCPUPercent=$([Math]::Round($avg,3)) WorkingSet1=$($a.WorkingSet64) WorkingSet2=$($b.WorkingSet64) Private1=$($a.PrivateMemorySize64) Private2=$($b.PrivateMemorySize64)"
    }
  }
  Read-Host '请手动恢复网络，确认共享可访问后按 Enter'
  Write-Host "QueueAccessible=$(Test-Path -LiteralPath $q)"
  $ack=Join-Path $q ($id+'.ack.json')
  $deadline=(Get-Date).AddSeconds(330)
  while ((Get-Date) -lt $deadline) {
    $p2.Refresh()
    if ($p2.HasExited) { Write-Host "P2 exit=$($p2.ExitCode)"; break }
    if (Test-Path -LiteralPath $ack) { Write-Host 'ACK found'; Get-Content -LiteralPath $ack -Raw; break }
    Start-Sleep -Seconds 5
  }
  if (-not (Test-Path -LiteralPath $ack)) { Write-Host 'ACK missing after recovery window' }
  if (-not $p2.HasExited) { $c=Get-Process -Id $p2.Id; Write-Host "OnlineSample PID=$($p2.Id) CPU=$($c.CPU) WorkingSet=$($c.WorkingSet64) Private=$($c.PrivateMemorySize64)" }
} finally {
  $p2.Refresh()
  if (-not $p2.HasExited) { Stop-Process -Id $p2.Id -Force -ErrorAction SilentlyContinue; $p2.WaitForExit(10000) | Out-Null }
  Write-Host "P1 stderr:"; if (Test-Path $err1) { Get-Content $err1 }
  Write-Host "P2 stderr:"; if (Test-Path $err2) { Get-Content $err2 }
  Write-Host "P2 stdout:"; if (Test-Path $out2) { Get-Content $out2 }
  Write-Host "P2 final Exit=$($p2.ExitCode)"
  Remove-Item -LiteralPath $out1,$err1,$out2,$err2 -Force -ErrorAction SilentlyContinue
}
```

请回传这段输出中 `ScriptSHA256`、两个 PID/Exit、`P2 stderr`、`QueueAccessible`、ACK 与资源采样行。`DISPLAY_REQUESTED` 只证明显示请求，不是人工实际看见；首次弹窗与声音早已通过，无须再次确认。短时 CPU/内存采样只能评价本次资源占用，不能证明长期无内存泄漏。若新事件已有 ACK，先告知，不用重复运行；正式客户端、自启动、服务和计划任务均不改动。
