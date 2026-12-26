import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const f = JSON.parse(readFileSync(new URL('../fixtures/fjell-adaptive-v1/read-1/build-84.json', import.meta.url)));
const latest = new Map();
for (const {name, send, required, expected} of f.steps) {
  for (const row of send) latest.set(row.shard, row);
  // Initial parity check against a naive sum.
  assert.equal([...latest.values()].reduce((sum,r) => sum + r.failed,0), expected.confirmedCount, name);
}
