#pragma once
#include <span>
// All entries refer to canonical sorted vectors for the SAME survivor.
// Outside this row the group IDs retain their original meanings.
struct Counters {
    u64 tests=0, hits=0, postings=0, classes=0, maxrow=0, switched=0;
};
inline void grouped_join(std::span<Entry> row, int slack, std::unordered_set<u64>& keys,
                         Result& out, Counters& counts, vector<size_t>& start) {
    counts.postings+=row.size();
    counts.maxrow=std::max<u64>(counts.maxrow,row.size());
    if(row.size()<2){ counts.classes+=row.size();return; }
    std::sort(row.begin(),row.end(),[](const Entry& a,const Entry& b){
        const auto& x=a.record->unavailable;const auto& y=b.record->unavailable;
        return x.size()!=y.size() ? x.size()>y.size() : x<y;
    });
    start.clear();
    start.push_back(0);
    for(size_t i=1;i<row.size();++i)
        if(row[i-1].record->unavailable!=row[i].record->unavailable)start.push_back(i);
    size_t blocks=start.size();
    counts.classes+=blocks;
    start.push_back(row.size());
    for(size_t i=0;i<blocks;++i){
        const auto& x=*row[start[i]].record;
        for(size_t j=i+1;j<blocks;++j){
            const auto& y=*row[start[j]].record;
            if(x.unavailable.size()+y.unavailable.size()<=size_t(slack)) break;
            ++counts.tests;++out.scans;
            if(!witnesses(x,y,slack))continue;
            for(size_t a=start[i];a<start[i+1];++a)
                for(size_t b=start[j];b<start[j+1];++b){
                    keys.insert(pair_key(row[a].group,row[b].group));
                    ++out.witnesses;++counts.hits;
                }
        }
    }
}

// Limit failed union tests before switching the unprocessed suffix to blocks.
// A completed outer position owns every pair involving it and any later ID.
inline void lazy_join(vector<Entry>& items, int slack, std::unordered_set<u64>& keys,
                      Result& out, Counters& counts, vector<size_t>& start) {
    std::sort(items.begin(),items.end(),[](const Entry& a,const Entry& b){
        return a.record->unavailable.size()>b.record->unavailable.size();
    });
    size_t failed=0;
    for(size_t i=0;i<items.size();++i){
        auto& a=items[i];
        for(size_t j=i+1;j<items.size();++j){
            auto& b=items[j];
            if(a.record->unavailable.size()+b.record->unavailable.size()<=size_t(slack))break;
            ++counts.tests;++out.scans;
            if(witnesses(*a.record,*b.record,slack)){
                ++counts.hits;++out.witnesses;
                keys.insert(pair_key(a.group,b.group));
            } else ++failed;
        }
        if(failed>=items.size() && i+2<items.size()){
            ++counts.switched;
            grouped_join(std::span<Entry>(items).subspan(i+1),slack,keys,out,counts,start);
            return;
        }
    }
}
