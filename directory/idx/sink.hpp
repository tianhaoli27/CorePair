#pragma once
// Edge callbacks arrive in the canonical order of the full core bank.
// Silent edges enter a degree-sum histogram until their first nonempty factor.
struct ActiveDirectory {
    static constexpr bool enabled=true;
    Directory out;
    const Graph& g;
    vector<I> classes, histogram;
    I cursor=0;
    ActiveDirectory(const Graph& graph,int k,const vector<int>& ids,string_view snapshot):g(graph) {
        check(graph.edge.size()<S && ids.size()==size_t(graph.n) && snapshot.size()==64);
        out.k=k;out.m=g.edge.size();
        copy_n(snapshot.begin(),64,out.snapshot.data());
        out.nodes.assign(ids.begin(),ids.end());
        out.degrees.resize(g.n);
        I high=0;
        for(int v=0;v<g.n;v++)high=max(high,out.degrees[v]=g.degree(v));
        histogram.assign(2ULL*high+1,0);
        out.bits.assign((size_t(out.m)+63)/64,0);
        for(List* a:{&out.singles,&out.extras,&out.members,&out.stars})a->off.push_back(0);
    }
    bool mark(I e){
        auto& b=out.bits[e>>6];auto mask=1ULL<<(e&63);
        bool first=!(b&mask);b|=mask;return first;
    }
    void edge(I u,I v,I id){
        I e=cursor++;
        if(id&S){
            check(id==(S|e));
            ++histogram[out.degrees[u]+out.degrees[v]];
        }else{
            mark(e); classes.push_back(id);
        }
    }
    void promote(I e){
        if(mark(e)){
            auto [u,v]=g.edge[e];
            auto& h=histogram[out.degrees[u]+out.degrees[v]];
            check(h>0);--h;
        }
    }
    static void append(List& row,const vector<int>& ids){
        auto start=row.v.size();
        row.v.insert(row.v.end(),ids.begin(),ids.end());
        sort(row.v.begin()+start,row.v.end());
        row.off.push_back(row.v.size());
    }
    void single(I i,const vector<int>& ids){
        check(out.singles.off.size()==i+1ULL);append(out.singles,ids);
    }
    void extra(u64 key,const vector<int>& ids){
        if(I(key)&S)promote(I(key)^S);
        out.keys.push_back(key);append(out.extras,ids);
    }
    void star(I,const vector<Arc>& members,const vector<int>& ids){
        for(auto a:members){promote(a.e);out.members.v.push_back(a.e);}
        out.members.off.push_back(out.members.v.size());append(out.stars,ids);
    }
    void finish(){
        check(cursor==out.m);
        I total=0;
        out.rank0.reserve(out.bits.size());
        for(auto b:out.bits){out.rank0.push_back(total);total+=popcount(b);}
        out.entries.reserve(total);
        I group=0;
        for(I i=0;i<out.bits.size();++i)for(u64 b=out.bits[i];b;b&=b-1){
            I e=(i<<6)+countr_zero(b);
            auto [u,v]=g.edge[e];
            I a=out.degrees[u],d=out.degrees[v];
            I token=(a==out.k || d==out.k)?classes.at(group++):nil;
            out.entries.push_back({token,nil,a+d});
        }
        check(group==classes.size()&&total==out.entries.size());
        for(I i=0;i<histogram.size();i++)if(histogram[i])out.freq.push_back({i,histogram[i]});
        for(I s=0;s+1<out.members.off.size();++s){
            for(u64 j=out.members.off[s];j<out.members.off[s+1];j++){
                I r=out.locate(out.members.v[j]);check(r!=nil);out.members.v[j]=r;
                auto& m=out.entries[r];
                if(m.first==nil)m.first=s|S;
                else {check((m.first&S)&&m.second==nil);m.second=s|S;}
            }
        }
        for(auto& key:out.keys)if(I(key)&S){
            I r=out.locate(I(key)^S);check(r!=nil);
            key=(key&0xffffffff00000000ULL)|(S|r);
        }
        check(is_sorted(out.keys.begin(),out.keys.end()));
    }
};
