#!/usr/bin/env bash
# scripts/vendor.sh: fills solution/vendor/ from solution/vendor/requirements.txt. Development only.
#
# Downloads the pinned pure-Python wheels (hash-checked by pip), then unpacks into solution/vendor/:
#   - the package source, without __pycache__;
#   - <name>-<version>.dist-info/ with METADATA and the licence files only (provenance and licence).
# Everything else in solution/vendor/ is deleted first, so running it twice gives the same result.
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
vendor="$repo/solution/vendor"
req="$vendor/requirements.txt"

wheels="$(mktemp -d)"
trap 'rm -rf "$wheels"' EXIT

python3 -m pip download --quiet --no-deps --require-hashes \
  --only-binary=:all: --platform any --implementation py --abi none --python-version 3.8 \
  -r "$req" -d "$wheels"

find "$vendor" -mindepth 1 -maxdepth 1 ! -name requirements.txt -exec rm -rf {} +

python3 -I - "$wheels" "$vendor" <<'EOF'
import sys
import zipfile
from pathlib import Path, PurePosixPath

wheels, vendor = Path(sys.argv[1]), Path(sys.argv[2])
KEEP_FROM_DIST_INFO = {"METADATA"}

for wheel in sorted(wheels.glob("*.whl")):
    if not wheel.name.endswith("-py3-none-any.whl"):
        sys.exit(f"not a pure-Python wheel: {wheel.name}")
    with zipfile.ZipFile(wheel) as zf:
        for name in zf.namelist():
            path = PurePosixPath(name)
            if ".." in path.parts or path.is_absolute():
                sys.exit(f"unsafe path in {wheel.name}: {name}")
            if "__pycache__" in path.parts or name.endswith("/"):
                continue
            top = path.parts[0]
            if top.endswith(".dist-info"):
                is_licence = len(path.parts) > 2 and path.parts[1] == "licenses"
                if not (is_licence or path.name in KEEP_FROM_DIST_INFO):
                    continue
            target = vendor.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(name))
    print(f"vendored {wheel.name}")
EOF
