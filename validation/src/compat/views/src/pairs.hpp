#pragma once
#include "view.hpp"
namespace wf {
struct Rec{int group;Ints lost;};
struct PairFactor{int a,b,payload;};
struct Factors{
    int n=0;vector<unsigned char> eligible;Ints group;
    vector<Ints> single,extra;vector<PairFactor> keys;
    Answer project(const vector<U32>& weights)const{
        if(weights.size()!=group.size())throw std::invalid_argument("wrong policy size");
        Answer result(n);vector<Moment> mass(single.size());
        for(int e=0;e<int(group.size());++e)if(eligible[e]){
            result.all.add(weights[e]);if(group[e]>=0)mass[group[e]].add(weights[e]);
        }
        for(int i=0;i<int(single.size());++i)for(int r:single[i])result.single[r].merge(mass[i]);
        for(auto f:keys){Wide w=mass[f.a].sum*mass[f.b].sum;if(w)for(int r:extra[f.payload])result.excess[r]+=w;}
        return result;
    }
    U64 size_bytes()const{
        U64 z=eligible.size()+4*group.size()+12*keys.size()+8*(single.size()+extra.size()+2);
        for(const auto& a:single)z+=4*a.size();
        for(const auto& a:extra)z+=4*a.size();
        return z;
    }
};
struct Builder {
    const System& s;Machine engine;Stats& stats;
    bool grouped,absorb;bool ignore_retained_witnesses=false;
    bool only_empty_scar=false,measure_signature=false;
    U64 active_inputs=0,active_classes=0,scar_ns=0,dictionary_ns=0,retained_scar_bytes=0,retained_scar_ids=0,largest_temp=0,dictionary_keys=0;
    Factors index;Ints representatives;
    vector<vector<Rec>> postings;
    std::unordered_map<U64,Ints> found;
    vector<unsigned char> quiet;bool implicit=false;const vector<U32>* policy=nullptr;
    Builder(const System& system,Stats& counters,bool grouping,bool absorption):
        s(system),engine(s),stats(counters),grouped(grouping),absorb(absorption),postings(s.clauses.size()){
        index.n=s.n;index.group.assign(s.m,-1);index.eligible=s.eligible;
    }
    void profile(const vector<U32>& policy){
        std::map<std::pair<Ints,Ints>,int> classes;
        std::map<Ints,int> by_exit;
        for(int e=0;e<s.m;++e){
            if(!s.eligible[e]||!policy[e]||s.byinput[e].empty())continue;
            ++stats.relevant;
            if(implicit){
                bool active=false;
                for(int j:s.byinput[e]){auto c=s.clauses[s.ws[j].clause];if(c.end-c.begin==c.need){active=true;break;}}
                if(!active){quiet[e]=1;continue;}
            }
            engine.erase(e);
            Ints lost=engine.rows;std::sort(lost.begin(),lost.end());
            if(!lost.empty())++active_inputs;
            if(grouped&&!lost.empty()){
                Ints scar; bool marked=false;
                auto t=measure_signature?now():0;
                if(!ignore_retained_witnesses){
                    for(int w:s.byinput[e]){auto v=s.ws[w];
                        if(!engine.dead[s.clauses[v.clause].row]&&(v.dep<0||!engine.dead[v.dep])){
                            marked=true;if(only_empty_scar)break;scar.push_back(w);
                        }
                    }
                    std::sort(scar.begin(),scar.end());stats.nscar+=marked;
                }
                if(measure_signature){scar_ns+=ignore_retained_witnesses?0:now()-t;t=now();largest_temp=std::max<U64>(largest_temp,4*scar.capacity());}
                int g=int(index.single.size());bool fresh=true;
                if(ignore_retained_witnesses||only_empty_scar){
                    if(!marked){auto entry=by_exit.try_emplace(lost,g);g=entry.first->second;fresh=entry.second;}
                }else{
                    auto entry=classes.try_emplace(std::make_pair(lost,scar),g);g=entry.first->second;fresh=entry.second;
                    if(fresh){retained_scar_bytes+=sizeof(Ints)+4*entry.first->first.second.capacity();retained_scar_ids+=scar.size();}
                }
                if(measure_signature)dictionary_ns+=now()-t;
                if(!fresh){index.group[e]=g;++stats.class_members;engine.undo();continue;}
            }
            if(!lost.empty())++active_classes;
            int g=int(index.single.size());index.group[e]=g;representatives.push_back(e);
            stats.singleton_rows+=lost.size();index.single.push_back(std::move(lost));
            Ints boundary;boundary.reserve(engine.removed.size());
            for(int w:engine.removed)if(!engine.dead[s.clauses[s.ws[w].clause].row])boundary.push_back(w);
            std::sort(boundary.begin(),boundary.end());
            for(int w:boundary){
                auto& p=postings[s.ws[w].clause];if(p.empty()||p.back().group!=g)p.push_back({g,{}});
                p.back().lost.push_back(w);
            }
            stats.boundary_entries+=boundary.size();engine.undo();
        }
        stats.groups=index.single.size();dictionary_keys=classes.size()+by_exit.size();
    }
    void admit(int a,int b,int row){
        auto& seeds=found[key(a,b)];
        if(absorb&&index.single[a].empty()&&index.single[b].empty())seeds.push_back(row);
    }
    static bool covers(const Rec& a,const Rec& b,int limit){
        size_t i=0,j=0;int combined=int(a.lost.size()+b.lost.size());
        while(i<a.lost.size()&&j<b.lost.size()){
            if(a.lost[i]<b.lost[j])++i;
            else if(b.lost[j]<a.lost[i])++j;
            else{++i;++j;if(--combined<=limit)return false;}
        }
        return combined>limit;
    }
    void length_join(vector<Rec>& p,const Clause& c){
        std::sort(p.begin(),p.end(),[](const Rec& a,const Rec& b){return a.lost.size()>b.lost.size();});
        int limit=c.end-c.begin-c.need;
        for(size_t i=0;i+1<p.size();++i){
            if(int(p[i].lost.size()+p[i+1].lost.size())<=limit)break;
            for(size_t j=i+1;j<p.size();++j){
                if(int(p[i].lost.size()+p[j].lost.size())<=limit)break;
                ++stats.probes;if(covers(p[i],p[j],limit))admit(p[i].group,p[j].group,c.row);
            }
        }
    }
    // SET considers every left record. The symmetric cover variant only opens records
    // deleting a chosen anchor. Another live witness then restricts the right side.
    void containment(vector<Rec>& p,const Clause& c,bool symmetric){
        int d=c.end-c.begin;
        vector<Ints> inverted(d);Ints order(d);
        std::iota(order.begin(),order.end(),0);
        for(int i=0;i<int(p.size());++i)for(int w:p[i].lost)inverted[w-c.begin].push_back(i);
        std::sort(order.begin(),order.end(),[&](int a,int b){return inverted[a].size()<inverted[b].size();});
        int anchor=order.front();if(inverted[anchor].empty())return;
        ++stats.anchor_rows;
        auto probe=[&](int i){
            const auto& a=p[i];
            auto it=std::find_if(order.begin(),order.end(),[&](int w){return !has(a.lost,c.begin+w);});
            if(it==order.end())throw std::logic_error("owner did not survive singleton");
            for(int j:inverted[*it]){
                if(i==j || (!symmetric&&j<i) || (symmetric&&j<i&&has(p[j].lost,c.begin+anchor)))continue;
                if(int(a.lost.size()+p[j].lost.size())<d)continue;
                ++stats.probes;if(covers(a,p[j],d-1))admit(a.group,p[j].group,c.row);
            }
        };
        if(symmetric)for(int i:inverted[anchor])probe(i);else for(int i=0;i<int(p.size());++i)probe(i);
    }
    // Prefix-sharing containment control. A trie node represents an ordered prefix
    // of a required complement and is evaluated against the inverted postings once.
    void trie_join(vector<Rec>& p,const Clause& c){
        int d=c.end-c.begin;vector<Ints> inv(d);
        for(int i=0;i<int(p.size());++i)for(int w:p[i].lost)inv[w-c.begin].push_back(i);
        Ints order(d);std::iota(order.begin(),order.end(),0);
        std::sort(order.begin(),order.end(),[&](int a,int b){return std::pair(inv[a].size(),a)<std::pair(inv[b].size(),b);});
        if(inv[order.front()].empty())return;
        struct Node{std::map<int,int> next;Ints left;};vector<Node> trie(1);
        for(int i=0;i<int(p.size());++i){
            int node=0;
            for(int w:order)if(!has(p[i].lost,c.begin+w)){
                auto it=trie[node].next.find(w);
                if(it==trie[node].next.end()){
                    int child=int(trie.size());trie[node].next.emplace(w,child);trie.emplace_back();node=child;
                }else node=it->second;
            }
            trie[node].left.push_back(i);
        }
        auto walk=[&](auto&& self,int node,const Ints& right)->void{
            for(int i:trie[node].left)for(int j:right)if(i<j){++stats.probes;admit(p[i].group,p[j].group,c.row);}
            for(auto [w,ch]:trie[node].next){
                Ints matched;std::set_intersection(right.begin(),right.end(),inv[w].begin(),inv[w].end(),std::back_inserter(matched));
                if(!matched.empty())self(self,ch,matched);
            }
        };
        for(auto [w,ch]:trie[0].next)walk(walk,ch,inv[w]);
    }
    void join(const string& mode){
        for(int i=0;i<int(postings.size());++i){
            auto& p=postings[i];auto c=s.clauses[i];if(p.size()<2)continue;
            int first=0,second=0;
            for(auto& rec:p){int l=rec.lost.size();if(l>=first){second=first;first=l;}else second=std::max(second,l);}
            if(first+second<=c.end-c.begin-c.need)continue;
            if(c.need==1&&mode=="TRIE"&&p.size()>3)trie_join(p,c);
            else if(c.need==1&&(mode=="SET"||mode=="ANCHOR"||mode=="ABSORB") && p.size()>3)
                containment(p,c,mode!="SET");
            else length_join(p,c);
        }
    }
    int quiet_group(int e){
        int& g=index.group[e];
        if(g<0){g=int(index.single.size());index.single.emplace_back();representatives.push_back(e);}
        return g;
    }
    void quiet_join(){
        for(int i=0;i<int(postings.size());++i){
            const auto c=s.clauses[i];int slack=c.end-c.begin-c.need;
            for(const auto& rec:postings[i])if(int(rec.lost.size())==slack){
                for(int w=c.begin;w<c.end;++w){
                    int e=s.ws[w].input;
                    if(quiet[e]&&!has(rec.lost,w))admit(rec.group,quiet_group(e),c.row);
                }
            }
            if(slack==1){
                // For a simple one-step simulation clause need=1, so exactly two supports occur here.
                Ints eligible;
                for(int w=c.begin;w<c.end;++w){int e=s.ws[w].input;if(quiet[e])eligible.push_back(e);}
                for(size_t a=0;a<eligible.size();++a)for(size_t b=a+1;b<eligible.size();++b)
                    admit(quiet_group(eligible[a]),quiet_group(eligible[b]),c.row);
            }
        }
        stats.groups=index.single.size();
    }
    void replay(){
        vector<U64> keys;keys.reserve(found.size());for(auto& [k,v]:found)keys.push_back(k);std::sort(keys.begin(),keys.end());
        std::map<Ints,int> absorbed_payload;int old=-1;size_t rmark=0,wmark=0;
        for(auto k:keys){
            int a=k>>32,b=U32(k);Ints& seeds=found[k];int payload=-1;
            if(absorb&&!seeds.empty()){
                std::sort(seeds.begin(),seeds.end());seeds.erase(std::unique(seeds.begin(),seeds.end()),seeds.end());
                bool clean=true;
                for(int e:{representatives[a],representatives[b]})for(int w:s.byinput[e]){
                    auto v=s.ws[w];if(!has(seeds,s.clauses[v.clause].row)&&(v.dep<0||!has(seeds,v.dep)))clean=false;
                }
                if(clean){
                    ++stats.absorbed;auto it=absorbed_payload.find(seeds);
                    if(it!=absorbed_payload.end()){payload=it->second;++stats.grouped_pairs;}
                    else{
                        engine.undo();old=-1;for(int r:seeds)engine.kill(r);engine.propagate(0);++stats.replays;
                        Ints lost=engine.rows;std::sort(lost.begin(),lost.end());engine.undo();
                        payload=index.extra.size();index.extra.push_back(std::move(lost));absorbed_payload.emplace(seeds,payload);
                    }
                }
            }
            if(payload<0){
                if(old!=a){engine.undo();engine.erase(representatives[a]);rmark=engine.rows.size();wmark=engine.removed.size();old=a;}
                engine.erase(representatives[b]);++stats.replays;Ints x;
                for(size_t i=rmark;i<engine.rows.size();++i)if(!has(index.single[b],engine.rows[i]))x.push_back(engine.rows[i]);
                std::sort(x.begin(),x.end());if(x.empty())throw std::logic_error("false certified pair");
                payload=index.extra.size();index.extra.push_back(std::move(x));engine.undo(rmark,wmark);
            }
            index.keys.push_back({a,b,payload});
        }
        engine.undo();
        for(auto& v:index.extra)stats.extra_ids+=v.size();
        stats.keys=index.keys.size();stats.factor_bytes=index.size_bytes();
    }
    Factors build(const vector<U32>& weights,const string& mode){
        ignore_retained_witnesses=(mode=="UNSAFE");
        implicit=(mode=="IMPLICIT"||mode=="IMPLICIT-ABS");
        if(implicit){
            if(!s.extra_inputs.empty())throw std::invalid_argument("implicit path requires simple input incidence");
            quiet.assign(s.m,0);
        }
        auto a=now();profile(weights);auto b=now();join(mode=="IMPLICIT-ABS"?"ABSORB":mode);if(implicit)quiet_join();auto c=now();replay();auto d=now();
        stats.single=b-a;stats.join=c-b;stats.replay=d-c;return std::move(index);
    }
};
// An incrementally maintained support-count kernel. Roll back only changed rows and witnesses.
// Null inputs are excluded from the quadratic loop; their ordinary pair mass remains in the ledger.
inline Answer incremental(const System& s,const vector<U32>& w,Stats& stats){
    Machine engine(s);Answer ans(s.n);Ints bank;vector<Ints> singles;
    for(int e=0;e<s.m;++e)if(s.eligible[e]&&w[e]){
        ans.all.add(w[e]);if(s.byinput[e].empty())continue;
        bank.push_back(e);engine.erase(e);singles.push_back(engine.rows);
        auto& list=singles.back();std::sort(list.begin(),list.end());
        for(int v:list)ans.single[v].add(w[e]);
        engine.undo();
    }
    stats.relevant=bank.size();
    for(size_t i=0;i+1<bank.size();++i){
        engine.erase(bank[i]);auto nr=engine.rows.size(),nw=engine.removed.size();
        for(size_t j=i+1;j<bank.size();++j){
            engine.erase(bank[j]);++stats.replays;Wide mass=Wide(w[bank[i]])*w[bank[j]];
            for(size_t k=nr;k<engine.rows.size();++k)if(!has(singles[j],engine.rows[k]))ans.excess[engine.rows[k]]+=mass;
            engine.undo(nr,nw);
        }
        engine.undo();
    }
    return ans;
}
}
