import { test } from "node:test";
import assert from "node:assert/strict";
import { loadRates, rate } from "../src/rates.mjs";

test("rates are loaded shortly after start", async () => {
  loadRates();
  await new Promise((r) => setTimeout(r, 40)); // long enough for the service
  assert.equal(rate("EUR"), 100);
});
