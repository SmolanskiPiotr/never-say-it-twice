#!/usr/bin/env bash
# Build the tool and its checks. The root also holds the packaging solution, so name ours.
set -euo pipefail
cd "$(dirname "$0")"
DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 dotnet build Unitly.slnx --nologo -v quiet
