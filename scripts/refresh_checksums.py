#!/usr/bin/env python3
"""Refresh the repository checksum lists from the Git index."""
import argparse
import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CHECKSUM_LISTS = ("SHA256SUMS", "MANIFEST.sha256")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the lists without writing")
    args = parser.parse_args()
    raw = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=ROOT)
    entries = {}
    for row in raw.decode("utf-8").split("\0")[:-1]:
        metadata, name = row.split("\t", 1)
        mode, blob, stage = metadata.split()
        if name in CHECKSUM_LISTS:
            continue
        if mode not in {"100644", "100755"} or stage != "0" or "\n" in name or "\\" in name:
            raise ValueError(f"Expected a regular staged payload with a portable name: {name}")
        entries[name] = blob
    if not entries:
        raise ValueError("No staged payload files")
    lines = []
    for name, blob in sorted(entries.items()):
        content = subprocess.check_output(["git", "cat-file", "blob", blob], cwd=ROOT)
        lines.append(f"{hashlib.sha256(content).hexdigest()}  {name}\n")
    encoded = "".join(lines).encode("utf-8")
    for name in CHECKSUM_LISTS:
        path = ROOT / name
        if args.check:
            if path.read_bytes() != encoded:
                raise ValueError(f"{name} does not match the staged payloads")
        else:
            path.write_bytes(encoded)
    print(f"{'Verified' if args.check else 'Recorded'} SHA-256 for {len(lines)} payload files.")


if __name__ == "__main__":
    main()
