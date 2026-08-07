"""Fail fast on restricted runtime dependencies and known release blockers."""

from __future__ import annotations

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_RUNTIME_MARKERS = (
    "hello_agents",
    "hello-agents",
    "HelloAgentsLLM",
    "SimpleAgent",
    "MemoryManager",
)
UNVERIFIED_ASSET_DIRS = (
    "game/assets/characters",
    "game/assets/audio",
    "game/assets/interiors",
    "game/assets/ui",
)
REQUIRED_ASSET_RECORDS = (
    "game/assets/open_source/kenney_roguelike_characters/LICENSE.txt",
    "game/assets/open_source/kenney_roguelike_characters/README.md",
    "game/assets/open_source/kenney_audio/INTERFACE_SOUNDS_LICENSE.txt",
    "game/assets/open_source/kenney_audio/RPG_AUDIO_LICENSE.txt",
    "game/assets/open_source/kenney_audio/CC-BY-4.0.txt",
    "game/assets/open_source/kenney_audio/README.md",
)
FORBIDDEN_GODOT_REFERENCES = (
    "res://assets/characters/",
    "res://assets/audio/",
    "res://assets/interiors/",
    "res://assets/ui/",
    "res://addons/godot_mcp/",
)
MUSIC_ATTRIBUTION = (
    '"Local Forecast" Kevin MacLeod (incompetech.com), licensed under CC BY 4.0'
)


def check_code() -> list[str]:
    failures: list[str] = []
    targets = [*sorted((ROOT / "backend").glob("*.py")), ROOT / "backend/requirements.txt"]
    for path in targets:
        if path.name == "test_commercial_compliance.py":
            continue
        text = path.read_text(encoding="utf-8")
        for marker in FORBIDDEN_RUNTIME_MARKERS:
            if marker.lower() in text.lower():
                failures.append(f"restricted runtime marker {marker!r}: {path.relative_to(ROOT)}")
    return failures


def check_release() -> list[str]:
    failures = check_code()
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    if "NonCommercial" in license_text or "BY-NC-SA" in license_text:
        failures.append("root LICENSE still restricts commercial use")
    if "All rights reserved" not in license_text:
        failures.append("root LICENSE is not the approved proprietary license")

    approval_path = ROOT / "legal/COMMERCIAL_REWRITE_APPROVAL.md"
    approval_text = (
        approval_path.read_text(encoding="utf-8") if approval_path.is_file() else ""
    )
    if "COMMERCIAL_REWRITE_REVIEW=APPROVED" not in approval_text:
        failures.append("independent rewrite and rights review has not been approved")

    for relative_dir in UNVERIFIED_ASSET_DIRS:
        directory = ROOT / relative_dir
        source_files = [
            path for path in directory.glob("**/*")
            if path.is_file() and path.suffix != ".import"
        ] if directory.exists() else []
        if source_files:
            failures.append(f"unverified assets remain in {relative_dir}")

    for relative_path in REQUIRED_ASSET_RECORDS:
        if not (ROOT / relative_path).is_file():
            failures.append(f"required asset or license record missing: {relative_path}")

    asset_manifest = (ROOT / "THIRD_PARTY_ASSETS.md").read_text(encoding="utf-8")
    if MUSIC_ATTRIBUTION not in asset_manifest:
        failures.append("required Local Forecast attribution is missing")

    godot_targets = [
        ROOT / "game/project.godot",
        *sorted((ROOT / "game/scenes").glob("*.tscn")),
        *sorted((ROOT / "game/scripts").glob("*.gd")),
    ]
    for path in godot_targets:
        text = path.read_text(encoding="utf-8")
        for marker in FORBIDDEN_GODOT_REFERENCES:
            if marker in text:
                failures.append(
                    f"removed or unverified Godot reference {marker!r}: {path.relative_to(ROOT)}"
                )

    plugin_dir = ROOT / "game/addons/godot_mcp"
    if plugin_dir.exists() and any(path.is_file() for path in plugin_dir.rglob("*")):
        failures.append("game/addons/godot_mcp must remain excluded from the commercial tree")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scope", choices=("code", "release"), default="release")
    args = parser.parse_args()
    failures = check_code() if args.scope == "code" else check_release()
    if failures:
        print(f"Commercial {args.scope} check: BLOCKED")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print(f"Commercial {args.scope} check: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
