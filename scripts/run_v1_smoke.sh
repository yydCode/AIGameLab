#!/usr/bin/env bash
set -euo pipefail

GODOT_BIN="${GODOT_BIN:-godot}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_DIR"
"$SCRIPT_DIR/run_m0_smoke.sh"

world_session_output="$($GODOT_BIN --headless --path . --script res://tests/smoke/world_session_smoke.gd 2>&1)"
printf '%s\n' "$world_session_output"

if [[ "$world_session_output" == *"SCRIPT ERROR"* || "$world_session_output" == *"ERROR:"* ]]; then
	printf 'V1 world session smoke reported a Godot error\n' >&2
	exit 1
fi

if [[ "$world_session_output" != *"V1 world session smoke passed"* ]]; then
	printf 'V1 world session smoke did not report success\n' >&2
	exit 1
fi

persistence_output="$($GODOT_BIN --headless --path . --script res://tests/smoke/v1_persistence_smoke.gd 2>&1)"
printf '%s\n' "$persistence_output"

if [[ "$persistence_output" == *"SCRIPT ERROR"* || "$persistence_output" == *"ERROR:"* ]]; then
	printf 'V1 persistence smoke reported a Godot error\n' >&2
	exit 1
fi

if [[ "$persistence_output" != *"V1 persistence smoke passed"* ]]; then
	printf 'V1 persistence smoke did not report success\n' >&2
	exit 1
fi

output="$($GODOT_BIN --headless --path . --script res://tests/smoke/world_slice_smoke.gd 2>&1)"
printf '%s\n' "$output"

if [[ "$output" == *"SCRIPT ERROR"* || "$output" == *"ERROR:"* ]]; then
	printf 'V1 world smoke reported a Godot error\n' >&2
	exit 1
fi

if [[ "$output" != *"V1 world slice smoke passed"* ]]; then
	printf 'V1 world smoke did not report success\n' >&2
	exit 1
fi
