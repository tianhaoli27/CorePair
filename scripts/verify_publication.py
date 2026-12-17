"""Check the exhibit page map, local technical notes and optional article PDF."""
import argparse
import csv
import hashlib
import json
import collections
import re
import subprocess
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / 'checks'


def digest(file):
    with file.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def bib_fields(text):
    entries = {}
    for m in re.finditer(r'@\w+\{([^,]+),', text):
        key = m[1]
        assert key not in entries
        def braced(start):
            depth, end = 1, start
            while depth:
                if text[end] == '{' and text[end-1] != '\\':
                    depth += 1
                elif text[end] == '}' and text[end-1] != '\\':
                    depth -= 1
                end += 1
            return text[start:end-1], end
        _, end = braced(m.end())
        fields = {}
        for f in re.finditer(r'\b(author|title|year|doi)\s*=\s*\{', text[m.end():end-1], re.I):
            value, _ = braced(m.end()+f.end())
            fields[f[1].lower()] = ' '.join(value.split())
        assert {'author', 'title', 'year'} <= fields.keys()
        entries[key] = fields
    return entries


def normalized(text):
    return ''.join(c.lower() for c in unicodedata.normalize('NFKD', text) if c.isalnum())


def verify_article(article, info, citations):
    if digest(article) != info['sha256']:
        raise ValueError('Article PDF digest differs from the publication index')
    proc = subprocess.run(['pdftotext', '-raw', str(article), '-'], capture_output=True, check=True)
    assert not proc.stderr, proc.stderr
    pages = proc.stdout.decode('utf-8').split('\f')
    assert pages[-1] == '' and len(pages)-1 == info['pages']
    body = '\n'.join(pages[:info['body_pages']])
    assert 'ARTIFACT AVAILABILITY' in pages[info['body_pages']-1]
    assert 'REFERENCES' in pages[info['references'][0]-1]
    assert not re.search(r'\?\?|\[\?\]', body)
    refs = {}
    for page in info['references']:
        text = pages[page-1]
        matches = list(re.finditer(r'^\[(\d+)\]\s*', text, re.M))
        for i, m in enumerate(matches):
            number = int(m[1])
            assert number not in refs
            refs[number] = (page, text[m.end():matches[i+1].start() if i+1<len(matches) else len(text)])
    assert list(refs) == list(range(1, info['citation_keys']+1))
    for row in citations:
        page, text = refs[int(row['number'])]
        assert page == int(row['reference_page'])
        if row['doi']:
            assert row['doi'].lower() in re.sub(r'\s+', '', text).lower(), row['key']
        else:
            assert normalized(row['title']) in normalized(text), row['key']
    groups = [tuple(sorted(map(int, re.findall(r'\d+', m[1])))) for m in
              re.finditer(r'\[(\d+(?:\s*,\s*\d+)*)(?:,\s*Lemma\s+\d+)?\]', body)]
    assert len(groups) == info['citation_groups'] and max(map(len, groups)) == info['max_citation_group']
    assert collections.Counter(n for g in groups for n in g) == {int(r['number']): int(r['citation_count']) for r in citations}
    print('Article PDF SHA-256, reference identities, pages and citation counts verified.')
    return collections.Counter(groups)


def verify_sources(sources, info, citations, pdf_groups):
    assert digest(sources) == info['source_package_sha256']
    with zipfile.ZipFile(sources) as z:
        assert z.testzip() is None
        names = [n for n in z.namelist() if not n.endswith('/')]
        assert len(names) == len(set(names))
        bib = z.read('references.bib')
        assert hashlib.sha256(bib).hexdigest() == info['bibliography_sha256']
        fields = bib_fields(bib.decode('utf-8'))
        assert set(fields) == {r['key'] for r in citations}
        for row in citations:
            for field in ('title', 'author', 'year', 'doi'):
                assert row[field] == fields[row['key']].get(field, ''), (row['key'], field)
        number = {r['key']:int(r['number']) for r in citations}
        groups = [tuple(sorted(number[k.strip()] for k in m.split(',')))
                  for n in names if n.endswith('.tex') for m in
                  re.findall(r'\\cite(?:\[[^\]]*\])?\{([^}]+)\}', z.read(n).decode('utf-8'))]
        assert len(groups) == info['article']['citation_groups']
        assert max(map(len, groups)) == info['article']['max_citation_group']
        assert collections.Counter(n for g in groups for n in g) == {int(r['number']): int(r['citation_count']) for r in citations}
        if pdf_groups is not None:
            assert collections.Counter(groups) == pdf_groups
    print('LaTeX archive SHA-256, bibliography fields and citation groups verified.')


def verify(article=None, sources=None):
    info = json.loads((CHECKS / 'publication.json').read_text())
    for key in ('article', 'technical_notes'):
        assert len(bytes.fromhex(info[key]['sha256'])) == 32
    assert digest(ROOT / 'docs/technical_notes.pdf') == info['technical_notes']['sha256']
    assert digest(CHECKS / 'source-code.sha256') == info['sources_sha256']
    assert info['article']['pages'] == 14 and info['technical_notes']['pages'] == 14
    assert info['article']['references'] == [13, 14]
    with (CHECKS / 'citations.tsv').open() as stream:
        citations = list(csv.DictReader(stream, delimiter='\t'))
    assert {int(x['reference_page']) for x in citations} == set(info['article']['references'])
    assert all(int(x['citation_count']) >= 1 for x in citations)
    assert digest(CHECKS / 'citations.tsv') == info['citation_index_sha256']
    assert len(citations) == info['article']['citation_keys']
    assert [int(r['number']) for r in citations] == list(range(1, len(citations)+1))
    assert len({r['key'] for r in citations}) == len(citations)
    assert len({r['evidence_id'] for r in citations}) == len(citations)
    assert all(r['title'] and r['author'] and r['year'] for r in citations)
    with (CHECKS / 'exhibits.csv').open() as stream:
        entries = list(csv.DictReader(stream))
    ids = set()
    for row in entries:
        key = row['display']
        section = info['technical_notes' if key[1] == 'S' else 'article']
        assert int(row['page']) == section['displays'][key]
        assert 1 <= int(row['page']) <= (14 if key[1] == 'S' else 12)
        assert key not in ids
        ids.add(key)
    assert ids == set(info['article']['displays']) | set(info['technical_notes']['displays'])
    with (CHECKS / 'table-cells.tsv').open() as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            key = 'T' + row['table']
            section = info['technical_notes' if key[1] == 'S' else 'article']
            assert int(row['page']) == section['displays'][key]
    print('Technical notes SHA-256 and page index verified for', len(ids), 'exhibits.')
    pdf_groups = verify_article(article, info['article'], citations) if article is not None else None
    if sources is not None:
        verify_sources(sources, info, citations, pdf_groups)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('article', nargs='?', type=Path, help='Article PDF to authenticate')
    parser.add_argument('--sources', type=Path, help='LaTeX archive to authenticate')
    args = parser.parse_args()
    verify(args.article, args.sources)
