#pragma once
#include "pairs.hpp"
namespace wf {
struct WidthStats{U64 single_tests=0,active_quiet_tests=0,quiet_pair_tests=0,witness_checks=0,active_inputs=0,max_width=0;};
class WitnessBodies {
    const System& s;CSR extra;
public:
    WitnessBodies(const System& input,WidthStats& stats):s(input){
        if(!s.extra_inputs.empty()){
            vector<std::pair<int,int>> pairs;pairs.reserve(s.extra_inputs.size());
            for(auto [e,w]:s.extra_inputs)pairs.emplace_back(w,e);
            extra=CSR(s.ws.size(),pairs);
        }
        for(int w=0;w<int(s.ws.size());++w){
            U64 width=(s.ws[w].input>=0)+(extra.offsets.empty()?0:extra[w].size());
            stats.max_width=std::max(stats.max_width,width);
        }
    }
    template<class F>void each(int w,F fn)const{
        if(s.ws[w].input>=0)fn(s.ws[w].input);
        if(!extra.offsets.empty())for(int e:extra[w])fn(e);
    }
    bool hit(int w,int a,int b)const{
        int e=s.ws[w].input;
        if(e>=0&&(e==a||e==b))return true;
        if(!extra.offsets.empty())for(int f:extra[w])if(f==a||f==b)return true;
        return false;
    }
};
inline void distinct(Ints& s){std::sort(s.begin(),s.end());s.erase(std::unique(s.begin(),s.end()),s.end());}
inline Factors width_plan(const System& s,const vector<U32>& policy,bool group,Stats& stats,WidthStats& wt){
    auto start=now();WitnessBodies bodies(s,wt);
    vector<unsigned char> active(s.m);Ints outer,inner;
    const Ints none;
    // Choose exactly need witnesses surviving the installed residual. Their
    // raw constituents are the only candidates that can break this certificate.
    auto inspect=[&](const Clause& c,const Ints& missing,int e,int f,Ints* candidates){
        if(candidates)candidates->clear();
        auto cur=missing.begin();int survivors=0;
        for(int w=c.begin;w<c.end;++w){
            ++wt.witness_checks;
            if(cur!=missing.end()&&*cur==w){++cur;continue;}
            if(bodies.hit(w,e,f))continue;
            if(candidates)bodies.each(w,[&](int a){if(policy[a]&&s.eligible[a])candidates->push_back(a);});
            if(++survivors==c.need){if(candidates)distinct(*candidates);return true;}
        }
        return false;
    };
    for(const auto& c:s.clauses){
        if(!inspect(c,none,-1,-1,&outer))throw std::logic_error("unsatisfied snapshot");
        for(int e:outer)if(!active[e]){
            ++wt.single_tests;
            if(!inspect(c,none,e,-1,nullptr)){active[e]=1;++wt.active_inputs;}
        }
    }
    vector<U32> weights(s.m);for(int e=0;e<s.m;++e)if(active[e])weights[e]=policy[e];
    Builder b(s,stats,group,group);b.profile(weights);auto singles_done=now();b.join(group?"ABSORB":"ROW");
    for(int i=0;i<int(s.clauses.size());++i){
        const auto c=s.clauses[i];
        for(const auto& rec:b.postings[i]){
            if(!inspect(c,rec.lost,-1,-1,&outer))throw std::logic_error("singleton boundary");
            for(int f:outer)if(!active[f]){
                ++wt.active_quiet_tests;
                if(!inspect(c,rec.lost,f,-1,nullptr))b.admit(rec.group,b.quiet_group(f),c.row);
            }
        }
        inspect(c,none,-1,-1,&outer);
        for(int e:outer)if(!active[e]){
            if(!inspect(c,none,e,-1,&inner))throw std::logic_error("quiet input was active");
            for(int f:inner)if(!active[f]&&e!=f&&!(f<e&&has(outer,f))){
                ++wt.quiet_pair_tests;
                if(!inspect(c,none,e,f,nullptr))b.admit(b.quiet_group(e),b.quiet_group(f),c.row);
            }
        }
    }
    auto joined=now();b.replay();stats.single=singles_done-start;stats.join=joined-singles_done;stats.replay=now()-joined;
    stats.groups=b.index.single.size();return std::move(b.index);
}
}
