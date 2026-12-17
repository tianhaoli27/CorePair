#pragma once
#include "gate.hpp"
#include <cmath>
#include <random>
namespace cost {
using namespace pilot;
struct Estimate {
    U64 sampled=0,duplicates=0,partners=0,group=0,gate=0,budget=0,duration_ns=0;
    double saved=0;
    bool cutoff=false,open=false;
};
struct Stop {};
// Count row IDs, postings, candidate keys and binary searches in common work units.
// No group dictionary, no all-input signature test, no peels during the probe.
struct Probe {
    const Builder& b;
    const System& s;
    const Factors& f;
    Estimate& z;
    explicit Probe(const Builder& b,Estimate& z):b(b),s(b.s),f(b.index),z(z) {}
    void spend(U64 cost=1) {
        z.gate+=cost;
        if(z.gate>z.budget)throw Stop{};
    }
    bool empty(int i) {
        const auto& rows=f.single[i];
        for(int w:s.byinput[b.representatives[i]]) {
            const auto& id=s.ws[w];
            spend(1+2*std::bit_width(rows.size()));
            if(!has(rows,s.clauses[id.clause].row)&&(id.dep<0||!has(rows,id.dep)))return false;
        }
        return true;
    }
    // Every active one-step input first disables a tight clause at one of its lost rows.
    // An earlier, equal, empty-residual input can therefore be found locally.
    bool duplicate(int i) {
        if(i==0||!empty(i))return false;
        const auto& rows=f.single[i];
        for(int r:rows) {
            spend(1+std::bit_width(s.clauses.size()));
            auto c=std::lower_bound(s.clauses.begin(),s.clauses.end(),r,
                                   [](const Clause& q,int r){return q.row<r;});
            for(;c!=s.clauses.end()&&c->row==r;++c) {
                spend();
                if(c->need!=1||c->end!=c->begin+1)continue;
                int j=f.group[s.ws[c->begin].input];
                if(j<0||j>=i||f.single[j].size()!=rows.size())continue;
                spend(rows.size());
                if(f.single[j]==rows && empty(j))return true;
            }
        }
        return false;
    }
    void dedup(Ints& list) {
        spend(list.size()*std::bit_width(list.size()));
        std::sort(list.begin(),list.end());
        list.erase(std::unique(list.begin(),list.end()),list.end());
    }
    double reduction(int i) {
        if(!duplicate(i))return 0;
        ++z.duplicates;
        const auto& rows=f.single[i];Ints clauses,active,quiet;
        // For an empty residual only recursive dependencies can kill surviving witnesses.
        for(int r:rows)for(int w:s.bydep[r]) {
            spend(1+std::bit_width(rows.size()));
            int c=s.ws[w].clause;
            if(!has(rows,s.clauses[c].row))clauses.push_back(c);
        }
        dedup(clauses);
        for(int c:clauses) {
            const auto& p=b.postings[c];
            auto row=s.clauses[c];int room=row.end-row.begin-row.need;
            spend(1+std::bit_width(p.size()));
            auto self=std::lower_bound(p.begin(),p.end(),i,[](const Rec& a,int id){return a.group<id;});
            if(self==p.end()||self->group!=i)throw std::logic_error("missing sampled posting");
            for(const auto& other:p) {
                spend();
                if(i==other.group||int(self->lost.size()+other.lost.size())<=room)continue;
                spend(self->lost.size()+other.lost.size());
                if(Builder::covers(*self,other,room))active.push_back(other.group);
            }
            if(int(self->lost.size())==room)for(int w=row.begin;w<row.end;++w) {
                spend(1+std::bit_width(self->lost.size()));
                int e=s.ws[w].input;
                if(b.quiet[e]&&!has(self->lost,w))quiet.push_back(e);
            }
        }
        dedup(active);dedup(quiet);
        z.partners+=active.size()+quiet.size();
        // Two active endpoints share a key. Assign one half to each endpoint.
        double score=double(quiet.size())*(1+rows.size());
        for(int j:active)score+=0.5*(1+rows.size()+f.single[j].size());
        return score;
    }
    void decide() {
        U64 A=b.active_inputs;
        if(A<2)return;
        U64 lg=std::bit_width(A),h=std::min<U64>(A-1,std::ceil(std::sqrt(double(A))));
        z.group=A*lg+2*b.stats.singleton_rows+b.stats.boundary_entries+s.clauses.size();
        z.budget=h*lg*lg*lg;
        std::mt19937_64 rng(7117);
        try{
            for(U64 q=0;q<h;++q){
                U64 lo=q*A/h,hi=(q+1)*A/h;
                int id=std::uniform_int_distribution<U64>(lo,hi-1)(rng);
                ++z.sampled;spend();
                z.saved+=(hi-lo)*reduction(id);
            }
            z.open=z.saved>z.group+z.gate;
        }catch(const Stop&){z.cutoff=true;z.open=false;}
    }
};
inline Estimate choose(Builder& b,const vector<U32>& weights,const string& name) {
    Estimate z;
    if(name=="BIT")profile(b,weights,Mode::Bit);
    else if(name=="NONE"||name=="COST"){
        profile(b,weights,Mode::Plain);
        if(name=="COST"){
            auto t=now();
            Probe(b,z).decide();
            z.duration_ns=now()-t;
            if(z.open)compact(b);
        }
    } else throw std::invalid_argument("method");
    return z;
}
}

