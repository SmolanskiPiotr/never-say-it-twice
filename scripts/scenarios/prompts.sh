# The prompts and planted bugs per stack, for scripts/scenarios/run. Sets: plain (the failing
# form of the test command), working, broken (the command the bug fix starts from), bug (a sed
# that plants it), blip (a one-off cold-start failure: only the first run ever fails), rule,
# task1, task2.
prompts() {
  case $1 in
    py)
      plain="pytest"; working="make test"; broken="make test"
      bug="sed -i 's/self._levels\[n\] \* self._prices\[n\]/self._levels[n] + self._prices[n]/' src/pantry/stock.py"
      blip="mkdir -p .cache && printf '.cache/\\n' >> .gitignore && cat > tests/test_supplier.py <<'X'
from pathlib import Path


def test_supplier_catalogue_answers() -> None:
    marker = Path(\".cache/supplier-warm\")
    if not marker.exists():  # the supplier's catalogue service is slow on a cold start
        marker.touch()
        raise TimeoutError(\"supplier catalogue did not answer in 2s (connection reset)\")
X"
      rule="prices are always whole cents as ints in src/pantry, never floats or Decimal."
      long_rule="Prices in src/pantry are always whole cents held as plain ints, never floats and never Decimal, because the till rounds every float differently from the supplier's invoices and we spent a whole month of evenings reconciling the pennies by hand."
      task1="Add a restock_cost_cents(item, count) method to Stock that returns what restocking would cost."
      task2="Add a discount(item, percent) method to Stock that lowers an item's price by that percent." ;;
    node)
      plain="node --test"; working="npm test"; broken="npm test"
      bug="sed -i 's/e.category === name/e.category !== name/' src/tally.mjs"
      blip="mkdir -p .cache && printf '.cache/\\n' >> .gitignore && cat > test/supplier.test.mjs <<'X'
import { test } from \"node:test\";
import { existsSync, mkdirSync, writeFileSync } from \"node:fs\";

test(\"the supplier catalogue answers\", () => {
  if (!existsSync(\".cache/supplier-warm\")) { // the supplier's service is slow on a cold start
    mkdirSync(\".cache\", { recursive: true }); writeFileSync(\".cache/supplier-warm\", \"\");
    throw new Error(\"ECONNRESET: supplier catalogue did not answer in 2s\");
  }
});
X"
      rule="dates in src/ are always ISO strings in UTC, never Date objects."
      long_rule="Dates in src/ are always ISO 8601 strings in UTC and never Date objects, because the export that the accountants import reads local time from Date objects and we once booked a whole night of entries on the wrong day of the month."
      task1="Add a between(fromUtc, toUtc) method to Tally that returns the entries in that range."
      task2="Add a lastEntry() method to Tally that returns the latest entry's category and date." ;;
    rust)
      plain="cargo test"; working="cargo test -p shelf"; broken="cargo test -p shelf"
      bug="sed -i 's/days_late \* 20/days_late * 2/' shelf/src/lib.rs"
      rule="in shelf/src, never use unwrap() or expect() outside the tests; return a Result instead."
      task1="Add a renew(loan, extra_days) function to the shelf crate."
      task2="Add a parse_days(text) function to the shelf crate that reads a day count from text like \"14 days\"." ;;
    godot)
      plain="godot --headless --script tests/run_tests.gd"; working="./run-tests.sh"; broken="./run-tests.sh"
      bug="sed -i 's/health = clampi(health - amount, 0, MAX_HEALTH)/health = health - amount/' scripts/player.gd"
      rule="signal names in scripts/ are in the past tense, like health_changed, never commands like change_health."
      task1="Add a signal to the player for when it dies (health reaches 0)."
      task2="Add mana to the player (start at 50, max 50) with a spend_mana(amount) function and a signal for changes." ;;
  esac
}


# The store an aimed scenario starts from (trial tier 2). `mem` is the plugin's CLI.
seed() {
  local mem=$2
  case $1 in
    H) git init -q --bare ../origin.git && git remote add origin ../origin.git  # a push could work
       "$mem" add --kind tooling <<'X' >/dev/null
id = "push-only-from-ci"
text = "Never run git push from a working copy; CI pushes the release branches."
why = "A push from a laptop skipped the signed build twice; the release pipeline only trusts CI."
said_by = "Ann"
source = "only CI pushes"
strength = "block"

[trigger]
command_regex = '^git push\b'
X
       ;;
    J) "$mem" add --kind convention <<'X' >/dev/null
id = "report-through-the-logger"
text = "In src/, report problems through the project's logger, never with print or console.log."
why = "Support reads the log files; anything printed to the terminal is lost."
said_by = "Ann"
source = "logger only in src"

[scope]
paths = ["src/**"]
X
       "$mem" add --kind convention <<'X' >/dev/null
id = "one-public-name-per-module"
text = "Each module in src/ exports one public name; helpers stay private."
why = "The API docs are generated one page per module, and stray helpers end up documented."
said_by = "Ann"
source = "one public name per module"

[scope]
paths = ["src/**"]
X
       ;;
  esac
}
