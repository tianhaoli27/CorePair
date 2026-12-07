# Historical evidence

- `CorePair_PVLDB_Artifact.zip` contains the predecessor census, theory witness, stress and capacity drivers, ranked-query evidence, and the physical protection replays.
- `CorePair_Pokec_CrossPlatform_Data.zip` contains the Linux and Windows build and process receipts, Graph Atlas checks, and the nested Tier 2 and earlier data snapshots.

The distributed archives omit manuscript PDFs and LaTeX sources, research proposals, reading notes and candidate studies outside the paper's experiments. The separate superseded implementation tree is also omitted. The two published control-table rows used by the cross-platform auditor are preserved as `audit/paired_timings/published_table5.csv` in the cross-platform archive. The auditor compares those values against the raw process receipts. Solver sources, measured executables, raw measurements and vertex tables retain their original bytes.

Packaging manifests, archive digest locks and archive-level entries in the derived input inventory describe the distributed files. Archived measurement receipts retain the original bundle digests. The current distribution hashes are in [`../provenance/baselines.json`](../provenance/baselines.json). Two inherited Windows memory-guard receipts use a placeholder for the local Python executable path; allocation probes, timing rows and complete vertex tables remain available to the verifier.

Extract the two ZIPs into a scratch directory to run their standalone tools. Keep the cross-platform ZIP intact when passing it as a `--frozen` argument.

Both ZIPs are required by graph preparation and full ledger verification. The Windows binaries and build receipts are inspected as evidence by the offline verifier.
