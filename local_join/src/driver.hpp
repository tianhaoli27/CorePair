#include <cassert>
#include <iomanip>
#include <set>
using namespace std;
struct Fixture{Graph graph;vector<int> bank;int k;};
Fixture family(int r){
    assert(r>=3);
    vector<Edge> es;
    vector<int> bank;
    for(int i=0;i<r;++i){
        int x=1+4*i;
        es.push_back({x,1+4*((i+1)%r)});
        es.push_back({x,x+1});
        int group[]={0,x+1,x+2,x+3};
        for(int u:group)for(int v:group)if(u<v){
            if(u==x+2 && v==x+3)bank.push_back(int(es.size()));
            es.push_back({u,v});
        }
    }
    return {Graph(move(es),4*r+1),move(bank),3};
}
Fixture real_graph(string file,int k){
    ifstream in(file,ios::binary|ios::ate);
    if(!in||in.tellg()<=0||in.tellg()%8)throw runtime_error("Unreadable graph");
    auto size=in.tellg();vector<Edge> es(size_t(size)/8);in.seekg(0);
    if(!in.read(reinterpret_cast<char*>(es.data()),size))throw runtime_error("Short read");
    int n=0;for(auto [u,v]:es)n=max(n,1+max(u,v));
    vector<int> old;Graph g=induced_core(Graph(move(es),n),k,old);
    vector<int> d(g.edge.size());iota(d.begin(),d.end(),0);
    return {move(g),move(d),k};
}
void run(const Fixture& f,string graph,int r,bool atlas,int repeats=0){
    const Graph& g=f.graph;int k=f.k;
    vector<int> ids(g.n);iota(ids.begin(),ids.end(),0);Factors sink(nullptr);
    auto p=build_profiles(g,k,f.bank,ids,sink);
    auto check=[&](const ProfileSet& profiles,bool measure,int rep){
        Counters c[3];Access a[3];Result t[3];unordered_set<u64> keys[3];double ms[3]={};
        static const int order[][3]={{0,1,2},{1,2,0},{2,0,1},{2,1,0},{1,0,2},{0,2,1}};
        for(int turn=0;turn<3;turn++){
            int i=order[rep%6][turn];
            auto s=Clock::now();
            auto target=measure? nullptr : &keys[i];
            if(i==2)t[i]=evaluate<2>(g,k,ids,profiles,sink,a[i],c[i],target);
            else if(i==1) t[i]=evaluate<1>(g,k,ids,profiles,sink,a[i],c[i],target);
            else t[i]=evaluate<0>(g,k,ids,profiles,sink,a[i],c[i],target);
            ms[i]=chrono::duration<double,milli>(Clock::now()-s).count();
        }
        for(int j=1;j<=2;++j){
            assert(keys[0]==keys[j] && t[0].node==t[j].node);
            assert(t[0].replays==t[j].replays && t[0].pairs==t[j].pairs && t[0].extra==t[j].extra);
            assert(c[0].hits==c[j].hits && c[0].tests>=c[j].tests);
            assert(t[0].witnesses==t[j].witnesses && a[0].csr_arcs==a[j].csr_arcs);
        }
        if(graph=="cycle"){
            assert(t[0].pairs==0 && c[0].tests==r*c2(r-1) && c[1].tests==0);
            assert(c[2].tests==u64(r)*(2*r-5));
            assert(p.active.size()==size_t(r) && c[1].classes==2*u64(r));
        }
        if(atlas) return;
        if(!measure && repeats==0){
            cout<<graph<<','<<k<<','<<g.n<<','<<g.edge.size()<<','<<f.bank.size()<<','
                <<p.active.size()<<','<<c[1].postings<<','<<c[1].classes<<','<<c[1].maxrow<<','
                <<c[0].tests<<','<<c[1].tests<<','<<c[2].tests<<','<<c[2].switched<<','<<c[1].hits<<','<<t[0].replays<<','
                <<t[0].pairs<<','<<dec(t[0].extra)<<"\n";
        } else if(measure){
            cout<<graph<<','<<k<<','<<f.bank.size()<<','<<rep<<','<<order[rep%6][0]<<order[rep%6][1]<<order[rep%6][2]
                <<','<<fixed<<setprecision(6)<<ms[0]<<','<<ms[1]<<','<<ms[2]<<"\n";
        }
    };
    check(p,false,0);
    for(int j=0;j<repeats;++j) check(p,true,j);
}
void atlas(const char* file){
    ifstream in(file);assert(in);
    int id,n,m,graphs=0,settings=0,banks=0;
    while(in>>id>>n>>m){
        ++graphs;
        vector<Edge> es(m);
        for(auto& x:es)in>>x.u>>x.v;
        Graph full(es,n);
        for(int k=1;k<n;++k){
            vector<int> ids;Graph g=induced_core(full,k,ids);if(g.edge.empty())continue;
            ++settings;
            for(int residue:{-1,0,1}){
                vector<int> d;
                for(int e=0;e<int(g.edge.size());++e) if(residue==-1||e%2==residue)d.push_back(e);
                run({g,d,k},"atlas",0,true);++banks;
            }
        }
    }
    assert(graphs==1253);
    cout<<"graphs="<<graphs<<" settings="<<settings<<" banks="<<banks<<" discrepancies=0\n";
}
int main(int argc,char** argv){
    if(argc==3&&string(argv[1])=="atlas"){atlas(argv[2]);return 0;}
    if(argc!=3) return 2;
    string base=argv[1];int n=stoi(argv[2]);assert(n>=0);
    if(n) cout<<"graph,k,m,rep,order,plain_query_ms,grouped_query_ms,lazy_query_ms\n";
    else cout<<"graph,k,n,M,m,active_groups,postings,local_classes,longest_row,plain_tests,grouped_tests,lazy_tests,switches,aa_hits,K,Q,B\n";
    for(int r:{16,32,64,128,256,512})run(family(r),"cycle",r,false,n);
    if(base!="-")for(auto [label,k]:vector<pair<string,int>>{{"amazon",5},{"astro",10},{"dblp",10}}){
        run(real_graph(base+"/"+label+"/graph.u32",k),label,0,false,n);
    }
}
