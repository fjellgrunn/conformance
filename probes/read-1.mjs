import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createProvider, profile } from "@fjell/read-provider";

const f = JSON.parse(readFileSync(new URL("../fixtures/fjell-adaptive-v1/read-1/build-84.json", import.meta.url)));
const { owners, scope, view } = f;
assert.equal(profile, f.profile);
for (const optimize of [false, true]) {
  let live = true;
  const options = { scope, owners, optimize, pageSize: 1, authorize: () => live };
  const p = createProvider(options);
  for (const { name, send, required, expected } of f.steps) {
    for (const message of send) p.accept(message.shard, [message]);
    const first = p.read(view, scope, required, "ids");
    assert.deepEqual(first.binding, { profile, view, scope, required, detail: "ids" });
    assert.deepEqual(first.answer.ids, expected.ids.slice(0, 1));
    assert.equal(Boolean(first.next), expected.ids.length > 1);
    const answer = structuredClone(first.answer);
    let next = first.next;
    while (next) {
      live = false;
      assert.throws(() => p.read(view, scope, required, "ids", next), /Access denied/);
      live = true;
      assert.throws(() => p.read(view, scope, required, "count", next), /Access denied/);
      assert.throws(() => p.read(view, { ...scope, audience: "other" }, required, "ids", next), /Access denied/);
      const page = p.read(view, scope, required, "ids", next);
      assert.deepEqual(page.binding, first.binding);
      assert.deepEqual({ ...page.answer, ids: [] }, { ...first.answer, ids: [] });
      assert.equal(page.answer.ids.length, 1);
      answer.ids.push(...page.answer.ids);
      assert.equal(Boolean(page.next), answer.ids.length < expected.ids.length);
      next = page.next;
    }
    assert.deepEqual(answer, expected, name);
    const { ids, ...counts } = expected;
    counts.gaps = counts.gaps.filter(([, gap]) => gap !== "insufficient-detail");
    assert.deepEqual(p.read(view, scope, required, "count").answer, counts);
    assert.throws(() => p.read(view, scope, { ...required, hidden: 1 }, "ids"), /Access denied/);
    if (first.next) {
      const restored = createProvider(options);
      assert.throws(() => restored.read(view, scope, required, "ids", first.next), /Access denied/);
      restored.close();
    }
  }
  p.close();
}
console.log("TypeScript read-1 passed with and without memoization");
