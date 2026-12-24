import { readFileSync } from "node:fs";
import {
  domain,
  snapshot,
  identity,
  project,
  item,
  Invalid,
} from "@fjell/schema";
import { facts, audit, compare } from "@fjell/contracts";
import {
  plan,
  advance,
  MemoryStore,
  verify,
  pack,
  unpack,
  rollback,
} from "@fjell/bridge";
import { execute, memory } from "@fjell/graph-planner";
import { start, checkout, edit, reconcile } from "@fjell/sync";
import { history, asOf, timeline, snapshotAt } from "@fjell/time";

const read = (n) => JSON.parse(readFileSync("fixtures/" + n + ".json", "utf8"));
const ledger = domain(read("ledger")),
  cup = domain(read("cup")),
  rows = read("ledger-items");
const accepted = read("cases").map((v) => {
  const d = read(v.fixture),
    data = read(v.fixture + "-items");
  if (v.path.length)
    v.path.slice(0, -1).reduce((x, p) => x[p], v.op === "domain" ? d : data)[
      v.path.at(-1)
    ] = v.value;
  try {
    if (v.op === "domain") domain(d);
    else snapshot(domain(d), data);
    return true;
  } catch (e) {
    if (e instanceof Invalid) return false;
    throw e;
  }
});
const bad = structuredClone(rows[2]);
bad.events.updated.at = "2026-11-02T24:00:00.000Z";
let endOfDay = false;
try {
  item(ledger, bad);
  endOfDay = true;
} catch (e) {
  if (!(e instanceof Invalid)) throw e;
}
const tokens = rows.map((r) => identity(r.key)),
  view = project(ledger, rows[2], "summary");
const transferred = read("cup-transfer"),
  wrong = structuredClone(transferred);
const appearances = wrong.filter((r) => r.key.kt === "appearance");
appearances[0].goals = 0;
appearances[1].goals = 1;
const answers = {
  ledger: facts(ledger, rows, read("ledger-contract")),
  cup: facts(cup, transferred, read("cup-contract")),
  credit: audit(cup, wrong, read("cup-contract")),
  diff: compare(cup, read("cup-items"), transferred),
};
const doc = pack(ledger, rows),
  store = new MemoryStore("fixture");
const p = plan(ledger, unpack(ledger, doc), store.read()),
  progress = [];
let state = null;
do {
  state = await advance(p, store, state, 2);
  progress.push(state);
} while (!state.complete);
const transfer = {
  doc,
  plan: p,
  progress,
  head: store.read(),
  report: verify(p, store.read()),
  restored: await rollback(p, store, state),
};
const graphs = {};
for (const name of ["ledger", "cup"]) {
  const d = domain(read(name));
  graphs[name] = await execute(
    d,
    read(name + "-readers"),
    read(name + "-query"),
    memory(d, read(name + "-items"), () => true),
  );
}
const { grant, steps, record } = read("offline");
let server = start(cup, grant.scope, record);
const seen = new Map(),
  receipts = [];
for (const op of steps) {
  seen.set(server.revision, checkout(cup, server, grant));
  const result = reconcile(
    cup,
    server,
    edit(seen.get(op.base), op.id, op.changes),
    { ...grant, mode: op.mode ?? "strict" },
    "2026-07-01T00:00:00.000Z",
  );
  receipts.push({ outcome: result.outcome, replayed: result.replayed });
  server = result.next;
}
const probe = read("replay");
const decimal = structuredClone(rows[2]);
decimal.amountMinor = probe.amountMinor;
decimal.key.pk = probe.pk;
const returnPath = await execute(
  ledger,
  read("ledger-readers"),
  probe.query,
  memory(ledger, rows, () => true),
);
const damaged = structuredClone(server);
damaged.receipts[0].outcome.revision = server.revision + 1;
let corrupt = "accepted";
try {
  checkout(cup, damaged, grant);
} catch (e) {
  corrupt = e.code;
}
const replay = { normalized: item(ledger, decimal), returnPath, corrupt };
const f = read("history"),
  h = history(ledger, f.scope, f.events),
  known = "2026-11-07T00:00:00.000Z";
const times = {
  amounts: f.queries.map(
    (q) =>
      asOf(ledger, h, f.scope, f.key, q.effective, q.knownAt)?.amountMinor ??
      null,
  ),
  segments: timeline(
    ledger,
    h,
    f.scope,
    f.key,
    "2026-11-01T00:00:00.000Z",
    "2026-11-12T00:00:00.000Z",
    known,
  ),
  rows: snapshotAt(ledger, h, f.scope, "2026-11-10T00:00:00.000Z", known),
};
console.log(
  JSON.stringify({
    accepted,
    replay,
    endOfDay,
    tokens,
    view,
    answers,
    transfer,
    graphs,
    server,
    receipts,
    times,
  }),
);
