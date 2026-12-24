"""Use the installed public Python distributions, never local source imports."""

import json
from copy import deepcopy
from pathlib import Path

from fjell_bridge import MemoryStore, advance, pack, plan, rollback, unpack, verify
from fjell_contracts import audit, compare, facts
from fjell_graph_planner import execute, memory
from fjell_schema import Invalid, domain, identity, item, project, snapshot
from fjell_sync import SyncError, checkout, edit, reconcile, start
from fjell_time import as_of, history, snapshot_at, timeline


def read(n):
    return json.loads((Path("fixtures") / (n + ".json")).read_text())


def vector(v):
    d = read(v["fixture"])
    data = read(v["fixture"] + "-items")
    sub = d if v["op"] == "domain" else data
    if v["path"]:
        for k in v["path"][:-1]:
            sub = sub[k]
        sub[v["path"][-1]] = v["value"]
    try:
        defn = domain(d)
        if v["op"] != "domain":
            snapshot(defn, data)
        return True
    except Invalid:
        return False


ledger = domain(read("ledger"))
cup = domain(read("cup"))
rows = read("ledger-items")
accepted = list(map(vector, read("cases")))
bad = deepcopy(rows[2])
bad["events"]["updated"]["at"] = "2026-11-02T24:00:00.000Z"
try:
    item(ledger, bad)
    end_of_day = True
except Invalid:
    end_of_day = False
tokens = [identity(r["key"]) for r in rows]
view = project(ledger, rows[2], "summary")
transferred = read("cup-transfer")
wrong = deepcopy(transferred)
a, b, *_ = [r for r in wrong if r["key"]["kt"] == "appearance"]
a["goals"], b["goals"] = 0, 1
answers = {
    "ledger": facts(ledger, rows, read("ledger-contract")),
    "cup": facts(cup, transferred, read("cup-contract")),
    "credit": audit(cup, wrong, read("cup-contract")),
    "diff": compare(cup, read("cup-items"), transferred),
}
doc = pack(ledger, rows)
store = MemoryStore("fixture")
p = plan(ledger, unpack(ledger, doc), store.read())
state = None
progress = []
while not state or not state["complete"]:
    state = advance(p, store, state, 2)
    progress.append(state)
transfer = {
    "doc": doc,
    "plan": p,
    "progress": progress,
    "head": store.read(),
    "report": verify(p, store.read()),
    "restored": rollback(p, store, state),
}
graphs = {}
for name in ["ledger", "cup"]:
    d = domain(read(name))
    graphs[name] = execute(
        d,
        read(name + "-readers"),
        read(name + "-query"),
        memory(d, read(name + "-items"), lambda _: True),
    )
f = read("offline")
grant = f["grant"]
server = start(cup, grant["scope"], f["record"])
seen = {}
receipts = []
for op in f["steps"]:
    seen[server["revision"]] = checkout(cup, server, grant)
    request = edit(seen[op["base"]], op["id"], op["changes"])
    result = reconcile(
        cup,
        server,
        request,
        grant | {"mode": op.get("mode", "strict")},
        "2026-07-01T00:00:00.000Z",
    )
    server = result.pop("next")
    receipts.append(result)
probe = read("replay")
decimal = deepcopy(rows[2])
decimal["amountMinor"] = probe["amountMinor"]
decimal["key"]["pk"] = probe["pk"]
return_path = execute(
    ledger, read("ledger-readers"), probe["query"], memory(ledger, rows, lambda _: True)
)
damaged = deepcopy(server)
damaged["receipts"][0]["outcome"]["revision"] = server["revision"] + 1
corrupt = "accepted"
try:
    checkout(cup, damaged, grant)
except SyncError as e:
    corrupt = str(e)
replay = {
    "normalized": item(ledger, decimal),
    "returnPath": return_path,
    "corrupt": corrupt,
}
f = read("history")
scope = f["scope"]
h = history(ledger, scope, f["events"])
known = "2026-11-07T00:00:00.000Z"
amounts = []
for q in f["queries"]:
    r = as_of(ledger, h, scope, f["key"], q["effective"], q["knownAt"])
    amounts.append(r and r["amountMinor"])
times = {
    "amounts": amounts,
    "segments": timeline(
        ledger,
        h,
        scope,
        f["key"],
        "2026-11-01T00:00:00.000Z",
        "2026-11-12T00:00:00.000Z",
        known,
    ),
    "rows": snapshot_at(ledger, h, scope, "2026-11-10T00:00:00.000Z", known),
}
print(
    json.dumps(
        {
            "accepted": accepted,
            "replay": replay,
            "endOfDay": end_of_day,
            "tokens": tokens,
            "view": view,
            "answers": answers,
            "transfer": transfer,
            "graphs": graphs,
            "server": server,
            "receipts": receipts,
            "times": times,
        }
    )
)
