#include "corepair_common.hpp"
#include "index.hpp"
#include <optional>
#include <sys/resource.h>
using factors::Id; using factors::Index;
using Ticks=std::chrono::steady_clock;
std::uint64_t ns() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Ticks::now().time_since_epoch()).count();
}
std::uint64_t rss_kib() {
    std::ifstream status("/proc/self/status");std::string k,v;
    while(status>>k) {if(k=="VmRSS:"){std::uint64_t r;status>>r;return r;}std::getline(status,v);}
    throw std::runtime_error("Missing VmRSS");
}
Graph read_original_core(const char* path,int k,const Index& idx) {
    const auto bytes=std::filesystem::file_size(path);
    if(bytes%sizeof(Edge))throw std::runtime_error("Bad input edge array");
    std::vector<Edge> edges(bytes/sizeof(Edge));std::ifstream in(path,std::ios::binary);
    if(bytes&&!in.read(reinterpret_cast<char*>(edges.data()),bytes))throw std::runtime_error("Bad input");
    if (corepair_meta::array_digest(edges)!=idx.identity.snapshot) throw std::runtime_error("Original snapshot mismatch");
    int n=0;for(auto e:edges)n=std::max(n,1+std::max(e.u,e.v));
    Graph full(std::move(edges),n);std::vector<int> ids;Graph core=induced_core(full,k,ids);
    if(core.edge.size()!=idx.edges.size() || ids.size()!=idx.nodes.size() ||
        !std::equal(ids.begin(),ids.end(),idx.nodes.begin())) throw std::runtime_error("Core projection mismatch");
    for(std::size_t i=0;i<idx.edges.size();++i)if(
        Id(core.edge[i].u)!=idx.edges[i].u || Id(core.edge[i].v)!=idx.edges[i].v)
        throw std::runtime_error("Core edge order mismatch");
    return core;
}

// The ablation reads only singleton rows, edge tokens, and the resident core.
void singleton_cache_query(Id e,Id f,const Index& idx,Simulator& sim,
                           std::vector<Id>& out,std::vector<Id>& singles) {
    const auto& a=idx.edges[e]; const auto& b=idx.edges[f];
    const bool active_a=!(a.group&factors::quiet_tag),active_b=!(b.group&factors::quiet_tag);
    out.clear();
    if (!active_a && !active_b) {
        int center=-1;
        if (a.u==b.u || a.u==b.v) center=a.u;
        else if (a.v==b.u || a.v==b.v) center=a.v;
        if (center<0 || sim.g.degree(center)!=sim.k+1) return;
        for (int v:sim.run(e,f)) out.push_back(idx.nodes[v]);
        std::sort(out.begin(),out.end());
        return;
    }
    std::span<const Id> left=active_a?idx.singles.row(a.group):std::span<const Id>{};
    std::span<const Id> right=active_b?idx.singles.row(b.group):std::span<const Id>{};
    singles.clear();
    std::set_union(left.begin(),left.end(),right.begin(),right.end(),std::back_inserter(singles));
    ++sim.epoch;
    sim.queue.clear();
    for (Id v:singles) sim.dead[v]=sim.epoch;
    auto decrement=[&](int u) {
        if (sim.dead[u]==sim.epoch) return;
        if (sim.stamp[u]!=sim.epoch) {sim.stamp[u]=sim.epoch; sim.loss[u]=0;}
        if (++sim.loss[u]==sim.g.degree(u)-sim.k+1) {
            sim.dead[u]=sim.epoch;
            sim.queue.push_back(u);
        }
    };
    for (Id v:{a.u,a.v,b.u,b.v}) decrement(v);
    auto remove_neighbors=[&](int u) {
        sim.g.each(u,[&](Arc arc) {
            if (Id(arc.e)!=e && Id(arc.e)!=f) decrement(arc.v);
        });
    };
    for (Id v:singles) remove_neighbors(v);
    for (std::size_t i=0;i<sim.queue.size();++i) remove_neighbors(sim.queue[i]);
    std::sort(sim.queue.begin(),sim.queue.end());
    std::merge(singles.begin(),singles.end(),sim.queue.begin(),sim.queue.end(),std::back_inserter(out));
    for (Id& v:out) v=idx.nodes[v];
}

enum Kind {Uniform, NoExcess, ActiveActive, ActiveSilent, PositiveAA, PositiveAS, Stars, NKinds};
const std::array<const char*,NKinds> labels={"uniform","no_excess","aa_bank","as_bank","aa_plus","as_plus","ss_star"};
struct Pair {Id e,f;int cls,id; std::array<int,3> order{0,1,2};};
struct Sampler {
    const Index& idx;
    std::mt19937_64 rng;
    std::vector<Id> active;
    std::vector<std::vector<Id>> groups;
    std::vector<std::uint64_t> aa,as;
    explicit Sampler(const Index& i,unsigned seed):idx(i),rng(seed),groups(i.singles.size()){
        for(Id e=0;e<i.edges.size();++e) {
            const auto token=i.edges[e].group;
            if(!(token&factors::quiet_tag)){active.push_back(e);groups.at(token).push_back(e);}
            else if ((token&~factors::quiet_tag)!=e)throw std::runtime_error("Silent group mismatch");
        }
        for(auto p:i.keys) (Id(p)&factors::quiet_tag?as:aa).push_back(p);
    }
    std::size_t pick(std::size_t n) {
        if(n==0)throw std::logic_error("Empty sampling stratum");
        return std::uniform_int_distribution<std::size_t>(0,n-1)(rng);
    }
    Id member(Id group) {return group&factors::quiet_tag?group&~factors::quiet_tag:groups[group][pick(groups[group].size())];}
    std::optional<std::pair<Id,Id>> random(int cls) {
        Id e=0,f=0;
        if(cls==Uniform || cls==NoExcess) {
            if(idx.edges.size()<2)return {};
            std::size_t draws=0;
            do {
                if(++draws>10000000)throw std::runtime_error("No ordinary pair found");
                e=pick(idx.edges.size());f=pick(idx.edges.size()-1);if(f>=e)++f;
            } while(cls==NoExcess && idx.corrected(e,f));
        } else if(cls==ActiveActive){
            if(active.size()<2)return {};
            const std::size_t i=pick(active.size());std::size_t j=pick(active.size()-1);if(j>=i)++j;
            e=active[i];f=active[j];
        } else if(cls==ActiveSilent){
            if(active.empty()||active.size()==idx.edges.size())return {};
            e=active[pick(active.size())];do{f=pick(idx.edges.size());}while(!(idx.edges[f].group&factors::quiet_tag));
        } else if(cls==PositiveAA || cls==PositiveAS) {
            const auto& keys=cls==PositiveAA?aa:as;if(keys.empty())return {};
            const auto key=keys[pick(keys.size())];e=member(key>>32);f=member(Id(key));
        } else if(cls==Stars) {
            if(idx.centers.empty())return {};
            const auto row=idx.members.row(pick(idx.centers.size()));
            const auto i=pick(row.size());auto j=pick(row.size()-1);if(j>=i)++j;
            e=row[i];f=row[j];
        }
        if(e>f)std::swap(e,f);
        return std::pair<Id,Id>{e,f};
    }
};
std::uint64_t digest(const std::vector<Id>& v){
    std::uint64_t state=1469598103934665603ULL;for(auto id:v){state^=id;state*=1099511628211ULL;}return state;
}
int main(int argc,char** argv) {
    if(argc==3 && std::string(argv[1])=="--verify-sha256"){
        Index idx(argv[2]); idx.verify_integrity(); return 0;
    }
    if(argc==3 && std::string(argv[1])=="enumerate"){
        Index idx(argv[2]);
        if(idx.edges.size()>200)throw std::runtime_error("The exhaustive export is for small truth fixtures");
        std::vector<Edge> edges;
        for (auto e:idx.edges) edges.push_back({int(e.u),int(e.v)});
        Graph core(std::move(edges),idx.nodes.size());
        Simulator sim(core,idx.identity.k);
        std::vector<Id> output,buffer,cache,united;
        for(Id i=0;i<idx.edges.size();++i)for(Id j=i+1;j<idx.edges.size();++j) {
            idx.decode(i,j,output,buffer);
            singleton_cache_query(i,j,idx,sim,cache,united);
            if (output!=cache) throw std::runtime_error("Singleton-cache fixture mismatch");
            std::cout<<i<<','<<j;for(Id v:output)std::cout<<','<<v;std::cout<<'\n';
        }
        return 0;
    }
    if(argc==3&&std::string(argv[1])=="load"){
        auto before=rss_kib(),t0=ns();Index idx(argv[2]);auto took=ns()-t0;
        struct rusage usage{};getrusage(RUSAGE_SELF,&usage);
        std::cout<<"payload_capacity_bytes,rss_before_kib,rss_after_kib,peak_rss_kib,load_ns\n"
                 <<idx.bytes()<<','<<before<<','<<rss_kib()<<','<<usage.ru_maxrss<<','<<took<<'\n';
        return 0;
    }
    if(argc!=7) {std::cerr<<"point INDEX GRAPH K SEED SAMPLES_PER_STRATUM REPS\n";return 2;}
    const int k=std::stoi(argv[3]),seed=std::stoi(argv[4]),bound=std::stoi(argv[5]),trials=std::stoi(argv[6]);
    Index idx(argv[1],k);Graph g=read_original_core(argv[2],k,idx);Simulator oracle(g,k),cached(g,k);
    Sampler sampler(idx,seed);std::vector<Pair> tests;
    for(int cls=0;cls<NKinds;++cls)for(int q=0;q<bound;++q){
        auto p=sampler.random(cls);if(!p)break;tests.push_back({p->first,p->second,cls,q});
    }
    // Preserve the sampled bank. Each route runs first once per pair in three measured passes.
    for (auto& p:tests) std::shuffle(p.order.begin(),p.order.end(),sampler.rng);
    std::vector<Id> actual,expected,cache,buffer,united;
    std::cout<<"trial,stratum,sample,edge1,edge2,order,decoded_count,corrected,decode_ns,scache_ns,replay_ns,equal,decode_digest,scache_digest,replay_digest\n";
    for(int r=-1;r<trials;++r){
        std::shuffle(tests.begin(),tests.end(),sampler.rng);
        for(const auto& p:tests){
            std::array<std::uint64_t,3> times{};
            std::array<char,4> order{};
            for (int j=0;j<3;++j) {
                int path=p.order[(j+r+3)%3];
                order[j]="DSR"[path];
                const auto st=ns();
                if (path==0) idx.decode(p.e,p.f,actual,buffer);
                else if (path==1) singleton_cache_query(p.e,p.f,idx,cached,cache,united);
                else {
                    const auto& gone=oracle.run(p.e,p.f);
                    expected.clear();
                    for(int v:gone) expected.push_back(idx.nodes[v]);
                    std::sort(expected.begin(),expected.end());
                }
                times[path]=ns()-st;
            }
            if(actual!=expected || cache!=expected)
                throw std::runtime_error("Point set mismatch for "+std::to_string(p.e)+","+std::to_string(p.f));
            if(r>=0)std::cout<<r<<','<<labels[p.cls]<<','<<p.id<<','<<p.e<<','<<p.f<<','<<order.data()<<','<<actual.size()<<','
                <<idx.corrected(p.e,p.f)<<','<<times[0]<<','<<times[1]<<','<<times[2]<<",1,"<<digest(actual)<<','<<digest(cache)<<','<<digest(expected)<<'\n';
        }
    }
}
