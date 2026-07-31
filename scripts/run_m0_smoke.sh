#!/usr/bin/env bash
set -euo pipefail

GODOT_BIN="${GODOT_BIN:-godot}"

run_smoke() {
	local script_path="$1"
	local expected="$2"
	local output

	if ! output="$("$GODOT_BIN" --headless --path . --script "$script_path" 2>&1)"; then
		printf '%s\n' "$output"
		return 1
	fi
	printf '%s\n' "$output"
	if [[ "$output" == *"SCRIPT ERROR"* || "$output" == *"ERROR:"* ]]; then
		printf 'Smoke test reported a Godot error: %s\n' "$script_path" >&2
		return 1
	fi
	if [[ "$output" != *"$expected"* ]]; then
		printf 'Smoke test did not report success: %s\n' "$script_path" >&2
		return 1
	fi
}

run_smoke "res://tests/smoke/ecology_rules_smoke.gd" "M0 ecology smoke passed"
run_smoke "res://tests/smoke/farm_session_smoke.gd" "M0 farm session smoke passed"
run_smoke "res://tests/smoke/persistence_smoke.gd" "M0 persistence smoke passed"
