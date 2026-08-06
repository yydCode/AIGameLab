$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$venvPath = Join-Path $repoRoot ".venv"
$pythonPath = Join-Path $venvPath "Scripts\python.exe"
$envExample = Join-Path $repoRoot "backend\.env.example"
$envFile = Join-Path $repoRoot "backend\.env"

if (-not (Test-Path -LiteralPath $pythonPath)) {
    py -3 -m venv $venvPath
}

& $pythonPath -m pip install --upgrade pip
& $pythonPath -m pip install -r (Join-Path $repoRoot "backend\requirements.txt")

if (-not (Test-Path -LiteralPath $envFile)) {
    Copy-Item -LiteralPath $envExample -Destination $envFile
    Write-Host "Created backend/.env. Add your model API configuration before starting."
}

Write-Host "Setup complete."
