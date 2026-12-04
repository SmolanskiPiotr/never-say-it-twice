# bootstrap/04-fixture

**Their words:**
Yes, start 04-fixture

**What I did:**
- I created the branch `bootstrap/04-fixture` from `bootstrap/03-probe`.
- I wrote `fixtures/demo-app/`, "Bookshelf", a small C# app of our own (no client code):
  - an ASP.NET Core minimal API with `/books`, `/catalogue` and `/health`;
  - a checks console app, which needs no NuGet download;
  - a legacy `tools/Seed` with its own solution;
  - two SQL migrations;
  - `build.sh` and `run-tests.sh`.
- The deliberate quirk is that the root holds two solutions, so a plain `dotnet build` fails with MSB1011; `./build.sh` is the right way.
- `fixtures/redesign/` holds the file that changes on the unmerged `redesign` branch.
- I wrote `scripts/make-fixture [folder]`. It copies the app into a new git repo with a fixed history: two commits on `main`, plus a WIP commit on `redesign`, with a fixed fixture author and dates. It refuses a folder that already exists.
- I checked a made repo by hand:
  - `./build.sh` builds with 0 errors in about 5 s;
  - `./run-tests.sh` passes its 4 checks;
  - plain `dotnet build` gives MSB1011;
  - the `redesign` branch also builds;
  - the working tree stays clean after a build.
- I added `tests/test_make_fixture.py` with 5 tests: the history, `redesign` not merged, an existing folder refused, build and checks pass, and the quirk. The build tests are skipped without dotnet.
- All gates pass: 13 passed and 1 skipped on 3.15, 14 passed on 3.8, in about 8 s.
- `./check` shows only the README FAIL.
- I added `fixtures/**/bin/` and `fixtures/**/obj/` to `.gitignore`, scoped so they can't hide `solution/bin`.

**Files changed:**
- `fixtures/README.md`, `fixtures/demo-app/**`, `fixtures/redesign/CataloguePage.cs`
- `scripts/make-fixture`, `tests/test_make_fixture.py`, `.gitignore`
- `.worklog/2026-12-04T141643Z-bootstrap-fixture.md` (this entry)

**Where it stands:**
`bootstrap/04-fixture` meets its definition of done. Not committed: waiting for them.
