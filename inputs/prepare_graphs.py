#!/usr/bin/env python3
"""Fetch or accept the published SNAP files and reproduce the exact benchmark graphs."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SPECS = {x['dataset']: x for x in json.loads((HERE/'datasets.json').read_text())}

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def check_graph(folder, spec):
    for name, key in [('graph.u32','edge_file_sha256'),('graph.ids.u32','id_file_sha256')]:
        if sha(folder/name) != spec[key]:
            raise ValueError('Normalized bytes differ: ' + str(folder/name))

def get_source(folder, s):
    folder.mkdir(parents=True,exist_ok=True)
    dest = folder/s['source_name']
    if not dest.exists():
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
            temp = Path(f.name)
            try:
                with urllib.request.urlopen(s['url'],timeout=60) as response:
                    shutil.copyfileobj(response,f)
                f.flush()
                if sha(temp)!=s['compressed_sha256']:
                    raise ValueError('Downloaded bytes differ: '+s['dataset'])
                temp.replace(dest)
            finally:
                temp.unlink(missing_ok=True)
    if sha(dest)!=s['compressed_sha256']:
        raise ValueError('Compressed source checksum mismatch: '+str(dest))

def install(older, frozen, build):
    manifest=json.loads((ROOT/'provenance/baselines.json').read_text())
    expected={Path(s['path']).name:s['sha256'] for s in manifest['predecessor_files']}
    for p,n in [(older,'CorePair_PVLDB_Artifact.zip'),(frozen,'CorePair_Pokec_CrossPlatform_Data.zip')]:
        if sha(p)!=expected[n]:
            raise ValueError('Unexpected predecessor bytes: '+str(p))
    build.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(older) as z:
        for base in ['normalize_inputs.py','run_guarded.py','fetch_inputs.py']:
            (build/base).write_bytes(z.read('CorePair_PVLDB_Artifact/scale/'+base))
    sys.path.insert(0,str(build))
    module=importlib.import_module('normalize_inputs')
    module.install_frozen(frozen,build)
    return module

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,required=True,help='Directory for graphs/, tools/, logs/ and optional source files')
    p.add_argument('--sources',type=Path,help='Directory for original .gz files; existing verified files are reused')
    p.add_argument('--prior-artifact',type=Path,default=ROOT/'history/CorePair_PVLDB_Artifact.zip')
    p.add_argument('--frozen',type=Path,default=ROOT/'history/CorePair_Pokec_CrossPlatform_Data.zip')
    p.add_argument('datasets',nargs='+',choices=sorted(SPECS))
    a=p.parse_args();work=a.work.resolve();sources=(a.sources or work/'sources').resolve()
    build=work/'tools';graphs=work/'graphs';logs=work/'logs'
    graphs.mkdir(parents=True,exist_ok=True)
    module=install(a.prior_artifact,a.frozen,build)
    for name in dict.fromkeys(a.datasets):
        d=SPECS[name];target=graphs/name
        if not target.exists():
            get_source(sources,d)
            module.CONFIG[name]=(d['source_name'],d['source_rows_cap'],d['vertices'],d['undirected_edges'],d['edge_file_sha256'])
            with tempfile.TemporaryDirectory(dir=graphs) as tmp:
                module.normalize(name,sources,Path(tmp),build,logs)
                check_graph(Path(tmp)/name,d)
                (Path(tmp)/name).rename(target)
        check_graph(target,d)
        print(f'{name}: {target / "graph.u32"}',flush=True)
if __name__=='__main__':
    main()
