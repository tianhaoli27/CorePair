"""Attach a checked snapshot identity to unchanged v1 factor arrays."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory

WIDTHS = {"nodes": 4, "degrees": 4, "edges": 12, "single_off": 8, "single_v": 4,
          "extra_keys": 8, "extra_off": 8, "extra_v": 4, "star_center": 4,
          "star_member_off": 8, "star_member": 4, "star_loss_off": 8, "star_loss": 4}

def file_hash(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()

def bind(root, manifest, snapshot=None):
    meta = json.loads(manifest.read_text())
    graph_hash = meta["original_graph_sha256"]
    if (not re.fullmatch("[0-9a-f]{64}", graph_hash) or type(meta["k"]) is not int or meta["k"] < 1
            or set(meta["files"]) != set(WIDTHS) or (snapshot and file_hash(snapshot) != graph_hash)):
        raise ValueError("Invalid legacy manifest or wrong snapshot")
    lock = root/".building"
    lock.mkdir()
    try:
        for name, width in WIDTHS.items():
            entry = meta["files"][name]
            path = root/(name + ".bin")
            if (path.stat().st_size != entry["bytes"] or entry["bytes"] != width * entry["records"]
                    or file_hash(path) != entry["sha256"]):
                raise ValueError("Factor bytes disagree with manifest: " + name)
        files = meta["files"]
        if meta["n"] != files["nodes"]["records"] or meta["m"] != files["edges"]["records"]:
            raise ValueError("Factor dimensions disagree with manifest")
        record = "CorePairFactors 1 {} {} {} {} {} {}".format(
            meta["k"], meta["n"], meta["m"], graph_hash, files["nodes"]["sha256"], files["edges"]["sha256"])
        legacy = record
        record += " " + " ".join(str(files[name]["bytes"]) for name in WIDTHS)
        body = (record + "\n" + hashlib.sha256(record.encode()).hexdigest() + "\n").encode()
        target = root/"index.meta"
        old_body = (legacy + "\n" + hashlib.sha256(legacy.encode()).hexdigest() + "\n").encode()
        if target.exists() and target.read_bytes() not in (body, old_body):
            raise ValueError("Existing identity differs from this manifest")
        with TemporaryDirectory(dir=lock) as private:
            candidate = Path(private)/"descriptor"
            candidate.write_bytes(body)
            os.replace(candidate, target)
    finally:
        lock.rmdir()

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("index", type=Path)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("--snapshot", type=Path, help="Also verify the normalized input bytes")
    args = ap.parse_args()
    bind(args.index, args.manifest, args.snapshot)
