#pragma once
#include "pairs.hpp"
namespace pilot {
using namespace wf;
struct Decision {
    U64 upper = 0;
    U64 cost = 0;
    bool open = false;
};
struct Seen {
    vector<U64> data;
    explicit Seen(size_t size):data((size+63)/64) {}
    bool test_and_add(unsigned value) {
        auto& word=data[value>>6];
        U64 bit=U64(1)<<(value&63); bool seen=(word&bit)!=0;
        word|=bit;
        return seen;
    }
};
// Called once, after a dictionary-free profile and before any key is discovered.
// An equal nonempty exit vector repeats its minimum, maximum and length.
// This is an upper bound on redundant active inputs, not a merging criterion.
inline U64 ceiling(const Factors& f) {
    Seen lo(f.n),hi(f.n),n(f.n+1);
    U64 hits=0;
    for(const auto& v:f.single) {
        bool left=lo.test_and_add(v.front());
        bool right=hi.test_and_add(v.back());
        bool len=n.test_and_add(v.size());
        hits+=left&&right&&len;
    }
    return hits;
}
inline bool empty_residual(const System& s,int e,const Ints& exits) {
    for(int w:s.byinput[e]) {
        auto id=s.ws[w];
        if(!has(exits,s.clauses[id.clause].row) &&
           (id.dep<0||!has(exits,id.dep)))return false;
    }
    return true;
}
// Compact after the profile so the probe never depends on an arc-order sample.
// Accept a merge only with empty residual sets and exact equality of all exits.
inline void compact(Builder& b) {
    auto& f=b.index;
    const int A=f.single.size();
    Ints keep(A,-1);
    std::map<Ints,int> by_exit;
    int retained=0;
    for(int g=0;g<A;++g) {
        int e=b.representatives[g];
        auto& rows=f.single[g];
        if(empty_residual(b.s,e,rows)) {
            auto [entry,fresh]=by_exit.try_emplace(rows,retained);
            if(!fresh) {
                f.group[e]=entry->second; ++b.stats.class_members;
                b.stats.singleton_rows-=rows.size();
                continue;
            }
        } else ++b.stats.nscar;
        keep[g]=retained;
        f.group[e]=retained;
        if(retained<g) {
            f.single[retained]=std::move(rows);
            b.representatives[retained]=e;
        }
        ++retained;
    }
    f.single.resize(retained); b.representatives.resize(retained);
    if(A!=retained)for(auto& p:b.postings) {
        size_t dst=0;
        for(size_t j=0;j<p.size();++j) {
            int k=keep[p[j].group];
            if(k<0){b.stats.boundary_entries-=p[j].lost.size();continue;}
            p[j].group=k;
            if(dst!=j)p[dst]=std::move(p[j]);
            ++dst;
        }
        p.resize(dst);
    }
    b.stats.groups=b.active_classes=retained; b.dictionary_keys=by_exit.size();
}
enum class Mode { Plain, Bit, Adaptive, Force };
inline Decision profile(Builder& b,const vector<U32>& weights,Mode mode) {
    if(!b.s.extra_inputs.empty())throw std::logic_error("one-input witnesses required");
    b.implicit=true;
    b.grouped=(mode==Mode::Bit);
    b.only_empty_scar=true;
    b.quiet.assign(b.s.m,0);
    b.profile(weights);
    Decision d;
    if(mode==Mode::Adaptive||mode==Mode::Force) {
        auto start=now();
        d.upper=ceiling(b.index);
        d.open=mode==Mode::Force||(b.active_inputs&&16*d.upper>=b.active_inputs);
        d.cost=now()-start;
        if(d.open)compact(b);
    }
    return d;
}
} // namespace pilot

