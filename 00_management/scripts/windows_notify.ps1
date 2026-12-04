param(
  [Parameter(Mandatory=$true)][string]$QueueDirectory,
  [switch]$Once,
  [switch]$ConfirmDisplay
)
$ErrorActionPreference = 'Stop'
$singleInstance = $null
$acquired = $false
$mutexName = $null
try {
  Add-Type -AssemblyName System.Windows.Forms
  if (-not [Environment]::UserInteractive) { throw 'Run in an interactive Windows desktop session.' }
  $sha = [System.Security.Cryptography.SHA256]::Create()
  try { $queueKey = [BitConverter]::ToString($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($QueueDirectory.ToLowerInvariant()))).Replace('-', '').Substring(0, 24) }
  finally { $sha.Dispose() }
  $mutexName = "Local\ResearchOpsNotify_$queueKey"
  $singleInstance = New-Object System.Threading.Mutex($false, $mutexName)
  try { $acquired = $singleInstance.WaitOne(0) }
  catch [System.Threading.AbandonedMutexException] { $acquired = $true }
  if (-not $acquired) { throw "A ResearchOps notification client is already running for $QueueDirectory (mutex=$mutexName, contender_pid=$PID). Check the active client before restarting." }
} catch {
  [Console]::Error.WriteLine("ResearchOps startup failed: $($_.Exception.ToString())")
  if ($singleInstance) { $singleInstance.Dispose() }
  exit 1
}
[Console]::Out.WriteLine("ResearchOps client started: pid=$PID mutex=$mutexName queue=$QueueDirectory")
function Write-AtomicJson([string]$Path, [object]$Value) {
  $temporary = "$Path.$PID.tmp"
  try {
    $Value | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $temporary -Encoding UTF8
    Move-Item -LiteralPath $temporary -Destination $Path -Force
  } finally {
    if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary -Force }
  }
}
function Process-ResearchOpsEvents {
  Get-ChildItem -LiteralPath $QueueDirectory -Filter '????????????????????????.json' -File |
    Where-Object { $_.Name -match '^[a-f0-9]{24}\.json$' } |
    Sort-Object Name | ForEach-Object {
      $eventFile = $_
      $eventId = $eventFile.BaseName
      if ($script:CompletedEvents.ContainsKey($eventId)) { return }
      $ackPath = Join-Path $QueueDirectory ($eventId + '.ack.json')
      if (Test-Path -LiteralPath $ackPath) {
        try {
          $prior = Get-Content -LiteralPath $ackPath -Raw | ConvertFrom-Json
          if ($prior.event_id -eq $eventId -and $prior.channel -eq 'windows' -and $prior.status -in @('DISPLAY_REQUESTED','USER_CONFIRMED')) {
            if ($script:CompletedEvents.Count -ge 10000) { $script:CompletedEvents.Clear() }
            $script:CompletedEvents[$eventId] = $true
            return
          }
        } catch { }
      }
      $notification = $null
      try {
        $event = Get-Content -LiteralPath $eventFile.FullName -Raw | ConvertFrom-Json
        if ($event.event_id -ne $eventId -or $event.state -notin @('SUCCEEDED','FAILED','INCOMPLETE','INTERRUPTED','TIMED_OUT','UNKNOWN')) {
          throw 'Invalid event id or terminal state'
        }
        $notification = New-Object System.Windows.Forms.NotifyIcon
        $notification.Icon = [System.Drawing.SystemIcons]::Information
        $notification.Visible = $true
        $notification.BalloonTipTitle = 'ResearchOps run completed'
        $notification.BalloonTipText = "Run $($event.run_id): $($event.state)"
        [System.Media.SystemSounds]::Exclamation.Play()
        $notification.ShowBalloonTip(10000)
        Start-Sleep -Seconds 3
        $status = 'DISPLAY_REQUESTED'
        if ($ConfirmDisplay) {
          $answer = [System.Windows.Forms.MessageBox]::Show('Did you see the ResearchOps balloon and hear the sound?', 'ResearchOps QA', [System.Windows.Forms.MessageBoxButtons]::YesNo, [System.Windows.Forms.MessageBoxIcon]::Question)
          if ($answer -ne [System.Windows.Forms.DialogResult]::Yes) { throw 'User did not confirm desktop display and sound' }
          $status = 'USER_CONFIRMED'
        }
        Write-AtomicJson $ackPath @{event_id=$eventId; received_at=(Get-Date).ToUniversalTime().ToString('o'); channel='windows'; status=$status}
        if ($script:CompletedEvents.Count -ge 10000) { $script:CompletedEvents.Clear() }
        $script:CompletedEvents[$eventId] = $true
      } catch {
        if (-not $script:WarnedEvents.ContainsKey($eventId)) {
          Write-Warning "Event $eventId remains queued: $($_.Exception.Message)"
          if ($script:WarnedEvents.Count -ge 1000) { $script:WarnedEvents.Clear() }
          $script:WarnedEvents[$eventId] = $true
        }
      } finally {
        if ($notification) { $notification.Visible = $false; $notification.Dispose() }
      }
    }
}
$delay = 15
$script:WarnedEvents = @{}
$script:CompletedEvents = @{}
$queueOutageWarned = $false
try {
  do {
    try {
      if (-not (Test-Path -LiteralPath $QueueDirectory -PathType Container)) { throw 'Queue unavailable' }
      Process-ResearchOpsEvents
      $delay = 15
      $queueOutageWarned = $false
    } catch {
      if (-not $queueOutageWarned) { Write-Warning "Queue unavailable; retrying with backoff: $($_.Exception.Message)"; $queueOutageWarned = $true }
      if ($Once) { throw }
      $delay = [Math]::Min($delay * 2, 300)
    }
    if (-not $Once) { Start-Sleep -Seconds $delay }
  } while (-not $Once)
} finally {
  $singleInstance.ReleaseMutex()
  $singleInstance.Dispose()
}
