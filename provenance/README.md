# Measurement provenance

`build.json` binds the eight measured Linux executables to their source inputs, compiler settings, and linked OpenSSL library. `build-measured.sh` is kept byte-for-byte for that source check. Use the [root build instructions](../README.md#requirements-and-build) to compile a new copy. The Linux x86-64 files under `bin/` are archived measurement inputs to the verifier.

`inputs.json` identifies the compressed and normalized snapshots used by the measured builds. `reference_array_hashes.json` and `sample_comparisons.json` identify the factor bodies and point-answer comparisons carried forward from the earlier implementation. `baselines.json` identifies the historical archives distributed with this checkout.

`integrated_verification.json` records the original verification results. Running `verify_pvldb_evidence.py --json PATH` writes a current receipt for the local run. The original receipts and [third-party notices](../THIRD_PARTY.md) supply attribution and context for the archived bytes.
