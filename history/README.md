# Historical evidence

- `CorePair_PVLDB_Artifact.zip` contains the predecessor census, theory witness, stress and capacity drivers, ranked-query evidence, and the physical protection replays.
- `CorePair_Pokec_CrossPlatform_Data.zip` contains the Linux and Windows build and process receipts, Graph Atlas checks, and the nested Tier 2 and earlier data and manuscript snapshots.
- `v10_implementation/` records the earlier implementation for source comparison. The current build reads the source in the research module directories.

The GitHub copies omit draft compute-allocation proposals and their rendering scripts. Two Windows memory-guard receipts use a placeholder for the local Python executable path. The packaging manifests and archive-level checksum references reflect these changes. The Windows verification still checks the original source bytes, executable bytes, allocation probes, solver counters, timing rows, and complete vertex tables. Archived receipts under provenance and raw results may identify older source bundles by their original digests. The current distribution hashes are in [`../provenance/baselines.json`](../provenance/baselines.json).

Extract the two ZIPs into a scratch directory to run their standalone tools. Keep the cross-platform ZIP intact when passing it as a `--frozen` argument.

The clone carries both ZIPs so that graph preparation and full ledger verification can run with their original paths. The v10 source comparison and historical manuscript snapshots are supplementary context. The Windows binaries and build receipts are inspected as evidence by the offline verifier.
