# CityMind v1.2 Windows launcher. ASCII-only for Windows PowerShell 5.1.
# No python_path.txt is required on the target machine.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$logPath = Join-Path $root 'citymind-startup.log'
$transcriptOn = $false
try {
    Set-Location -LiteralPath $root
    try {
        Start-Transcript -Path $logPath -Force | Out-Null
        $transcriptOn = $true
    } catch {
        Write-Host '[WARN] Could not create startup log; console output is still available.'
    }
    Write-Host '========================================================'
    Write-Host '        CITYMIND PROJECT 9 - LAUNCHER v1.2'
    Write-Host '========================================================'
    Write-Host 'Web UI: http://127.0.0.1:8765'
    Write-Host ('Project: ' + $root)
    foreach ($f in @('run.py','app.py','model_engine.py','requirements-web.txt','web\index.html','data')) {
        if (-not (Test-Path -LiteralPath (Join-Path $root $f))) {
            throw ('Incomplete project. Missing: ' + $f)
        }
    }

    # Build the user's known-good Notebook venv without literal non-ASCII.
    $folderName = ([string][char]0x6DF1) + ([string][char]0x5EA6) + ([string][char]0x5B66) + ([string][char]0x4E60)
    $notebookPy = Join-Path $env:USERPROFILE ('Desktop\niit\' + $folderName + '\.venv\Scripts\python.exe')
    $candidates = New-Object 'System.Collections.ArrayList'
    [void]$candidates.Add([pscustomobject]@{Source='Known working Notebook environment';Path=$notebookPy;Args=@()})

    $cfgPath = Join-Path $root 'python_path.txt'
    if (Test-Path -LiteralPath $cfgPath -PathType Leaf) {
        try {
            # ReadAllText removes UTF-8 BOM reliably (unlike cmd.exe set /p).
            $configured = [System.IO.File]::ReadAllText($cfgPath, [System.Text.Encoding]::UTF8)
            $configured = ($configured -split "`r?`n")[0]
            $configured = $configured.Trim().TrimStart([char]0xFEFF).Trim().Trim([char]0x22).Trim()
            if ($configured) {
                [void]$candidates.Add([pscustomobject]@{Source='python_path.txt';Path=$configured;Args=@()})
            }
        } catch { Write-Host ('[WARN] Unable to read python_path.txt: ' + $_.Exception.Message) }
    }
    if ($env:CITYMIND_PYTHON) {
        [void]$candidates.Add([pscustomobject]@{Source='CITYMIND_PYTHON';Path=$env:CITYMIND_PYTHON;Args=@()})
    }
    $localPy = Join-Path $root '.venv\Scripts\python.exe'
    [void]$candidates.Add([pscustomobject]@{Source='Project local venv';Path=$localPy;Args=@()})
    $pathPython = Get-Command 'python.exe' -ErrorAction SilentlyContinue
    if ($pathPython) {
        [void]$candidates.Add([pscustomobject]@{Source='PATH python';Path=$pathPython.Source;Args=@()})
    }
    $pyLauncher = Get-Command 'py.exe' -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        [void]$candidates.Add([pscustomobject]@{Source='Python launcher';Path=$pyLauncher.Source;Args=@('-3')})
    }

    Write-Host ''
    Write-Host '[1/4] Finding Python with installed torch AND transformers...'
    $selected = $null
    $testedPaths = @{}
    foreach ($entry in $candidates) {
        $key = $entry.Path + '|' + ($entry.Args -join ' ')
        if ($testedPaths.ContainsKey($key)) { continue }
        $testedPaths[$key] = $true
        if (-not (Test-Path -LiteralPath $entry.Path -PathType Leaf)) {
            Write-Host ('[SKIP] Not found: ' + $entry.Path)
            continue
        }
        Write-Host ('[TRY] ' + $entry.Source + ': ' + $entry.Path)
        try {
            $candidateArgs = @($entry.Args)
            $candidatePython = $entry.Path
            & $candidatePython @candidateArgs -c 'import sys, torch, transformers; print("[OK]", sys.executable, "torch", torch.__version__, "transformers", transformers.__version__)'
            if ($LASTEXITCODE -eq 0) {
                $selected = $entry
                break
            }
        } catch {
            Write-Host ('[SKIP] Candidate failed: ' + $_.Exception.Message)
        }
        Write-Host '[SKIP] Missing or broken Qwen dependencies in this Python.'
    }
    if ($null -eq $selected) {
        throw 'No working Qwen Python environment found. Please check that the Notebook virtual environment still exists.'
    }
    $python = $selected.Path
    $pythonArgs = @($selected.Args)
    Write-Host ('[SELECTED] ' + $python)
    Write-Host ('[SOURCE] ' + $selected.Source)

    Write-Host ''
    Write-Host '[2/4] Checking web dependencies...'
    & $python @pythonArgs -c 'import fastapi, uvicorn; print("[OK] fastapi", fastapi.__version__, "uvicorn", uvicorn.__version__)'
    if ($LASTEXITCODE -ne 0) {
        Write-Host '[INFO] Installing FastAPI and Uvicorn from OFFICIAL PyPI into SELECTED environment...'
        & $python @pythonArgs -m pip install --index-url 'https://pypi.org/simple' -r (Join-Path $root 'requirements-web.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Web dependency installation failed; check network / pip output above.' }
        & $python @pythonArgs -c 'import fastapi, uvicorn; print("[OK] fastapi + uvicorn")'
        if ($LASTEXITCODE -ne 0) { throw 'Web dependencies still cannot be imported.' }
    }

    Write-Host ''
    Write-Host '[3/4] Checking backend and port...'
    & $python @pythonArgs -c 'from app import app; print("[OK] CityMind backend imported")'
    if ($LASTEXITCODE -ne 0) { throw 'Backend import failed. See Python error above.' }
    $client = New-Object System.Net.Sockets.TcpClient
    $portUsed = $false
    try {
        $client.Connect('127.0.0.1', 8765)
        $portUsed = $true
    } catch {
        $portUsed = $false
    } finally {
        $client.Dispose()
    }
    if ($portUsed) {
        throw 'Port 8765 is already in use. Close the OLD CityMind terminal (Ctrl+C), then try again.'
    }

    Write-Host ''
    Write-Host '[4/4] Starting CityMind using your Notebook Python...'
    Write-Host ('Python: ' + $python)
    Write-Host 'Open: http://127.0.0.1:8765'
    Write-Host 'Keep this window open; press Ctrl+C to stop.'
    Write-Host '--------------------------------------------------------'
    & $python @pythonArgs -u (Join-Path $root 'run.py')
    if ($LASTEXITCODE -ne 0) { throw ('CityMind server exited with code ' + $LASTEXITCODE) }
    exit 0
} catch {
    Write-Host ''
    Write-Host ('[ERROR] ' + $_.Exception.Message) -ForegroundColor Red
    Write-Host ('[HELP] Startup log: ' + $logPath)
    exit 1
} finally {
    if ($transcriptOn) { try { Stop-Transcript | Out-Null } catch { } }
}
