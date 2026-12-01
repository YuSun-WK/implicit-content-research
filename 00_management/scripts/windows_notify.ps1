param(
  [Parameter(Mandatory=$true)][string]$QueueDirectory,
  [switch]$Once
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
function Process-ResearchOpsEvents {
  Get-ChildItem -LiteralPath $QueueDirectory -Filter '*.json' -File | Where-Object { $_.Name -notlike '*.ack.json' } | ForEach-Object {
    $eventFile = $_
    $ackPath = Join-Path $QueueDirectory ($eventFile.BaseName + '.ack.json')
    if (Test-Path -LiteralPath $ackPath) { return }
    try {
      $event = Get-Content -LiteralPath $eventFile.FullName -Raw | ConvertFrom-Json
      [System.Media.SystemSounds]::Exclamation.Play()
      $notification = New-Object System.Windows.Forms.NotifyIcon
      $notification.Icon = [System.Drawing.SystemIcons]::Information
      $notification.Visible = $true
      $notification.BalloonTipTitle = 'ResearchOps run completed'
      $notification.BalloonTipText = "Run $($event.run_id): $($event.state)"
      $notification.ShowBalloonTip(10000)
      Start-Sleep -Seconds 2
      $notification.Dispose()
      @{event_id=$event.event_id; received_at=(Get-Date).ToUniversalTime().ToString('o'); channel='windows'; status='DISPLAYED'} | ConvertTo-Json | Set-Content -LiteralPath $ackPath -Encoding UTF8
    } catch {
      Write-Warning "Could not deliver $($eventFile.Name): $($_.Exception.Message)"
    }
  }
}
do {
  Process-ResearchOpsEvents
  if (-not $Once) { Start-Sleep -Seconds 15 }
} while (-not $Once)
