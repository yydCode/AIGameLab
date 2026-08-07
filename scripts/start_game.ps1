$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$gamePath = Join-Path $repoRoot "game"
$godotCommand = $null

if ($env:GODOT_BIN -and (Test-Path -LiteralPath $env:GODOT_BIN)) {
    $godotCommand = $env:GODOT_BIN
}
else {
    foreach ($candidate in @("godot", "godot4")) {
        $command = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($command) {
            $godotCommand = $command.Source
            break
        }
    }
}

if (-not $godotCommand) {
    throw "Godot 4.7.1 was not found. Set GODOT_BIN to E:\\Code\\gameCode\\Godot_v4.7.1-stable_win64.exe."
}

$godotVersion = (& $godotCommand --version 2>$null | Select-Object -First 1).Trim()
if (-not $godotVersion.StartsWith("4.7.1")) {
    throw "This project requires Godot 4.7.1, but the selected editor reported '$godotVersion'. Set GODOT_BIN to the Godot 4.7.1 executable."
}

& $godotCommand --path $gamePath
