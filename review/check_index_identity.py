"""Check the two resident readers, unchanged v1 arrays, legacy index migration and transactional output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'factors'))
from bind_v1 import bind, file_hash

def require(ok, message):
    if not ok: raise ValueError(message)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for flag in ('builder','weighted-file','session','scratch'):
        ap.add_argument('--'+flag,type=Path,required=True)
    args=ap.parse_args()
    ref=json.loads((ROOT/'review/legacy_identity_fixture.json').read_text())
    with tempfile.TemporaryDirectory(dir=args.scratch) as folder:
        work=Path(folder); graph=work/'diamond.u32'; index=work/'index'
        graph.write_bytes(b''.join(struct.pack('<II',*e) for e in [(0,1),(0,2),(0,3),(1,2),(2,3)]))
        require(file_hash(graph)==ref['original_graph_sha256'],'fixture graph')
        env=dict(os.environ,PAIRCORE_FACTORS=str(index))
        env.pop('PAIRCORE_EXPECT_SNAPSHOT_SHA256',None)
        subprocess.run([args.builder,graph,'2','0','71','indexstar','1'],env=env,capture_output=True,check=True)
        require({p.stem:file_hash(p) for p in index.glob('*.bin')}=={k:v['sha256'] for k,v in ref['files'].items()},
                'one or more legacy arrays changed')
        original=(index/'index.meta').read_bytes()
        data=(work/'w.u32'); data.write_bytes(struct.pack('<5I',11,13,17,19,23))
        plan=work/'q.txt';plan.write_text('full unit 0 0 -\n')
        csv_path=work/'answer.csv'
        def readers(ok, *, k=2, snapshot=None, strict=False):
            checked_env=dict(env)
            checked_env["PAIRCORE_VERIFY_SHA256"]="1" if strict else "0"
            if snapshot: checked_env['PAIRCORE_EXPECT_SNAPSHOT_SHA256']=snapshot
            for cmd in ([args.weighted_file,'resident',index,str(k),data,csv_path],
                        [args.session,'C',index,str(k),plan,'0']):
                q=subprocess.run(cmd,env=checked_env,capture_output=True)
                require((q.returncode==0)==ok,str(cmd[1])+': '+q.stderr.decode())
        readers(True,snapshot=file_hash(graph)); readers(False,k=1); readers(False,snapshot='a'*64)
        desc=index/'index.meta'
        fields=original.decode().splitlines()[0].split()
        for position,value in ((1,'2'),(3,'9'),(4,'99'),(6,'a'*64),(7,'b'*64)):
            changed=fields.copy();changed[position]=value
            body=' '.join(changed).encode();desc.write_bytes(body+b'\n'+hashlib.sha256(body).hexdigest().encode()+b'\n')
            readers(False,strict=position in (6,7))
        desc.write_bytes(original.replace(b'CorePairFactors',b'corepairFactors',1));readers(False)
        desc.write_bytes(original)
        (index/'.building').mkdir();readers(False);(index/'.building').rmdir()
        for name,offset in [('nodes',-4),('edges',0)]:
            path=index/(name+'.bin'); before=path.read_bytes(); changed=bytearray(before)
            changed[offset]^=4
            path.write_bytes(changed); readers(False,strict=True); path.write_bytes(before)
        for path in sorted(index.glob('*.bin')):
            before=path.read_bytes();path.write_bytes(before+b'\0');readers(False);path.write_bytes(before)
        # Break an interior offset while retaining the exact payload length and terminal offset.
        off=index/'single_off.bin';before=off.read_bytes()
        if len(before)>=24:
            off.write_bytes(before[:8]+struct.pack('<Q',2**64-1)+before[16:]);readers(False);off.write_bytes(before)
        # Short descriptors from earlier v1 writers still open under both integrity modes.
        legacy=' '.join(fields[:8]).encode()
        desc.write_bytes(legacy+b'\n'+hashlib.sha256(legacy).hexdigest().encode()+b'\n')
        readers(True);readers(True,strict=True)
        desc.unlink();readers(False)
        bind(index,ROOT/'review/legacy_identity_fixture.json',graph)
        require(desc.read_bytes()==original,'legacy import descriptor')
        readers(True)
        # A failed atomic commit preserves an existing target (including its contents).
        output=work/'occupied.csv';output.mkdir();(output/'sentinel').write_text('preserve')
        for mode,path in [('direct',graph),('resident',index)]:
            q=subprocess.run([args.weighted_file,mode,path,'2',data,output],capture_output=True,env=env)
            require(q.returncode!=0 and (output/'sentinel').read_text()=='preserve','atomic rename failure')
            require(not list(work.glob('.corepair-csv-*')),'unclean output staging directory')
        # Force the stream to fail mid-export. Keep the completed file for readers.
        if os.name=='posix':
            import resource, signal
            def restrict_writes():
                signal.signal(signal.SIGXFSZ,signal.SIG_IGN)
                resource.setrlimit(resource.RLIMIT_FSIZE,(32,32))
            old=csv_path.read_bytes()
            for mode,path in [('direct',graph),('resident',index)]:
                q=subprocess.run([args.weighted_file,mode,path,'2',data,csv_path],env=env,
                                 capture_output=True,preexec_fn=restrict_writes)
                require(q.returncode!=0 and csv_path.read_bytes()==old,'short CSV write replaced previous result')
                require(not list(work.glob('.corepair-csv-*')),'unclean staging after short write')
        print(json.dumps(dict(reference_arrays_byte_identical=13,legacy_manifest_import='passed',
                              readers=['weighted_file resident','session C'], wrong_k='rejected',
                              wrong_snapshot='rejected',wrong_dimensions='rejected',all_13_lengths='checked',
                              strict_directory_byte_changes='rejected',legacy_short_descriptor='passed',unsupported_layout='rejected',
                              changed_identity_or_directory='rejected',incomplete_build='rejected',
                              atomic_commit_failure_preserved_destination='passed'),sort_keys=True))
if __name__=='__main__': main()
