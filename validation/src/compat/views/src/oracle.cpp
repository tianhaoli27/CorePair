#include "store.hpp"
#include "width.hpp"
#define WF_ROLE_LIBRARY
#include "residual.hpp"
using namespace wf;
using Flags=vector<unsigned char>;
struct Counts{
    U64 graphs=0,cases=0,pairs=0,points=0,cells=0,wide=0,excess=0,singles=0,absorbed=0,collision=0;
    void print()const{std::cout<<"{\"graphs\":"<<graphs<<",\"view_cases\":"<<cases<<",\"eligible_pairs\":"<<pairs<<",\"row_kind_checks_per_route\":"<<points<<",\"aggregate_cells_per_route\":"<<cells<<",\"wide_reference_cells\":"<<wide<<",\"true_excess_rows\":"<<excess<<",\"single_exits\":"<<singles<<",\"absorbed\":"<<absorbed<<",\"reused\":"<<collision<<",\"mismatches\":0}\n";}
};
// Independent synchronous rounds over the original data arcs, with no support IDs or journals.
struct Direct {
    const Raw& g;bool core;int k=0;Pattern p;int size;
    Direct(const Raw& raw,const string& view):g(raw),core(view[0]=='k'){
        if(core)k=std::stoi(view.substr(1));else p=pattern(view);
        size=core?g.n:g.n*int(p.labels.size());
    }
    Flags fixed(int a=-1,int b=-1)const{
        Flags live(size,1),next(size);Ints count(core?size:p.arcs.size()*g.n);
        if(!core)for(int i=0;i<size;++i)live[i]=p.labels[i/g.n]<0||p.labels[i/g.n]==g.labels[i%g.n];
        for(;;){
            std::fill(count.begin(),count.end(),0);
            for(int j=0;j<int(g.edges.size());++j)if(j!=a&&j!=b){
                auto e=g.edges[j];
                if(core){count[e.u]+=live[e.v];count[e.v]+=live[e.u];}
                else for(int h=0;h<int(p.arcs.size());++h){auto t=p.arcs[h];
                    if((t.type==0||e.type==t.type)&&live[t.v*g.n+e.v])++count[h*g.n+e.u];
                }
            }
            next=live;
            if(core){for(int i=0;i<size;++i)if(count[i]<k)next[i]=0;}
            else for(int h=0;h<int(p.arcs.size());++h)for(int u=0;u<g.n;++u)if(count[h*g.n+u]==0)next[p.arcs[h].u*g.n+u]=0;
            if(next==live)return live;
            live.swap(next);
        }
    }
};
struct Bound {
    Factors idx;std::unordered_map<U64,int> extra;
    explicit Bound(Factors owned):idx(std::move(owned)){for(auto p:idx.keys)extra.emplace(key(p.a,p.b),p.payload);}
    Bound(const System& s,const vector<U32>& weights,const string& mode,Counts& count){
        Stats st;Builder b(s,st,mode!="ROW",(mode=="ABSORB"||mode=="IMPLICIT-ABS"));if(mode=="WIDTH"||mode=="WIDTH0"){WidthStats wt;idx=width_plan(s,weights,mode=="WIDTH",st,wt);}
        else idx=b.build(weights,mode);
        if(mode=="ABSORB"){count.absorbed+=st.absorbed;count.collision+=st.grouped_pairs;}
        for(auto p:idx.keys)extra.emplace(key(p.a,p.b),p.payload);
    }
    const Ints& singles(int e)const{static const Ints empty;int a=idx.group[e];return a<0?empty:idx.single[a];}
    const Ints& excess(int e,int f)const{
        static const Ints empty;int a=idx.group[e],b=idx.group[f];
        if(a<0||b<0||a==b)return empty;
        auto i=extra.find(key(a,b));return i==extra.end()?empty:idx.extra[i->second];
    }
};
void check(const Raw& g,const string& query,Counts& cnt,const vector<U32>* input=nullptr){
    Direct oracle(g,query);auto base=oracle.fixed();auto s=oracle.core?compile_core(g,oracle.k):compile_sim(g,oracle.p);
    if(base!=s.base)throw std::logic_error("base");
    vector<U32> unit(g.edges.size(),1),wide(unit.size());Ints bank;
    for(int i=0;i<int(unit.size());++i){
        wide[i]=i%5==0?0:(i%2?UINT32_MAX:U32(i+1));
        auto e=g.edges[i];bool eligible=!oracle.core||(base[e.u]&&base[e.v]);
        if(eligible!=bool(s.eligible[i]))throw std::logic_error("eligibility");
        if(eligible&&(!input||(*input)[i]))bank.push_back(i);
    }
    vector<vector<U32>> weights=input?vector<vector<U32>>{*input}:vector<vector<U32>>{unit,wide};
    vector<Bound> routes;
    for(auto mode:{"ROW","QROW","SET","TRIE","ANCHOR","ABSORB","IMPLICIT","IMPLICIT-ABS","WIDTH","WIDTH0"})routes.emplace_back(s,input?*input:unit,mode,cnt);
    if(!oracle.core){
        const auto& selected=input?*input:unit;RoleStore raw_roles(g,oracle.p);residual::Counters rs;
        routes.emplace_back(residual::build(raw_roles,selected,rs));
        Stats bs;Builder bit(s,bs,true,false);bit.only_empty_scar=true;routes.emplace_back(bit.build(selected,"IMPLICIT"));
    }
    struct Cash{Wide single=0,extra=0,total=0;}; vector<vector<Cash>> want(weights.size(),vector<Cash>(s.n));
    vector<Flags> ones;
    for(int e:bank){
        auto single=oracle.fixed(e);ones.push_back(single);
        for(int v=0;v<s.n;++v){bool dead=base[v]&&!single[v];
            for(auto& rt:routes)if(has(rt.singles(e),v)!=dead)throw std::logic_error("single");
            if(dead){++cnt.singles;for(size_t q=0;q<weights.size();++q)want[q][v].single+=weights[q][e];}
        }
    }
    for(size_t i=0;i<bank.size();++i)for(size_t j=i+1;j<bank.size();++j){
        int e=bank[i],f=bank[j];auto both=oracle.fixed(e,f);++cnt.pairs;
        for(int v=0;v<s.n;++v){
            bool dead=base[v]&&!both[v],extra=dead&&ones[i][v]&&ones[j][v];++cnt.points;
            cnt.excess+=extra;
            for(auto& rt:routes){
                bool x=has(rt.excess(e,f),v);
                if(x!=extra||(x||has(rt.singles(e),v)||has(rt.singles(f),v))!=dead)throw std::logic_error("pair or kind");
            }
            if(dead)for(size_t q=0;q<weights.size();++q){Wide w=Wide(weights[q][e])*weights[q][f];want[q][v].total+=w;if(extra)want[q][v].extra+=w;}
        }
    }
    for(size_t q=0;q<weights.size();++q){
        vector<Answer> observed;for(auto& rt:routes)observed.push_back(rt.idx.project(weights[q]));
        Stats st;observed.push_back(incremental(s,weights[q],st));
        if(!oracle.core){RoleStore direct(g,oracle.p);if(direct.live!=base)throw std::logic_error("direct role base");
            Stats rs;observed.push_back(direct.solve(weights[q],rs));}
        for(int r=0;r<s.n;++r){
            auto x=want[q][r];++cnt.cells;cnt.wide+=x.total>UINT64_MAX;
            for(auto& a:observed){auto sc=a.single[r];Moment rest{a.all.sum-sc.sum,a.all.squares-sc.squares};
                if(sc.sum!=x.single||a.excess[r]!=x.extra||a.all.pairs()-rest.pairs()+a.excess[r]!=x.total)throw std::logic_error("weighted ledger");
            }
        }
    }
    ++cnt.cases;
}
int main(int argc,char** argv)try{
    if(argc<2)throw std::runtime_error("atlas|directed|public|alias|triple");
    string mode=argv[1];Counts c;
    if(mode=="atlas"){
        std::ifstream in(argv[2],std::ios::binary);if(!in)throw std::runtime_error("atlas stream");
        for(int n;(n=in.get())!=EOF;){int m=in.get();Raw g{n,Ints(n),{}};
            for(int e=0;e<m;++e){int a=in.get(),b=in.get();g.edges.push_back({a,b,1});}
            ++c.graphs;
            for(int k=1;k<=std::max(1,n-1);++k)check(g,"k"+std::to_string(k),c);
        }
    }else if(mode=="directed"){
        for(int n=1;n<=4;++n){
            int slots=n*(n-1);int radix=n<=3?3:2,total=1;for(int i=0;i<slots;++i)total*=radix;
            for(int mask=0;mask<total;++mask){
                Raw g{n,Ints(n),{}};for(int u=0;u<n;++u)g.labels[u]=u%3;
                int state=mask;
                for(int u=0;u<n;++u)for(int v=0;v<n;++v)if(u!=v){
                    int digit=state%radix;state/=radix;
                    if(digit)g.edges.push_back({u,v,radix==3?digit:1+((u*7+v*3+std::popcount(unsigned(mask)))%3==0)});
                }
                for(auto q:{"outcycle","signed","alt","nested","deptnested"})check(g,q,c);
                ++c.graphs;
            }
        }
    }else if(mode=="public"){
        if(argc!=6)throw std::runtime_error("public RAW N VIEW POLICY");
        string q=argv[4];auto g=read_graph(argv[2],std::stoi(argv[3]),q[0]=='k');
        auto w=read_binary<U32>(argv[5]);check(g,q,c,&w);c.graphs=1;
    }else if(mode=="alias"){
        Raw g{5,{0,1,2,1,3},{{0,1,1},{0,2,1},{0,3,1},{1,4,1}}};Direct oracle(g,"alias");
        auto a=oracle.fixed(0),b=oracle.fixed(1),x=oracle.fixed(0,2),y=oracle.fixed(1,2);
        if(a!=b||x==y||x[5]||!y[5]||oracle.fixed()==a)throw std::logic_error("incorrect alias example");
        check(g,"alias",c);c.graphs=1;
    }else if(mode=="triple"){
        if(argc!=8)throw std::runtime_error("triple RAW N VIEW e f g");
        string q=argv[4];auto graph=read_graph(argv[2],std::stoi(argv[3]),q[0]=='k');Direct o(graph,q);
        int e=std::stoi(argv[5]),f=std::stoi(argv[6]),g=std::stoi(argv[7]);auto a=o.fixed(e),b=o.fixed(f),x=o.fixed(e,g),y=o.fixed(f,g);
        if(a!=b||x==y||a==o.fixed())throw std::logic_error("real trace not a counterexample");
        std::cout<<"{\"equal_active_singletons\":true,\"different_joint_rows\":[";bool comma=false;
        for(int i=0;i<o.size;++i)if(x[i]!=y[i]){if(comma)std::cout<<',';std::cout<<i;comma=true;}
        std::cout<<"]}\n";return 0;
    }else throw std::runtime_error("unknown oracle command");
    c.print();return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
