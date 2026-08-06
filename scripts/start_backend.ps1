$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $repoRoot ".venv\Scripts\python.exe"
$backendPath = Join-Path $repoRoot "backend"

if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw "Python environment not found. Run .\scripts\setup.ps1 first."
}

Push-Location $backendPath
try {
    & $pythonPath -X utf8 -m uvicorn main:app --host 127.0.0.1 --port 8001
}
finally {
    Pop-Location
}
