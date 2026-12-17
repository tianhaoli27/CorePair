#include "pairs.hpp"
#define WF_ROLE_LIBRARY
#include "role.cpp"
using namespace wf;
System two_step(const Raw& raw){
    System s(raw.n,raw.edges.size());vector<std::pair<int,int>> a,b;
    for(int e=0;e<int(raw.edges.size());++e){auto t=raw.edges[e];(t.type==1?a:b).emplace_back(t.u,e);}
    CSR pos(raw.n,a),neg(raw.n,b);
    for(int u=0;u<raw.n;++u){
        s.clause(u,1);
        for(int e:pos[u])for(int f:neg[raw.edges[e].v]){
            int w=int(s.ws.size());s.witness(e,raw.edges[f].v);s.extra_inputs.emplace_back(f,w);
        }
    }
    return normalize(s);
}
#ifndef WF_PATH_LIBRARY
int main(int argc,char** argv)try{
    if(argc<8)throw std::runtime_error("PATH-ROW|PATH-ABSORB|SPLIT-ROLE|SPLIT-IMPLICIT graph n - - prefix weights...");
    string mode=argv[1],prefix=argv[6];auto start=now();auto g=read_graph(argv[2],std::stoi(argv[3]),false);auto loaded=now();
    bool flat=mode.starts_with("PATH");bool role=mode=="SPLIT-ROLE";
    System s(0,0);std::unique_ptr<RoleStore> inc;
    if(role)inc=std::make_unique<RoleStore>(g,pattern("alt"));else s=flat?two_step(g):compile_sim(g,pattern("alt"));
    auto ready=now();
    std::cout<<"policy,load_ns,compile_ns,query_ns,witnesses,keys,replays,quiet_cross_source_keys,example_e,example_f,example_row,rows,fingerprint\n";
    for(int j=7;j<argc;++j){
        auto clock=now();auto w=read_binary<U32>(argv[j]);Stats st;int cross=0,ex=-1,fx=-1,rx=-1;
        auto out=[&](){
            if(role)return inc->solve(w,st);
            string plan=mode.substr(mode.find('-')+1);Builder q(s,st,plan!="ROW",plan=="ABSORB");
            auto f=q.build(w,plan);auto a=f.project(w);
            if(flat&&prefix!="-")for(auto v:f.keys){
                int e=q.representatives[v.a],z=q.representatives[v.b];
                if(f.single[v.a].empty()&&f.single[v.b].empty()&&g.edges[e].u!=g.edges[z].u){
                    ++cross;if(ex<0){ex=e;fx=z;rx=f.extra[v.payload].front();}
                }
            }
            return a;
        }();
        out.single.resize(g.n);out.excess.resize(g.n);
        auto [hash,n]=out.finish(prefix=="-"?"-":prefix+std::to_string(j-7)+".csv");
        auto end=now();std::cout<<std::filesystem::path(argv[j]).filename().string()<<','<<loaded-start<<','<<ready-loaded<<','<<end-clock<<','<<s.ws.size()<<','<<st.keys<<','<<st.replays<<','<<cross<<','<<ex<<','<<fx<<','<<rx<<','<<n<<','<<hash<<'\n';
    }
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}

#endif
