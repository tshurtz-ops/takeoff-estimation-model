$taskRoot=Split-Path -Parent $PSScriptRoot
$taskManifest=Join-Path $taskRoot 'logs\processes.json'
if(-not(Test-Path -LiteralPath $taskManifest)){Write-Host 'No background launcher process record.';exit}
$taskEntries=Get-Content -Raw -LiteralPath $taskManifest | ConvertFrom-Json
foreach($taskEntry in $taskEntries){
    $taskProcess=Get-Process -Id $taskEntry.Id -ErrorAction SilentlyContinue
    if($taskProcess -and $taskProcess.ProcessName -in @('node','python') -and $taskProcess.StartTime.ToUniversalTime().Ticks -eq ([datetime]$taskEntry.StartedAt).ToUniversalTime().Ticks){
        # Windows virtual-environment Python uses a redirector process. Stop its
        # complete, verified launcher-owned tree so the Uvicorn child also exits.
        & taskkill.exe /PID $taskProcess.Id /T /F | Out-Null
        Write-Host "Stopped Tiger service $($taskEntry.Id)."
    }
}
