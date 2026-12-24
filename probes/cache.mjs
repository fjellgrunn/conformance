// Exercise a real Fjell 5 memory cache at a portable route boundary.
import { readFileSync } from "node:fs";
import { strict as assert } from "node:assert";
import { createRegistry, createCache } from "@fjell/cache";
import { createCoordinate } from "@fjell/core";
import { domain, snapshot, key, identity, Invalid } from "@fjell/schema";

const read = (n) => JSON.parse(readFileSync("fixtures/" + n + ".json", "utf8"));
const d = domain(read("cup")),
  rows = snapshot(d, read("cup-items"));
const byToken = new Map(rows.map((r) => [identity(r.key), r]));
const keys = rows
  .filter((r) => r.key.kt === "registration" && r.key.pk === 0)
  .map((r) => r.key);
assert.equal(keys.length, 2);
let reads = 0;
const cache = createCache(
  {
    async get(k) {
      reads++;
      const original = byToken.get(identity(k));
      assert.ok(original);
      const r = structuredClone(original);
      for (const event of Object.values(r.events))
        if (event.at !== null) event.at = new Date(event.at);
      return r;
    },
  },
  createCoordinate(["registration", "season", "team"], []),
  createRegistry(),
);
try {
  const get = (k) => cache.operations.get(key(d, k));
  const [a, b, again] = await Promise.all([
    get(keys[0]),
    get(keys[1]),
    get(keys[0]),
  ]);
  assert.equal(identity(a.key), identity(keys[0]));
  assert.equal(identity(b.key), identity(keys[1]));
  assert.equal(identity(again.key), identity(keys[0]));
  assert.notEqual(a.refs.player.key.pk, b.refs.player.key.pk);
  assert.equal(reads, 2);
  assert.throws(() => get({ ...keys[0], pk: "0" }), Invalid);
  assert.equal(reads, 2);
  console.log(
    "Fjell Cache 5.1.0: two parent paths, two backend reads, mixed route rejected before lookup",
  );
} finally {
  cache.destroy();
}
