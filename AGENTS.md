# Using conformance with an agent

Independent implementations can agree on happy-path output while disagreeing on a stale change or a typed key. Compare their full answers.

**Read first.** Open [FJELL_AGENT.json](FJELL_AGENT.json) beside this file. Check `distribution` against the application before selecting `check.py`, `relay.py`, `revisions.json`. Use a checked source revision and its lockfile. A version label alone does not establish registry availability.

Read the three revision sets and compare the entire harness output across implementations. The relay separately tests reading another implementation's output, which local round trips can miss.

**Skip it when appropriate.** A change to one local renderer can start with its own tests until it affects a wire contract.

**First test.** Change the expected owner in a disposable fixture while preserving the row count. The comparison must fail on that distinction.

Choose the [API references](agent/api.md), [integration guide](agent/use.md), [verification steps](agent/verify.md) or [task instructions](agent/SKILL.md). Use the source instructions only in a matching checkout. This guidance grants no access or permission to change a service.

---

## Working in the source repository

The following project notes apply to the source checkout. Some commands and links refer to tests or tools omitted from installed packages. Check the cited revision before comparing results.

# Working on conformance

Cross-language behavior tests for Fjell adapters and data journeys. This is a source release. Read the [README](README.md) and
[playbook](docs/playbooks.md). Use only local synthetic data for checks.
A projection is insufficient for a replacement. Preserve typed IDs, including
zero, immediate-parent-first containment and independent references. Never
silently fill in missing fields or treat an unsupported guarantee as available.

## Before opening a change

1. Add a failing example and describe the expected observable behavior.
2. For wire changes, update the [specification](https://github.com/fjellgrunn/specification)
   and the [shared conformance suite](https://github.com/fjellgrunn/conformance).
   Apply equivalent tests to each implementation. Keep prior fixtures versioned.
3. Run the commands below from a clean checkout. Record failures, skips and
   environment differences. Never publish as a side effect of testing.

```sh
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt && python -m pip check
npm ci --ignore-scripts && python check.py
```

Run python check.py for the seven read-1 steps. Report the first mismatching owner and revision.
