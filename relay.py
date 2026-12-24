"""Pass a trusted JSON transfer receipt between three fresh processes."""

import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def check(root: Path):
    rust = root
    build = [
        "cargo",
        "build",
        "--locked",
        "--bin",
        "resume",
        "--message-format=json",
    ]
    result = subprocess.check_output(build, cwd=rust, text=True)
    binary = next(
        v["executable"]
        for v in map(json.loads, result.splitlines())
        if v.get("executable") and v.get("target", {}).get("name") == "resume"
    )
    probes = {
        "Python": [sys.executable, str(root / "probes/resume.py")],
        "Rust": [binary],
        "TypeScript": [
            "node",
            str(root / "node_modules/@fjell/bridge/examples/resume.mjs"),
        ],
    }
    with TemporaryDirectory() as tmp:
        for suffix in [("Rust", "TypeScript"), ("TypeScript", "Rust")]:
            db = Path(tmp) / "catalog.db"
            journal = {}
            for step, lang in enumerate(("Python", *suffix), start=1):
                reply = subprocess.check_output(
                    [*probes[lang], str(db)], input=json.dumps(journal), text=True
                )
                new = json.loads(reply)
                progress = new["progress"]
                assert progress["count"] == min(step * 2, 5)
                assert progress["complete"] == (step == 3)
                if journal:
                    assert journal["plan"] == new["plan"]
                    assert journal["progress"]["revision"] != progress["revision"]
                journal = new
                if step == 1:
                    # Decimal JSON from a preview client is still an integral checkpoint.
                    legacy = json.loads((root / "fixtures/replay.json").read_text())
                    assert legacy["revision"] == progress["count"]
                    journal["progress"]["count"] = legacy["revision"]
                    journal["plan"]["atomicFrom"] = float(journal["plan"]["atomicFrom"])
                    entry = journal["plan"]["source"][2]
                    entry["key"]["pk"] = legacy["pk"]
                    entry["amountMinor"] = legacy["amountMinor"]
                with closing(sqlite3.connect(db)) as conn:
                    values = conn.execute(
                        "SELECT token,body FROM fjell_bridge_row WHERE scope='demo/ledger'"
                    ).fetchall()
                    assert len(values) == progress["count"]
                    if step == 3:
                        expected = json.loads(
                            (root / "fixtures/ledger-items.json").read_text()
                        )
                        assert sorted(
                            [json.loads(body) for _, body in values], key=str_key
                        ) == sorted(expected, key=str_key)
            journal["rollback"] = True
            reply = subprocess.check_output(
                [*probes[suffix[0]], str(db)], input=json.dumps(journal), text=True
            )
            assert json.loads(reply) == {"restored": 0}
            with closing(sqlite3.connect(db)) as conn:
                assert conn.execute(
                    "SELECT count(*) FROM fjell_bridge_row"
                ).fetchone() == (0,)
            print(
                " → ".join(("Python", *suffix)),
                "2/4/5 rows, exact SQL readback and cross-language rollback passed",
            )


def str_key(row):
    return json.dumps(row["key"], sort_keys=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    check(Path(__file__).resolve().parent)
