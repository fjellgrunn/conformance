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
