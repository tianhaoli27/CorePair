"""Build the native core side of the directed comparison without a Git checkout."""
from pathlib import Path
import hashlib,subprocess as sp,json,sys
root=Path(__file__).resolve().parents[1]
def check_inputs():
    """Authenticate the 19 distributed source files, including the complete pinned notice."""
    records=json.loads((root/'recursive/scripts/local_hashes.json').read_text())
    if len(records)!=19:raise ValueError('Unexpected local manifest size')
    for key,digest in records.items():
        data=(root/key).read_bytes()
        if key=='THIRD_PARTY.md':
            marker=b'\n## Additional reproducibility inputs\n'
            if data.count(marker)!=1:raise ValueError('Missing notice boundary')
            data=data.split(marker,1)[0]
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(key)
    print('Verified 19 pinned inputs including the attribution text.')

if __name__=='__main__':
    check_inputs()
    out=Path(sys.argv[1]).resolve()
    gen=out/'generated';gen.mkdir()
    sp.run([sys.executable,'-B',root/'factors/prepare_exporter.py',root/'stress/engines',gen/'export'],check=True)
    code=(gen/'export/build_factors.cpp').read_text().split('int main(int argc,char** argv)')[0]
    (gen/'export_core.inc').write_text(code.replace('#include "corepair_common.hpp"',''))
    sp.run(['g++','-O3','-DNDEBUG','-std=c++20','-iquote',root/'residual/pinned','-I',root,'-I',root/'factors','-I',gen,root/'recursive/src/native.cpp','-lcrypto','-o',out/'work/bin/native'],check=True)
