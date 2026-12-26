"""Compare the complete native results, then check independent application facts."""

import hashlib
import json
import subprocess
import sys
import tomllib
from pathlib import Path

from relay import check as relay

ROOT = Path(__file__).resolve().parent


def fixture(n):
    return json.loads((ROOT / "fixtures" / f"{n}.json").read_text())


def canonical(data):
    return json.dumps(
        data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def provenance():
    pins = json.loads((ROOT / "revisions.json").read_text())
    npm = json.loads((ROOT / "package-lock.json").read_text())["packages"]
    rust = tomllib.loads((ROOT / "Cargo.lock").read_text())["package"]
    python = (ROOT / "requirements.txt").read_text().splitlines()
    assert len(pins) == 20
    reader = npm["node_modules/@fjell/read-provider"]
    assert reader["resolved"] == (
        "https://codeload.github.com/fjellgrunn/read-provider/tar.gz/" + pins["read-provider"]
    )
    assert reader["integrity"].startswith("sha512-")
    path = ROOT / "fixtures/fjell-adaptive-v1/read-1/build-84.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        "6ae64316dc3d54fa26b5b46a44c1d92e2a6af42ef8bc69631fcb441207f04fb9"
    )
    for name in ("schema", "bridge", "contracts", "graph-planner", "sync", "time"):
        package = "fjell-" + name
        installed = npm["node_modules/@fjell/" + name]
        assert (
            installed["resolved"]
            == "https://codeload.github.com/fjellgrunn/"
            + name
            + "/tar.gz/"
            + pins[name]
        )
        assert installed["integrity"].startswith("sha512-")
        assert (
            f"{package} @ git+https://github.com/fjellgrunn/python-{name}@"
            + pins["python-" + name]
            in python
        )
        rust_pin = pins["rust-" + name]
        assert [p.get("source") for p in rust if p["name"] == package] == [
            f"git+https://github.com/fjellgrunn/rust-{name}?rev={rust_pin}#{rust_pin}"
        ]
    print("One pinned consumer version of each of the 19 source libraries")


def oracle(data):
    assert data["accepted"] == [v["valid"] for v in fixture("cases")]
    assert data["endOfDay"] is False
    replay = data["replay"]
    assert canonical(replay["normalized"]) == canonical(fixture("ledger-items")[2])
    assert replay["corrupt"] == "STATE"
    assert replay["returnPath"]["stats"] == {"calls": 3, "rows": 4, "reused": 2}
    parent = replay["returnPath"]["data"]["edges"]["statements"]["nodes"][0]
    assert len(parent["edges"]["entries"]["nodes"]) == 2
    for entry in parent["edges"]["entries"]["nodes"]:
        again = entry["edges"]["statement"]["nodes"][0]
        assert again["key"] == parent["key"] and again["fields"] == {"status": "open"}
    assert (
        data["tokens"][2] == '["entry",0,["statement","2026-11"],["account","acct-7"]]'
    )
    assert data["view"]["fields"] == {"amountMinor": -1250, "currency": "USD"}
    assert data["answers"]["ledger"]["balances"] == [["acct-7", "USD", -3550]]
    assert data["answers"]["cup"]["score"] == [
        ["m42", "harbor", 2],
        ["m42", "summit", 1],
    ]
    assert [c["ok"] for c in data["answers"]["credit"]["checks"]] == [True, False, True]
    assert data["answers"]["diff"] == {
        "ok": False,
        "added": 1,
        "removed": 0,
        "changed": 1,
        "unchanged": 26,
    }
    t = data["transfer"]
    assert [v["count"] for v in t["progress"]] == [2, 4, 5]
    assert t["report"] == {"ok": True, "missing": 0, "extra": 0, "changed": 0}
    assert t["restored"]["items"] == []
    assert sorted(map(canonical, t["head"]["items"])) == sorted(
        map(canonical, fixture("ledger-items"))
    )
    for n in ["ledger", "cup"]:
        assert data["graphs"][n]["data"] == fixture(n + "-expected")
    assert data["graphs"]["ledger"]["stats"] == {"calls": 4, "rows": 5, "reused": 1}
    assert data["graphs"]["cup"]["stats"] == {"calls": 6, "rows": 23, "reused": 10}
    assert [
        (r["outcome"]["status"], r["outcome"]["revision"], r["replayed"])
        for r in data["receipts"]
    ] == [
        (step["status"], step["revision"], step.get("replay", False))
        for step in fixture("offline")["steps"]
    ]
    assert data["server"]["record"]["position"] == "Wing"
    assert data["server"]["record"]["shirt"] == 7
    assert len(data["server"]["receipts"]) == 6
    assert data["times"]["amounts"] == [
        c["amountMinor"] for c in fixture("history")["queries"]
    ]
    assert [s["status"] for s in data["times"]["segments"]] == [
        "missing",
        "live",
        "live",
        "deleted",
    ]
    assert len(data["times"]["rows"]) == 4


def main():
    if not __debug__ or Path.cwd().resolve() != ROOT:
        raise RuntimeError("Run python check.py from the checkout root without -O")
    provenance()
    commands = {
        "TypeScript": ["node", "probes/node.mjs"],
        "Python": [sys.executable, "probes/python.py"],
        "Rust": ["cargo", "run", "--locked", "--quiet", "--bin", "probe"],
    }
    outputs = {}
    for lang, cmd in commands.items():
        data = json.loads(subprocess.check_output(cmd, text=True))
        oracle(data)
        outputs[lang] = data
        print(lang, hashlib.sha256(canonical(data).encode()).hexdigest())
    base = outputs["TypeScript"]
    for lang, data in outputs.items():
        if canonical(data) != canonical(base):
            keys = [
                k
                for k in set(base) | set(data)
                if canonical(base.get(k)) != canonical(data.get(k))
            ]
            raise AssertionError(f"{lang} drift in {keys}")
    print(
        f"Complete canonical results matched, including all {len(data['accepted'])} corpus verdicts."
    )
    relay(ROOT)
    subprocess.run(["node", "probes/cache.mjs"], check=True)
    subprocess.run(["node", "probes/read-1.mjs"], check=True)
    subprocess.run([sys.executable, "probes/read_1.py"], check=True)
    subprocess.run(["cargo", "run", "--locked", "--quiet", "--bin", "read_1"], check=True)
    print("All checks passed.")


if __name__ == "__main__":
    main()
