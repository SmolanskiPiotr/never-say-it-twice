#!/usr/bin/env bash
# Run the checks. A fresh checkout has no .godot/ cache, so class_name types (Player) are unknown
# until the project has been imported once.
set -euo pipefail
cd "$(dirname "$0")"
[ -d .godot ] || godot --headless --import >/dev/null 2>&1
godot --headless --script tests/run_tests.gd
