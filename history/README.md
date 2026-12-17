# Measurement snapshots

- [Census inputs](CorePair_PVLDB_Artifact.zip) contain the census, theoretical examples, stress and capacity drivers, ranking queries and protection replays.
- [Cross-platform records](CorePair_Pokec_CrossPlatform_Data.zip) contain Linux and Windows build and process receipts, Graph Atlas checks, and the nested layout and serial data snapshots.

Use a fresh directory to unpack the census inputs. Pass the cross-platform ZIP intact to its verifier. The verification reads Windows binaries as data. It runs no Windows executables.

```bash
W=$(mktemp -d)
unzip -q history/CorePair_PVLDB_Artifact.zip -d "$W"
python3 -B "$W/CorePair_PVLDB_Artifact/verify_pvldb_evidence.py" --pinned "$PWD/history/CorePair_Pokec_CrossPlatform_Data.zip"
```

The [measurement index](../provenance/record-identities.tsv) pairs input digests with the distributed measurement records. Portable path labels replace private paths in launch metadata. Method names identify the original explicit, shell-pruned and implicit runs. The Windows table extracts retain the measurement rows referenced by the timing checks.

Five inner manifests cover all ZIP members. [Bundle and solver identities](../provenance/baselines.json) bind the verifier to the distributed inputs. Measured binary digests, answer fingerprints, run order and observations remain associated with their original cohorts. The low-level comparison in `audit/paired_timings/published_table5.csv` concerns the historical platform controls. The current [exhibit index](../EXHIBITS.md) identifies the article tables.
