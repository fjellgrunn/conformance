# Reviewing a compatibility change

1. Read the [profile](https://github.com/fjellgrunn/specification) and identify
   the precise observable guarantee. Start with a synthetic failure in a
   single native library.
2. Add a shared input, the expected answer in `check.py` and a probe for each
   language. Preserve numeric types, duplicate multiplicity and array order.
   Check more than success codes. Confirm failure against the previous pins.
3. Use exact reviewed revisions. Change `revisions.json` and the manifest of
   each affected consumer. Regenerate package locks through npm and Cargo.
   A missing dependency or optional feature must fail visibly.
4. Follow the clean checkout commands in the README. Compare the first
   differing section before investigating its nested fields. Never commit
   customer values or connection strings. Never change expected results
   solely to match the current implementation.
5. Run `python relay.py` for cross-process checkpoint issues. Inspect the
   temporary catalog only with synthetic data. Require exact rollback.
6. Document which behavior was intentionally revised and which existing
   consumers still support the prior profile. Link native CI and the two
   independent consumer combinations.
