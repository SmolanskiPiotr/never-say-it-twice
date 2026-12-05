import { test } from "node:test";
import assert from "node:assert/strict";
import { Tally } from "../src/tally.mjs";

test("totals per category, ignoring case", () => {
  const t = new Tally();
  t.add("Food", 1250, "2026-12-01T10:00:00Z");
  t.add("food ", 250, "2026-12-02T10:00:00Z");
  assert.equal(t.total("FOOD"), 1500);
});

test("refuses non-integer cents", () => {
  assert.throws(() => new Tally().add("food", 12.5, "2026-12-01T10:00:00Z"), RangeError);
});

test("lists categories sorted", () => {
  const t = new Tally();
  t.add("travel", 100, "2026-12-01T10:00:00Z");
  t.add("food", 100, "2026-12-01T10:00:00Z");
  assert.deepEqual(t.categories(), ["food", "travel"]);
});
