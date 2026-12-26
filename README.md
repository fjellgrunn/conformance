[![Fjell Conformance · Test suite. Shared checks for three languages.](https://raw.githubusercontent.com/fjellgrunn/.github/852d51c72c2be6148576036a765d66b113c54f45/art/conformance.jpg)](https://getfjell.com/portable.html#tools)

[Field guide](https://getfjell.com/portable.html#tools) · [Library map](https://getfjell.com/architecture.html) · [For agents](https://getfjell.com/agents.html)

# Fjell Conformance

> Compare implementations using the same fixtures. Record the smallest disagreement in a test before changing the contract.

Run the same data journey in TypeScript, Python and Rust. Each program uses
independently installed public source revisions. A Python harness compares
the **complete** results after sorting JSON object members. It also checks
reviewed answers, so three identical wrong results still fail.

[Normative profile](https://github.com/fjellgrunn/specification) ·
[Revision list](revisions.json) · [Playbook](docs/playbooks.md) ·
[Agent guide](AGENTS.md)

## Run from a clean checkout

Use a POSIX shell with Git, a C compiler, Python 3.11+, Node.js 22.14+ with
npm, and Rust 1.89+ with Cargo. Allow public package and GitHub downloads on
first install. No application credentials or running services are needed.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
npm ci --ignore-scripts
python check.py
```

CI checks Node 22, Python 3.11 and Rust 1.89 together, then Node 24, Python
3.14 and current stable Rust. SQLite is local and temporary. Node may print
an experimental SQLite warning. The CLI exits nonzero on an oracle failure,
an unexpected consumer error, a result mismatch or a failed relay.

## What the suite proves

| Component | Independent checks |
| --- | --- |
| Schema | [58 cases](fixtures/cases.json), invalid midnight spelling, ordered identity and view fields |
| Contracts | A 2–1 score remains intact through a transfer. Swapping goals preserves the score and fails the scorer assertion. Two ledger entries total −3550 minor units. |
| Bridge | Nested document, complete plan, three checkpoints, exact typed records and conditional rollback |
| Graph Planner | Match [Cup](fixtures/cup-expected.json) and [Ledger](fixtures/ledger-expected.json) responses from the established Graph API, plus identical plans and observed reader metrics |
| Sync | Seven disconnected edits including a replay and conflicts. Compare the final private record, changed-field revisions and receipts |
| Time | Eight point queries, gap and deletion markers, a finite correction, and a closed historical graph |
| Cache 5.1.0 | Two distinct parent locations with local ID zero yield two backend reads. Mixed numeric and text IDs are rejected at the portable route boundary. |

The [relay](relay.py) writes a shared SQLite catalog in separate processes.
Python starts with two rows, a second implementation resumes at four and
the third finishes at five. Read every stored JSON record back independently.
Another implementation then rolls back using the final receipt. Run both
Rust and TypeScript as the second writer. The second writer consumes an
[integral decimal checkpoint](fixtures/replay.json) as a legacy client might
encode it. The probes also check normalized numeric results, reject a damaged
receipt and follow a child back to its parent without another reader call. Every step requires matching scope,
generation, progress and the original plan. No shared database survives.

## Revisions and limits

[Node](probes/node.mjs), [Python](probes/python.py) and
[Rust](src/bin/probe.rs) are ordinary consumers. They never import a sibling
working tree. The lockfiles and Python requirements point at immutable public
revisions. The printed SHA-256 values identify the canonical test results,
not a security certification. Results establish agreement on the tested
fixtures. A new storage driver or business workflow needs its own tests
for authorization, failure recovery and semantics before release.

Fixture data adapted from
[example-team](https://github.com/fjellgrunn/example-team/tree/785acd728d555d5a5e91841f5bb22b3ba64e72cc/fixtures).
Graph responses were evaluated with [python-graph-api](https://github.com/fjellgrunn/python-graph-api/tree/e76f81feb8be8f5643b2227861fafd69dee9735c).
The two local relay consumers derive from the
[Python](https://github.com/fjellgrunn/python-bridge) and
[Rust](https://github.com/fjellgrunn/rust-bridge) Bridge examples.
All carry the Apache-2.0 license.

## Owner cuts in 0.2.0

Replay [Build 84](fixtures/fjell-adaptive-v1/read-1/build-84.json) using
the [exact profile](https://github.com/fjellgrunn/specification/blob/eaea307349c9fc52f56a4ccca7fab1ab10fc7c38/docs/read-1.md).
The pinned TypeScript provider checks seven answers with memoization off and
on, including pagination, grant denial and restoration. Python recomputes
each answer from message history. Rust merges incrementally. The latter two
are fixture oracles only. This does not certify peer delivery or a global
snapshot. Run python check.py as above. To roll back, pin the previous suite
and its original lockfiles together. No database migration is involved.
