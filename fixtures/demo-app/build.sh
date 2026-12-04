#!/usr/bin/env bash
# Build the app. Plain `dotnet build` doesn't work here: the root holds two solutions.
set -euo pipefail
cd "$(dirname "$0")"
DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 dotnet build DemoApp.slnx --nologo -v quiet
