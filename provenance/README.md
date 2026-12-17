# Measurement provenance

[Build metadata](build.json) identifies the eight measured Linux programs, compiler and linked OpenSSL library. The `sources` mapping records the source digests at measurement time. The `distributed_sources` mapping authenticates this distribution, including the locally executable [build sequence](build-measured.sh). Use the [root build](../REPRODUCIBILITY.md#clean-builds) to compile into a separate working directory. The array identity check labels its reference arrays by purpose.

## Binary verification

The `binaries` entries record the SHA-256 digests from the timing runs. The `distributed_binaries` entries identify the files under `bin/`. Five readers differ from the measured programs only in the wording of one error message for a missing `index.meta`. The replacement occupies the same number of bytes in read-only data. The other three files are unchanged.

Run `python3 -B review/verify_measurements.py` to verify both sets offline. The [verifier](../review/verify_measurements.py) identifies the original message by matching candidate labels against the recorded source header digest. It checks each distributed file, restores the message in memory and checks the entire result against the measured digest. No executable is written or run during this comparison. Use a [fresh build](../REPRODUCIBILITY.md#clean-builds) for new experiments.

[Graph input identities](inputs.json) cover compressed and normalized snapshots. [Reference array hashes](reference_array_hashes.json) and [sample comparisons](sample_comparisons.json) identify the factor bodies and point-answer comparisons. [Baseline identities](baselines.json) bind the census and cross-platform archives. [Driver identities](distributed-drivers.json) preserve the identity of the measured and distributed point and residual sources.

[Record identities](record-identities.tsv) specify the original and distributed SHA-256 of data and process streams. Each `!` in a location selects a member of a nested archive. The integrity checker covers the stored byte stream, including compression for gzip files. The [historical verification receipt](integrated_verification.json) records a prior check. Running `python3 -B verify_pvldb_evidence.py --json PATH` writes a new receipt after the extended tests.

The [third-party notices](../THIRD_PARTY.md) identify the terms for dependencies, data and external software.
