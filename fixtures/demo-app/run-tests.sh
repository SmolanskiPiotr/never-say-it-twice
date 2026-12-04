#!/usr/bin/env bash
# Run the checks. They are a console app, so `dotnet test` finds nothing to run.
set -euo pipefail
cd "$(dirname "$0")"
DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 dotnet run --project tests/Bookshelf.Checks --nologo
