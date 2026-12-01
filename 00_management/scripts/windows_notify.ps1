param(
  [Parameter(Mandatory=$true)][string]$QueueDirectory,
  [switch]$Once,
  [switch]$ConfirmDisplay
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
if (-not [Environment]::UserInteractive) { throw 'Run in an interactive Windows desktop session.' }
if (-not (Test-Path -LiteralPath $QueueDirectory -PathType Container)) { throw "Queue directory is unavailable: $QueueDirectory" }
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
  Get-ChildItem -LiteralPath $QueueDirectory -Filter '*.json' -File |
    Where-Object { $_.Name -match '^[a-f0-9]{24}\.json$' } |
    Sort-Object Name | ForEach-Object {
      $eventFile = $_
      $eventId = $eventFile.BaseName
      $ackPath = Join-Path $QueueDirectory ($eventId + '.ack.json')
      if (Test-Path -LiteralPath $ackPath) { return }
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
      } catch {
        Write-Warning "Event $eventId remains queued: $($_.Exception.Message)"
      } finally {
        if ($notification) { $notification.Visible = $false; $notification.Dispose() }
      }
    }
}
do {
  Process-ResearchOpsEvents
  if (-not $Once) { Start-Sleep -Seconds 15 }
} while (-not $Once)
