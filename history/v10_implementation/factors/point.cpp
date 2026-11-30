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
    int n=0;for(auto e:edges)n=std::max(n,1+std::max(e.u,e.v));
    Graph full(std::move(edges),n);std::vector<int> ids;Graph core=induced_core(full,k,ids);
    if(core.edge.size()!=idx.edges.size() || ids.size()!=idx.nodes.size() ||
        !std::equal(ids.begin(),ids.end(),idx.nodes.begin())) throw std::runtime_error("Core projection mismatch");
    for(std::size_t i=0;i<idx.edges.size();++i)if(
        Id(core.edge[i].u)!=idx.edges[i].u || Id(core.edge[i].v)!=idx.edges[i].v)
        throw std::runtime_error("Core edge order mismatch");
    return core;
}

enum Kind {Uniform, NoExcess, ActiveActive, ActiveSilent, PositiveAA, PositiveAS, Stars, NKinds};
const std::array<const char*,NKinds> labels={"uniform","no_excess","aa_bank","as_bank","aa_plus","as_plus","ss_star"};
struct Pair {Id e,f;int cls,id;};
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
    if(argc==3 && std::string(argv[1])=="enumerate"){
        Index idx(argv[2]);
        if(idx.edges.size()>200)throw std::runtime_error("The exhaustive export is for small truth fixtures");
        std::vector<Id> output,buffer;
        for(Id i=0;i<idx.edges.size();++i)for(Id j=i+1;j<idx.edges.size();++j) {
            idx.decode(i,j,output,buffer);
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
    Index idx(argv[1]);Graph g=read_original_core(argv[2],k,idx);Simulator oracle(g,k);
    Sampler sampler(idx,seed);std::vector<Pair> tests;
    for(int cls=0;cls<NKinds;++cls)for(int q=0;q<bound;++q){
        auto p=sampler.random(cls);if(!p)break;tests.push_back({p->first,p->second,cls,q});
    }
    std::vector<Id> actual,expected,buffer;
    std::cout<<"trial,stratum,sample,edge1,edge2,factor_first,decoded_count,corrected,decode_ns,replay_ns,equal,decode_digest,replay_digest\n";
    for(int r=-1;r<trials;++r){
        std::shuffle(tests.begin(),tests.end(),sampler.rng);
        for(auto p:tests){
            std::uint64_t fd=0,rp=0;bool first=(sampler.rng()&1)!=0;
            auto decode=[&]{
                const auto st=ns();idx.decode(p.e,p.f,actual,buffer);fd=ns()-st;
            };
            auto direct=[&]{
                const auto st=ns();const auto& gone=oracle.run(p.e,p.f);
                expected.clear();
                for(int v:gone) expected.push_back(idx.nodes[v]);
                std::sort(expected.begin(),expected.end());rp=ns()-st;
            };
            if(first){decode();direct();}else{direct();decode();}
            if(actual!=expected)throw std::runtime_error("Point set mismatch for "+std::to_string(p.e)+","+std::to_string(p.f));
            if(r>=0)std::cout<<r<<','<<labels[p.cls]<<','<<p.id<<','<<p.e<<','<<p.f<<','<<first<<','<<actual.size()<<','
                <<idx.corrected(p.e,p.f)<<','<<fd<<','<<rp<<",1,"<<digest(actual)<<','<<digest(expected)<<'\n';
        }
    }
}
