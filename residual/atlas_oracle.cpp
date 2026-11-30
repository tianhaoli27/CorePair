// Compare RCA-reuse and complete RCA against synchronous deletion, for every
// pair in each bank. Input lines are atlas_id n m followed by m endpoint pairs.
#include "residual_kernels.hpp"
using Mask=uint64_t;

Mask loss_by_definition(const Graph& g,int k,int e,int f) {
    const Mask all=(Mask(1)<<g.n)-1;
    Mask keep=all;
    for(;;){
        vector<int> degree(g.n);
        for(int h=0;h<int(g.edge.size());++h){
            if(h==e || h==f) continue;
            auto [u,v]=g.edge[h];
            if(((keep>>u)&1)&&((keep>>v)&1)){++degree[u];++degree[v];}
        }
        Mask next=keep;
        for(int v=0;v<g.n;++v) if(degree[v]<k) next&=~(Mask(1)<<v);
        if(next==keep) return all^next;
        keep=next;
    }
}

void oracle(int graph_id,int k,int scheme,const Graph& g,const vector<int>& bank) {
    int B=bank.size();
    vector<Mask> first(B);
    vector<u64> a(g.n),b(g.n),n(g.n);
    u64 synergy=0,aa=0,as=0,ss=0;
    for(int i=0;i<B;++i) {
        first[i]=loss_by_definition(g,k,bank[i],-1);
        for(int v=0;v<g.n;++v) a[v]+=(first[i]>>v)&1;
    }
    for(int i=0;i<B;++i)for(int j=i+1;j<B;++j) {
        auto joint=loss_by_definition(g,k,bank[i],bank[j]);
        auto excess=joint&~(first[i]|first[j]);
        if(excess) {
            ++synergy;
            if(first[i]&&first[j])++aa;
            else if(first[i]||first[j])++as;
            else ++ss;
        }
        for(int v=0;v<g.n;++v){b[v]+=(excess>>v)&1; n[v]+=(joint>>v)&1;}
    }
    auto ix=profile(g,k,bank);
    if(ix.a!=a) throw std::logic_error("unequal singleton vertices");
    Metrics coarse,complete;
    auto a1=aggregate(g,k,ix,true,coarse),a2=aggregate(g,k,ix,false,complete);
    if(a1!=b || a2!=b || coarse.synergistic_pairs!=synergy || complete.synergistic_pairs!=synergy ||
       coarse.star_pairs!=ss || complete.star_pairs!=ss) throw std::logic_error("oracle mismatch");
    for(int v=0;v<g.n;++v) if(c2(B)-c2(B-a[v])+b[v]!=n[v]) throw std::logic_error("unequal N_v");
    std::cout<<graph_id<<','<<k<<','<<scheme<<','<<g.n<<','<<g.edge.size()<<','<<B<<','<<dec(c2(B))<<','<<aa<<','<<as<<','<<ss<<','<<coarse.residual_classes<<','<<complete.residual_classes<<','<<coarse.mixed_classes<<','<<complete.mixed_classes<<','<<coarse.queries_with_lost_seed<<','<<complete.queries_with_lost_seed<<'\n';
}
int main(){
    std::cout<<"atlas,k,bank_scheme,core_v,core_e,bank,pairs,positive_AA,positive_AS,positive_SS,reuse_classes,complete_classes,reuse_mixed,complete_mixed,reuse_lost_seeds,complete_lost_seeds\n";
    int id,n,m;
    while(std::cin>>id>>n>>m) {
        vector<Edge> es(m);for(auto& e:es)std::cin>>e.u>>e.v;
        Graph full(std::move(es),n);
        int maxdeg=0;for(int v=0;v<n;++v)maxdeg=std::max(maxdeg,full.degree(v));
        for(int k=1;k<=std::max(1,maxdeg+1);++k) {
            vector<int> ids; Graph g=induced_core(full,k,ids);
            auto lost=loss_by_definition(full,k,-1,-1);
            vector<int> expected;for(int v=0;v<n;++v) if(!((lost>>v)&1))expected.push_back(v);
            if(ids!=expected)throw std::logic_error("unequal initial core");
            vector<int> all(g.edge.size());std::iota(all.begin(),all.end(),0);
            oracle(id,k,0,g,all);
            if(all.size()>1){
                vector<int> even,odd;for(int e:all)(e%2?odd:even).push_back(e);
                oracle(id,k,1,g,even);oracle(id,k,2,g,odd);
                std::mt19937 rng(71);std::shuffle(all.begin(),all.end(),rng);
                all.resize((all.size()+1)/2);std::sort(all.begin(),all.end());
                oracle(id,k,3,g,all);
            }
        }
    }
}
