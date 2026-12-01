param([switch]$NoBrowser,[switch]$Background,[switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $taskRoot
$taskLogDir = Join-Path $taskRoot 'logs'
New-Item -ItemType Directory -Path $taskLogDir -Force | Out-Null
$taskStarted = @()

function Find-Python {
    $taskCandidates = @()
    $taskPy = Get-Command py -ErrorAction SilentlyContinue
    if ($taskPy) {
        try {
            $taskResolved = & $taskPy.Source -3 -c 'import sys; print(sys.executable)' 2>$null
            if ($LASTEXITCODE -eq 0) { $taskCandidates += $taskResolved }
        } catch {}
    }
    $taskCandidates += (Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe')
    $taskPythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($taskPythonCommand) { $taskCandidates += $taskPythonCommand.Source }
    foreach ($taskCandidate in $taskCandidates) {
        if (Test-Path -LiteralPath $taskCandidate) {
            try {
                & $taskCandidate -c 'import sys; assert sys.version_info >= (3,11)' 2>$null
                if ($LASTEXITCODE -eq 0) { return $taskCandidate }
            } catch {}
        }
    }
    throw 'Python 3.11+ was not found. Install Python from python.org with Add Python to PATH enabled, then run start.bat again.'
}

function Test-TigerBackend {
    try {
        $taskHealth = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 2
        return $taskHealth.app -eq 'Tiger Construction'
    } catch { return $false }
}

function Wait-TigerService($taskUrl,$taskProcess,$taskErrorLog) {
    for ($taskAttempt=0; $taskAttempt -lt 60; $taskAttempt++) {
        if ($taskProcess.HasExited) {
            if (Test-Path -LiteralPath $taskErrorLog) { Get-Content -LiteralPath $taskErrorLog -Tail 25 | Write-Host }
            throw "Service exited. See $taskErrorLog"
        }
        try {
            $taskResponse=Invoke-WebRequest -UseBasicParsing -Uri $taskUrl -TimeoutSec 1
            if ($taskResponse.StatusCode -eq 200) { return }
        } catch {}
        Start-Sleep -Milliseconds 250
    }
    throw "Service did not become ready: $taskUrl. See $taskErrorLog"
}

try {
    Write-Host ''
    Write-Host 'TIGER CONSTRUCTION | AI Takeoff & Estimating' -ForegroundColor Yellow
    Write-Host 'Checking Python, Node and local dependencies...'
    $taskPython = Find-Python
    $taskNodeCommand = Get-Command node -ErrorAction SilentlyContinue
    if (-not $taskNodeCommand) { throw 'Node.js 20.19+ is required. Install the LTS release from nodejs.org, then run start.bat again.' }
    $taskNode=$taskNodeCommand.Source
    & $taskNode -e 'if(Number(process.versions.node.split(".")[0])<20)process.exit(1)'
    if ($LASTEXITCODE -ne 0) { throw 'Node.js 20.19+ is required.' }
    $taskVenv=Join-Path $taskRoot 'backend\.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $taskVenv)) {
        & $taskPython -m venv (Join-Path $taskRoot 'backend\.venv')
        if ($LASTEXITCODE -ne 0 -and -not (Test-Path -LiteralPath $taskVenv)) { throw 'Could not create Python virtual environment.' }
    }
    & $taskVenv -c 'import fastapi,uvicorn,pydantic,pymupdf,PIL,openai,openpyxl,pytest,httpx,multipart,dotenv' 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'Installing backend dependencies (internet required for first setup)...'
        & $taskVenv -m pip --version 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) {
            & $taskVenv -m pip install -r (Join-Path $taskRoot 'backend\requirements.lock.txt')
        } else {
            & $taskPython -m pip --python $taskVenv install -r (Join-Path $taskRoot 'backend\requirements.lock.txt')
        }
        if ($LASTEXITCODE -ne 0) { throw 'Backend installation failed. Check internet access and the Python pip installation.' }
    }
    $taskPnpm=Get-Command pnpm -ErrorAction SilentlyContinue
    $taskNpm=Get-Command npm -ErrorAction SilentlyContinue
    $taskManager=if($taskPnpm){$taskPnpm.Source}elseif($taskNpm){$taskNpm.Source}else{$null}
    $taskFrontend=Join-Path $taskRoot 'frontend'
    Push-Location -LiteralPath $taskFrontend
    try {
        if (-not (Test-Path -LiteralPath 'node_modules\vite\bin\vite.js')) {
            if (-not $taskManager) { throw 'Install Node.js with npm, or install pnpm, to set up the frontend.' }
            Write-Host 'Installing frontend dependencies (internet required for first setup)...'
            if ($taskPnpm) { & $taskManager install --frozen-lockfile } else { & $taskManager install }
            if ($LASTEXITCODE -ne 0) { throw 'Frontend installation failed.' }
        }
        $taskIndex=Join-Path $taskFrontend 'dist\index.html'
        $taskBuildNeeded= -not (Test-Path -LiteralPath $taskIndex)
        if (-not $taskBuildNeeded) {
            $taskBuildTime=(Get-Item -LiteralPath $taskIndex).LastWriteTimeUtc
            $taskBuildNeeded=@(Get-ChildItem -LiteralPath 'src' -Recurse -File | Where-Object {$_.LastWriteTimeUtc -gt $taskBuildTime}).Count -gt 0
        }
        if ($taskBuildNeeded) {
            Write-Host 'Building frontend for the offline demonstration...'
            & $taskNode 'node_modules\typescript\bin\tsc' --noEmit
            if ($LASTEXITCODE -ne 0) { throw 'TypeScript check failed.' }
            & $taskNode 'node_modules\vite\bin\vite.js' build
            if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
        }
    } finally { Pop-Location }
    if ($CheckOnly) { Write-Host 'Startup checks passed. Dependencies and frontend build are ready.' -ForegroundColor Green; exit 0 }
    if (Test-TigerBackend) { Write-Host 'Using the Tiger Construction backend already running on port 8000.' }
    else {
        $taskBackend=Start-Process -FilePath $taskVenv -ArgumentList @('-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000') -WorkingDirectory (Join-Path $taskRoot 'backend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $taskLogDir 'backend.out.log') -RedirectStandardError (Join-Path $taskLogDir 'backend.err.log')
        $taskStarted += $taskBackend
        Wait-TigerService 'http://127.0.0.1:8000/api/health' $taskBackend (Join-Path $taskLogDir 'backend.err.log')
    }
    try { $taskFrontResponse=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:5173' -TimeoutSec 2 } catch { $taskFrontResponse=$null }
    if ($taskFrontResponse -and $taskFrontResponse.Content -match 'Tiger Construction') { Write-Host 'Using the Tiger Construction frontend already running on port 5173.' }
    else {
        # Direct Node entry avoids shell wrappers and keeps process cleanup reliable.
        $taskViteScript=Join-Path $taskFrontend 'node_modules\vite\bin\vite.js'
        $taskFront=Start-Process -FilePath $taskNode -ArgumentList @(('"'+$taskViteScript+'"'),'preview','--host','127.0.0.1','--port','5173','--strictPort') -WorkingDirectory $taskFrontend -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $taskLogDir 'frontend.out.log') -RedirectStandardError (Join-Path $taskLogDir 'frontend.err.log')
        $taskStarted += $taskFront
        Wait-TigerService 'http://127.0.0.1:5173' $taskFront (Join-Path $taskLogDir 'frontend.err.log')
    }
    Write-Host ''
    Write-Host 'READY: http://localhost:5173 (or http://127.0.0.1:5173)' -ForegroundColor Green
    Write-Host 'Backend: http://localhost:8000/api/health'
    Write-Host 'Click Explore Example Takeoff. The example works without internet.'
    Write-Host "Service logs: $taskLogDir"
    if (-not $NoBrowser) { Start-Process 'http://localhost:5173' }
    if ($Background) {
        if ($taskStarted.Count -gt 0) {
            $taskManifest=Join-Path $taskLogDir 'processes.json'
            $taskRecords=@()
            if(Test-Path -LiteralPath $taskManifest){
                foreach($taskEntry in (Get-Content -Raw -LiteralPath $taskManifest | ConvertFrom-Json)){
                    $taskOldProcess=Get-Process -Id $taskEntry.Id -ErrorAction SilentlyContinue
                    if($taskOldProcess -and $taskOldProcess.StartTime.ToUniversalTime().Ticks -eq ([datetime]$taskEntry.StartedAt).ToUniversalTime().Ticks){$taskRecords += $taskEntry}
                }
            }
            $taskRecords += @($taskStarted | Select-Object Id,@{Name='StartedAt';Expression={$_.StartTime.ToUniversalTime().ToString('o')}})
            $taskRecords | ConvertTo-Json | Set-Content -LiteralPath $taskManifest
        }
        Write-Host 'Running in background. Use scripts/stop.ps1 to stop processes started by this launcher.'
    } else {
        Write-Host 'Keep this window open. Press Enter to stop the services started here.'
        Read-Host | Out-Null
        foreach($taskProcess in $taskStarted){if(-not $taskProcess.HasExited){& taskkill.exe /PID $taskProcess.Id /T /F | Out-Null}}
    }
} catch {
    foreach($taskProcess in $taskStarted){if(-not $taskProcess.HasExited){& taskkill.exe /PID $taskProcess.Id /T /F 2>$null | Out-Null}}
    Write-Host ('ERROR: '+$_.Exception.Message) -ForegroundColor Red
    exit 1
}
