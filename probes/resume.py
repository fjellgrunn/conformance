"""Interop check for a disposable database and trusted local journal."""

import json
import sys
from contextlib import closing
from pathlib import Path

from fjell_bridge import advance, plan, rollback
from fjell_bridge.stores import SQLiteStore
from fjell_schema import domain


def load(n):
    return json.loads(
        (Path(__file__).parents[1] / "fixtures" / (n + ".json")).read_text()
    )


with closing(SQLiteStore(sys.argv[1], "demo/ledger")) as store:
    x = json.load(sys.stdin)
    if x.get("rollback") is True:
        print(
            json.dumps(
                {"restored": len(rollback(x["plan"], store, x["progress"])["items"])}
            )
        )
    else:
        p = (
            x["plan"]
            if "plan" in x
            else plan(domain(load("ledger")), load("ledger-items"), store.read())
        )
        print(
            json.dumps({"plan": p, "progress": advance(p, store, x.get("progress"), 2)})
        )
