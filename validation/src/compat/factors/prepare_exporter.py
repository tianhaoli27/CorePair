#!/usr/bin/env python3
"""Derive an ordered binary factor writer from the implicit solver."""
from pathlib import Path
import argparse
import shutil


def replace_once(source, before, after):
    if source.count(before)!=1:
        raise ValueError(f"Unexpected source at {before!r}")
    return source.replace(before,after)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('engine_dir', type=Path)
    ap.add_argument('build',type=Path)
    args=ap.parse_args()
    args.build.mkdir(parents=True,exist_ok=True)
    source=(args.engine_dir/'paircore_implicit.cpp').read_text()
    begin=source.index('struct Factors {')
    end=source.index('// Full banks',begin)
    source=source[:begin]+'#include "factor_writer.hpp"\n\n'+source[end:]
    substitutions=[
        ('Graph full(std::move(es),n);', 'const auto snapshot=corepair_meta::array_digest(es);\n    Graph full(std::move(es),n);'),
        ('Factors factors(rep==0', 'corepair_meta::BuildGuard guard(std::getenv("PAIRCORE_FACTORS"));\n        Factors factors(rep==0'),
        ('factors.flush();', 'factors.flush(); guard.publish(k,snapshot,factors.nodes_hash,factors.edges_hash);'),
        ('    if (k<1 || bank<0 || reps<1) return 2;',
         '    if (k<1 || bank!=0 || reps!=1 || !std::getenv("PAIRCORE_FACTORS")) {\n'
         '        std::cerr<<"A binary factor index requires the full canonical core bank (0), one run, and PAIRCORE_FACTORS.\\n"; return 2;\n    }'),
        ('if (factors.enabled) factors.members<<edge<<\',\'<<ids[u]<<\',\'<<ids[v]<<\',\'<<group<<\'\\n\';',
                 'if (factors.enabled) factors.edge(u,v,group);'),
        ('        for (int v : sc.fell) {',
             '        if (factors.enabled) factors.single(group,sc.fell);\n        for (int v : sc.fell) {'),
        ('            if (factors.enabled) factors.singles<<group<<\',\'<<ids[v]<<\'\\n\';',''),
        ('                if (factors.enabled) factors.star_losses<<ids[v]<<\',\'<<ids[x]<<\'\\n\';',''),
        ('            if (factors.enabled) for (Arc s : silent_neighbors)\n                factors.star_members<<ids[v]<<\',\'<<silent_token(s.e)<<\'\\n\';',
          '            if (factors.enabled) factors.star(v,silent_neighbors,gone);'),
        ('    for (u64 key : touched) {',
          '    vector<u64> ordered_keys(touched.begin(),touched.end());\n    std::sort(ordered_keys.begin(),ordered_keys.end());\n    vector<int> extra_nodes;\n    for (u64 key : ordered_keys) {\n        extra_nodes.clear();'),
        ('            if (factors.enabled) factors.extra<<i<<\',\'<<j<<\',\'<<ids[v]<<\'\\n\';\n        }',
         '            if (factors.enabled) extra_nodes.push_back(v);\n        }\n        if (factors.enabled) factors.extra(key,extra_nodes);'),
        ('        const auto profiles=build_profiles', '        if (factors.enabled) factors.vertices(g,ids);\n        const auto profiles=build_profiles')
    ]
    for before,after in substitutions:
        source=replace_once(source,before,after)
    source=replace_once(source,'int main(int argc,char** argv) {','int main(int argc,char** argv) try {')
    source=source.rstrip()+' catch (const std::exception& e) {std::cerr<<e.what()<<std::endl;return 2;}\n'
    (args.build/'build_factors.cpp').write_text(source)
    shutil.copy2(args.engine_dir/'corepair_common.hpp',args.build/'corepair_common.hpp')
    for header in ('factor_writer.hpp','index_metadata.hpp','sha256.hpp'):
        shutil.copy2(Path(__file__).parent/header,args.build/header)


if __name__=='__main__':
    main()
