"""Independent latest-cut oracle using all delivered messages, never a running sum."""

import json
from pathlib import Path


def answer(messages, required):
    gaps, ids = [], []
    observed = total = exact = 0
    for owner, rev in sorted(required.items()):
        candidates = [m for m in messages if m["shard"] == owner]
        latest = max((r["rev"] for r in candidates), default=0)
        rows = [r for r in candidates if r["rev"] == latest]
        counts = {(r["failed"], r["total"]) for r in rows}
        details = {tuple(r["ids"]) for r in rows if "ids" in r}
        if not rows:
            reason = "missing"
        elif latest > rev:
            reason = "unavailable-history"
        elif len(counts) > 1 or len(details) > 1:
            reason = "disputed"
        else:
            failed, size = counts.pop()
            observed += failed
            if latest < rev:
                reason = "outdated"
            else:
                exact += 1
                total += size
                if details:
                    ids.extend([owner, i] for i in details.pop())
                    continue
                reason = "insufficient-detail"
        gaps.append([owner, reason])
    return {
        "observedCount": observed,
        "confirmedCount": observed if exact == len(required) else None,
        "confirmedTotal": total if exact == len(required) else None,
        "ids": ids,
        "gaps": gaps,
    }


if __name__ == "__main__":
    fixture = Path("fixtures/fjell-adaptive-v1/read-1/build-84.json")
    messages = []
    for step in json.loads(fixture.read_text())["steps"]:
        messages.extend(step["send"])
        if answer(messages, step["required"]) != step["expected"]:
            raise AssertionError(step["name"])
    print("Python read-1 history replay passed")
