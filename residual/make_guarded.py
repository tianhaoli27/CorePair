#!/usr/bin/env python3
"""Generate the RCA upper-bound variant, preserving the original measured source."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
def guarded():
    src=(HERE/"residual_corona.cpp").read_text()
    old='''    vector<vector<int>> original_posts(reuse?g.n:0);
    if(reuse)
        for(int j=0;j<int(ix.groups.size());++j)
            for(const Record& rec:ix.groups[j].boundary) original_posts[rec.node].push_back(j);'''
    new='''    // First-order support lengths certify an unchanged residual result
    // whenever both original postings fit in the surviving slack.
    struct Posting {int group, missing;};
    vector<vector<Posting>> original_posts(reuse?g.n:0);
    if(reuse) {
        for(int j=0;j<int(ix.groups.size());++j)
            for(const Record& rec:ix.groups[j].boundary)
                original_posts[rec.node].push_back({j,int(rec.unavailable.size())});
        for(auto& row:original_posts)
            std::sort(row.begin(),row.end(),[](Posting a,Posting b){return a.missing>b.missing;});
    }'''
    assert src.count(old)==1
    src=src.replace(old,new)
    old='''            // Unchanged conditional single-edge outcomes need no materialization.
            // This is only a co-occurrence filter: no slack/union/witness tests.
            for(const Record& rec:first.boundary)
                for(int j:original_posts[rec.node]) {
                    if(j<=i || seen_ix[j]==i) continue;
                    seen_ix[j]=i;add_active(j);
                }'''
    new='''            // Descending length is a conservative bound, not the union test.
            // All admitted candidates still undergo residual class aggregation.
            for(const Record& rec:first.boundary) {
                const int room=g.degree(rec.node)-k-int(rec.unavailable.size());
                for(auto post:original_posts[rec.node]) {
                    if(post.missing<=room) break;
                    const int j=post.group;
                    if(j<=i || seen_ix[j]==i) continue;
                    seen_ix[j]=i;add_active(j);
                }
            }'''
    assert src.count(old)==1
    return src.replace(old,new)
if __name__=="__main__":
    (HERE/"residual_guarded.cpp").write_text(guarded())
