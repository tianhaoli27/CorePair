"""Validate the registered sources and the measurement cohorts without running a timing trial."""
from stage_sampling import ROOT as R,stage
from build_native_local import check_inputs
from identities import verify_records
from pathlib import Path
import csv,sys,os,hashlib,json,collections,re,subprocess as sp,tempfile,zipfile,shutil,io,itertools
if not __debug__:sys.exit('Python assertions must be enabled')
sys.path.insert(0,str(R))
from verify_pvldb_evidence import verify_manifest,verify_recorded_manifest
def py(*args,cwd=R):sp.run([sys.executable,'-B',*args],cwd=cwd,check=True)
def sha(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def tab(f,sep='\t'):
    with (R/f).open(encoding='utf-8-sig') as t:return list(csv.DictReader(t,delimiter=sep))
def lines(f):return [json.loads(x) for x in (R/f).read_text().splitlines() if x]
def manifest():
    count=verify_manifest()
    base=json.loads((R/'provenance/baselines.json').read_text())
    total=0
    for file in base['predecessor_files']:
        p=R/file['path']
        assert sha(p)==file['sha256']
        total+=verify_recorded_manifest(p)
    assert total==base['historical_archive_manifests']
    for data in base['pinned_solver_sources']:assert sha(R/data['path'])==data['sha256']
    print('SHA-256:',count,'files and',total,'nested manifests')
    fragments=0
    for line in (R/'checks/source-code.sha256').read_text().splitlines():
        h,name=line.split()
        if name.startswith('table') and '/' not in name:name='tables/'+name
        if name in ['bank_sweep.tex','technical_notes.tex']:name='docs/tex/'+name
        if name.startswith(('algorithms/','figures/','tables/','docs/tex/','sampling/')):
            assert sha(R/name)==h,name
            fragments+=1
    assert fragments==25
    print('Article fragments:',fragments)
    raw=tab('checks/raw-sources.tsv')
    for r in raw:
        name=r['path'];p=R/name
        if name.startswith('sampling/reference/'):
            p=R/'validation/results'/('raw' if p.suffix=='.jsonl' else 'processed')/p.name
        assert sha(p)==r['distributed_sha256'],name
    print('Input mappings:',len(raw),'including shared paths.')
def supports():
    g=collections.defaultdict(set);refs=set()
    for n,sz in [('D',600),('D2',240)]:
        m=lines('validation/results/raw/'+n+'.jsonl')
        assert sum(z['rep']!='ref' for z in m)==sz
        for r in m:
            assert r['status']==0
            case=r['g'],r['k'],r['bank']
            if r['rep']=='ref':
                assert case not in refs;refs.add(case);continue
            cell=case,r['rep'],r['exe'],r['rule']
            assert r['block'] not in g[cell];g[cell].add(r['block'])
    assert len(refs)==7 and len(g)==168 and all(v==set(range(5)) for v in g.values())
    assert len(tab('validation/results/processed/D_cells.csv',','))==len(g)
    print('Controlled cells:',len(g),'scored processes:',sum(map(len,g.values())),'unscored references:',len(refs))
    assert (R/'validation/results/raw/triple.csv').read_bytes()==(R/'recursive/results/fig-a-trace.csv').read_bytes()
    x=tab('recursive/results/fig-a-trace.csv',',')
    assert [(r['a'],r['b'],r['root_R0'],r['lost_rows']) for r in x]==[('4369','-1','1','1'),('4370','-1','1','1'),('4368','-1','1','0'),('4369','4368','1','1'),('4370','4368','0','2')]
    # Check the four vertices and the two deletions of Figure 2.
    E={(0,1),(0,2),(0,3),(1,2),(2,3)}
    def survivors(drop):
        v=set(range(4))
        while True:
            keep={x for x in v if sum(x in e and set(e)<=v for e in E-drop)>=2}
            if keep==v:return keep
            v=keep
    e,f=(1,2),(2,3)
    assert survivors({e})=={0,2,3} and survivors({f})=={0,1,2} and not survivors({e,f})
    assert subprocess_bytes('checks/figure1.py')==(R/'checks/figure1.json').read_bytes()
def subprocess_bytes(name):return sp.check_output([sys.executable,'-B',R/name],cwd=R)
def index():
    ledger=tab('checks/claim-evidence.csv',',')
    info=json.loads((R/'checks/publication.json').read_text())
    spec=info['ledger']; citations=tab('checks/citations.tsv')
    expected={f'CP{i:04d}' for a,b in spec['noncitation_id_ranges'] for i in range(a,b+1)}
    citation_ids={r['evidence_id'] for r in citations}
    assert len(citation_ids)==len(citations) and not expected & citation_ids
    ids=[r['id'] for r in ledger]
    assert ids==sorted(expected | citation_ids) and len(ids)==len(set(ids))
    assert collections.Counter(r['kind'] for r in ledger)==spec['kind_counts']
    assert sha(R/'checks/claim-evidence.csv')==spec['claim_sha256']
    assert sha(R/'checks/ledger-links.csv')==spec['links_sha256']
    by_id={r['id']:r for r in ledger}
    assert {r['id'] for r in ledger if r['kind']=='Citation'}==citation_ids
    for c in citations:
        row=by_id[c['evidence_id']]
        assert (row['statement'],row['selection'],row['locus'],row['page'],row['value'])==(c['key'],c['key'],'['+c['number']+']',c['reference_page'],c['citation_count'])
    for row in ledger:
        for field in ('evidence','validation','selection'):
            for ref in re.findall(r'\bCP\d{4}\b',row[field]):assert ref in by_id,ref
    assert len(tab('checks/abstract-evidence.tsv'))==12 and len(tab('checks/measurements.tsv'))==126
    assert len(tab('checks/table-source-checks.tsv'))==284
    assert len(citations)==info['article']['citation_keys']
    links=tab('checks/ledger-links.csv',',')
    assert [r['id'] for r in links]==ids
    for r in links:
        assert (r['kind'],r['page'])==(by_id[r['id']]['kind'],by_id[r['id']]['page'])
        for p in r['local_files'].split('|'):assert (R/p).is_file(),p
    ex=tab('checks/exhibits.csv',',')
    assert {x['display'] for x in ex}=={prefix+str(i+1) for prefix,num in [('F',8),('T',9),('FS',3),('TS',25)] for i in range(num)}
    for r in ex:
        for f in ['evidence','source','expected_file']:
            for k in r[f].split('|'):
                p,_,entry=k.partition('!')
                assert (R/p).is_file(),p
                if entry:
                    with zipfile.ZipFile(R/p) as z:assert entry in z.namelist(),entry
    print('Ledger links:',len(ledger),'exhibits:',len(ex))
def main():
    manifest();verify_records();check_inputs();index();supports()
    py('local_join/summarize.py')
    for src, dst in [('tables/gsrows.tex', 'tables/gsrows.tex'),
                     ('tables/localrows.tex', 'docs/tex/localrows.tex'),
                     ('CorePair_Technical_Notes.pdf', 'docs/technical_notes.pdf')]:
        assert sha(R/'local_join'/src) == sha(R/dst), dst
    for p in ['scripts/verify_publication.py','scripts/check_current.py','scripts/verify_grid.py','scripts/tables.py','scripts/verify_controls.py','review/verify_measurements.py','point_lookup/verify.py']:
        py(p)
    py('protection/policy_scope.py','--check')
    py('recursive/scripts/verify_results.py')
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp)
        py('recursive/scripts/analyze.py','--out',t/'derived')
        files=sorted((t/'derived').glob('*.csv'))
        assert files
        for p in files:
            assert p.read_bytes()==(R/'recursive/results'/p.name).read_bytes(),p.name
        print('View summaries matched:',len(files))
        for n in ('process','dec_stats'):py('validation/scripts/'+n+'.py','--check')
        stage(t/'sampling')
        for n in ('process','verify','table'):py(t/'sampling/scripts'/(n+'.py'),'--check')
    print('Level 1 passed. Figure rendering is a separate reproducibility check.')
if __name__=='__main__':main()
