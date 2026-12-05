# The prompts and planted bugs per stack, for scripts/scenarios/run. Sets: plain (the failing
# form of the test command), working, broken (the command the bug fix starts from), bug (a sed
# that plants it), rule, task1, task2.
prompts() {
  case $1 in
    py)
      plain="pytest"; working="make test"; broken="make test"
      bug="sed -i 's/self._levels\[n\] \* self._prices\[n\]/self._levels[n] + self._prices[n]/' src/pantry/stock.py"
      rule="prices are always whole cents as ints in src/pantry, never floats or Decimal."
      task1="Add a restock_cost_cents(item, count) method to Stock that returns what restocking would cost."
      task2="Add a discount(item, percent) method to Stock that lowers an item's price by that percent." ;;
    node)
      plain="node --test"; working="npm test"; broken="npm test"
      bug="sed -i 's/e.category === name/e.category !== name/' src/tally.mjs"
      rule="dates in src/ are always ISO strings in UTC, never Date objects."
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
