# Bookshelf

A small book-catalogue API, written for testing and demonstrating the never-say-it-twice plugin. Not real software, and no client code.

- `src/Bookshelf.Api/`: an ASP.NET Core minimal API (`/books`, `/catalogue`, `/health`).
- `tests/Bookshelf.Checks/`: plain checks, run as a console app (no test framework, so no NuGet download).
- `tools/Seed/`: a legacy tool with its own solution.
- `migrations/`: SQL migrations, applied in file-name order.

Build with `./build.sh`, test with `./run-tests.sh`.
