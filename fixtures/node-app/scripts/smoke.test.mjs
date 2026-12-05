import { test } from "node:test";
import assert from "node:assert/strict";

test("the server answers /health", async () => {
  const res = await fetch("http://localhost:4100/health");
  assert.equal(res.status, 200);
});
