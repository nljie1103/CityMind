# ASCII-only Windows PowerShell diagnostic runner. This does not modify the environment.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $root
$folderName = ([string][char]0x6DF1) + ([string][char]0x5EA6) + ([string][char]0x5B66) + ([string][char]0x4E60)
$python = Join-Path $env:USERPROFILE ('Desktop\niit\' + $folderName + '\.venv\Scripts\python.exe')
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
  Write-Host ('[ERROR] Notebook Python not found: ' + $python)
  exit 1
}
Write-Host ('Using verified notebook path: ' + $python)
& $python -u (Join-Path $root 'Check_Qwen_AI.py')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
