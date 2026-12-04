param(
  [Parameter(Mandatory=$true)][string]$QueueDirectory,
  [Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{24}$')][string]$EventId
)
$ErrorActionPreference = 'Stop'
$client = Join-Path $QueueDirectory 'windows_notify.ps1'
$event = Join-Path $QueueDirectory ($EventId + '.json')
$staged = Join-Path $QueueDirectory ($EventId + '.pending')
$ack = Join-Path $QueueDirectory ($EventId + '.ack.json')
$p1 = $null
$p2 = $null
$passed = $false

Add-Type -TypeDefinition @'
using System;
using System.Collections.Concurrent;
using System.Diagnostics;

public sealed class ResearchOpsStreamCapture {
  public readonly ConcurrentQueue<string> Stdout = new ConcurrentQueue<string>();
  public readonly ConcurrentQueue<string> Stderr = new ConcurrentQueue<string>();
  public DataReceivedEventHandler OutputHandler { get { return HandleOutput; } }
  public DataReceivedEventHandler ErrorHandler { get { return HandleError; } }
  private void HandleOutput(object sender, DataReceivedEventArgs e) {
    if (e.Data != null) Stdout.Enqueue(e.Data);
  }
  private void HandleError(object sender, DataReceivedEventArgs e) {
    if (e.Data != null) Stderr.Enqueue(e.Data);
  }
}
'@

function Show-Client([System.Diagnostics.Process]$Process, [string]$Label) {
  if (-not $Process) { return }
  $Process.Refresh()
  $exited = $Process.HasExited
  if ($exited) { $Process.WaitForExit() }
  $started = $Process.StartTime.ToUniversalTime().ToString('o')
  $exitText = if ($exited) { [string]$Process.ExitCode } else { 'RUNNING' }
  [Console]::WriteLine($Label + ' PID=' + $Process.Id + ' Started=' + $started + ' Exited=' + $exited + ' ExitCode=' + $exitText)
  if ($Process.PSObject.Properties['CapturedStdout']) {
    $stdoutText = @($Process.CapturedStdout.ToArray()) -join ' | '
    [Console]::WriteLine($Label + ' stdout: ' + $stdoutText)
    $stderrText = @($Process.CapturedStderr.ToArray()) -join ' | '
    [Console]::WriteLine($Label + ' stderr: ' + $stderrText)
  }
}
function Start-Client([string]$File, [string]$Queue) {
  $start = New-Object System.Diagnostics.ProcessStartInfo
  $start.FileName = (Join-Path $PSHOME 'powershell.exe')
  $start.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $File + '" -QueueDirectory "' + $Queue + '"'
  $start.UseShellExecute = $false
  $start.RedirectStandardOutput = $true
  $start.RedirectStandardError = $true
  $process = New-Object System.Diagnostics.Process
  $process.StartInfo = $start
  $capture = New-Object ResearchOpsStreamCapture
  $process | Add-Member -MemberType NoteProperty -Name CapturedStdout -Value $capture.Stdout -Force
  $process | Add-Member -MemberType NoteProperty -Name CapturedStderr -Value $capture.Stderr -Force
  $process.add_OutputDataReceived($capture.OutputHandler)
  $process.add_ErrorDataReceived($capture.ErrorHandler)
  if (-not $process.Start()) { throw 'Client process did not start' }
  $process.BeginOutputReadLine()
  $process.BeginErrorReadLine()
  [Console]::WriteLine('Start PID=' + $process.Id + ' Arguments=' + $start.Arguments)
  return $process
}
function Wait-ClientReady([System.Diagnostics.Process]$Process, [string]$Label, [int]$TimeoutSeconds = 20) {
  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  $prefix = 'ResearchOps client started: pid=' + $Process.Id + ' mutex=Local\ResearchOpsNotify_'
  while ((Get-Date) -lt $deadline) {
    $Process.Refresh()
    $readyLine = @($Process.CapturedStdout.ToArray()) | Where-Object { $_.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase) } | Select-Object -First 1
    if ($readyLine) {
      [Console]::WriteLine($Label + ' READY: ' + $readyLine)
      return
    }
    if ($Process.HasExited) {
      Show-Client $Process ($Label + ' startup failure')
      throw ($Label + ' exited before emitting its successful startup banner (ExitCode=' + $Process.ExitCode + ')')
    }
    Start-Sleep -Milliseconds 250
  }
  Show-Client $Process ($Label + ' startup timeout')
  throw ($Label + ' did not emit the successful startup banner within ' + $TimeoutSeconds + ' seconds')
}
function Sample([System.Diagnostics.Process]$Process,[string]$Phase) {
  $Process.Refresh()
  if ($Process.HasExited) { Show-Client $Process $Phase; throw ($Phase + ' client exited') }
  $s=Get-Process -Id $Process.Id -ErrorAction Stop
  [pscustomobject]@{Phase=$Phase; PID=$Process.Id; UTC=(Get-Date).ToUniversalTime().ToString('o'); CPUSeconds=$s.CPU; WorkingSetBytes=$s.WorkingSet64; PrivateBytes=$s.PrivateMemorySize64}
}
function Check-Mutex([string]$Queue) {
  $sha=[System.Security.Cryptography.SHA256]::Create()
  try { $key=[BitConverter]::ToString($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($Queue.ToLowerInvariant()))).Replace('-','').Substring(0,24) }
  finally { $sha.Dispose() }
  $name = 'Local\ResearchOpsNotify_' + $key
  $mutex=New-Object System.Threading.Mutex($false,$name)
  $owned=$false
  try {
    try { $owned=$mutex.WaitOne(0) }
    catch [System.Threading.AbandonedMutexException] { $owned=$true }
    [Console]::WriteLine('MutexProbe Name=' + $name + ' Acquired=' + $owned)
    if (-not $owned) { throw 'Mutex is held after P1 exit; P2 will not start' }
  } finally {
    if ($owned) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
  }
}
function Assert-MutexHeld([string]$Queue) {
  $sha=[System.Security.Cryptography.SHA256]::Create()
  try { $key=[BitConverter]::ToString($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($Queue.ToLowerInvariant()))).Replace('-','').Substring(0,24) }
  finally { $sha.Dispose() }
  $name = 'Local\ResearchOpsNotify_' + $key
  $mutex=New-Object System.Threading.Mutex($false,$name)
  $owned=$false
  $abandoned=$false
  try {
    try { $owned=$mutex.WaitOne(0) }
    catch [System.Threading.AbandonedMutexException] { $owned=$true; $abandoned=$true }
    if ($owned) {
      $mutex.ReleaseMutex()
      if ($abandoned) { throw 'P1 mutex was abandoned; no live P1 process owns it' }
      throw 'P1 emitted a startup banner but does not hold the queue mutex'
    }
    [Console]::WriteLine('MutexProbe Name=' + $name + ' Acquired=False P1OwnsMutex=True')
  } finally {
    $mutex.Dispose()
  }
}
try {
  if (-not (Test-Path -LiteralPath $QueueDirectory -PathType Container)) { throw 'QA queue inaccessible before test' }
  if (-not (Test-Path -LiteralPath $client)) { throw 'QA client missing' }
  if (-not (Test-Path -LiteralPath $staged) -or (Test-Path -LiteralPath $event) -or (Test-Path -LiteralPath $ack)) { throw 'QA event is not in the expected unused staged state' }
  $clientHash=(Get-FileHash -LiteralPath $client -Algorithm SHA256).Hash
  $localClient=Join-Path $env:TEMP ('researchops_notify_'+$EventId+'.ps1')
  Copy-Item -LiteralPath $client -Destination $localClient -Force
  [Console]::WriteLine('EventId=' + $EventId + ' Queue=' + $QueueDirectory + ' ScriptSHA256=' + $clientHash + ' LocalClient=' + $localClient)
  $others=Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -like "*$QueueDirectory*" -and $_.CommandLine -like '*windows_notify*' }
  if ($others) { $others | Select-Object ProcessId,ParentProcessId,CommandLine | Format-List; throw 'Existing client uses this QA queue; no process was stopped' }
  Check-Mutex $QueueDirectory
  $p1=Start-Client $localClient $QueueDirectory
  Wait-ClientReady $p1 'P1' 20
  Assert-MutexHeld $QueueDirectory
  $p1.Kill()
  if (-not $p1.WaitForExit(10000)) { throw 'P1 failed to exit; P2 will not start' }
  Show-Client $p1 'P1'
  Check-Mutex $QueueDirectory
  Move-Item -LiteralPath $staged -Destination $event -ErrorAction Stop
  [Console]::WriteLine('Event promoted to ' + $event + '; no client is running')
  Read-Host 'Disconnect the Windows network now, then press Enter to start P2'
  if (Test-Path -LiteralPath $QueueDirectory) { throw 'Queue remains accessible; network outage was not established' }
  [Console]::WriteLine('QueueAccessibleOffline=False')
  $p2=Start-Client $localClient $QueueDirectory
  Wait-ClientReady $p2 'P2' 20
  $off1=Sample $p2 'offline-1'
  Start-Sleep -Seconds 15
  $off2=Sample $p2 'offline-2'
  $off1 | Format-List; $off2 | Format-List
  Read-Host 'Restore the network, confirm the share is reachable, then press Enter; do not restart P2'
  if (-not (Test-Path -LiteralPath $QueueDirectory)) { throw 'Queue still inaccessible after reported recovery' }
  [Console]::WriteLine('QueueAccessibleOnline=True')
  $on1=Sample $p2 'online-1'
  $deadline=(Get-Date).AddSeconds(330)
  while ((Get-Date) -lt $deadline) {
    $p2.Refresh()
    if ($p2.HasExited) { Show-Client $p2 'P2'; throw 'P2 exited before ACK' }
    if (Test-Path -LiteralPath $ack) { break }
    Start-Sleep -Seconds 5
  }
  if (-not (Test-Path -LiteralPath $ack)) { throw 'ACK missing after recovery window' }
  $receipt=Get-Content -LiteralPath $ack -Raw | ConvertFrom-Json
  if ($receipt.event_id -ne $EventId -or $receipt.channel -ne 'windows' -or $receipt.status -notin @('DISPLAY_REQUESTED','USER_CONFIRMED')) { throw 'ACK content mismatch' }
  Start-Sleep -Seconds 15
  $on2=Sample $p2 'online-2'
  $on1 | Format-List; $on2 | Format-List
  $offPct=100*($off2.CPUSeconds-$off1.CPUSeconds)/(([datetime]$off2.UTC)-([datetime]$off1.UTC)).TotalSeconds/[Environment]::ProcessorCount
  $onPct=100*($on2.CPUSeconds-$on1.CPUSeconds)/(([datetime]$on2.UTC)-([datetime]$on1.UTC)).TotalSeconds/[Environment]::ProcessorCount
  $offRounded = [Math]::Round($offPct, 3)
  $onRounded = [Math]::Round($onPct, 3)
  [Console]::WriteLine('AverageCPUPercent Offline=' + $offRounded + ' Online=' + $onRounded)
  $ackText = $receipt | ConvertTo-Json -Compress
  [Console]::WriteLine('ACK=' + $ackText)
  $passed=$true
} catch {
  [Console]::Error.WriteLine('QA FAILED: ' + $_.Exception.ToString())
  if ($p2) { Show-Client $p2 'P2 failure' }
} finally {
  foreach ($proc in @($p1,$p2)) {
    if ($proc) {
      $proc.Refresh()
      if (-not $proc.HasExited) { $proc.Kill(); $proc.WaitForExit(10000) | Out-Null }
      Show-Client $proc 'Final'; $proc.Dispose()
    }
  }
  if ($localClient -and (Test-Path -LiteralPath $localClient)) { Remove-Item -LiteralPath $localClient -Force }
}
if ($passed) { [Console]::WriteLine('QA PASS: mutex recovery, same-PID network recovery, ACK and short resource samples'); exit 0 }
exit 1
