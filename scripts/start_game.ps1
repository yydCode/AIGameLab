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
    throw "Godot was not found. Install Godot 4.5+ or set GODOT_BIN to the executable path."
}

& $godotCommand --path $gamePath
