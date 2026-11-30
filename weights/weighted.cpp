#include "corepair_common.hpp"
#include <filesystem>
#include <limits>
#include <array>
#include "atomic_csv.hpp"
#include "../factors/index_metadata.hpp"
#include <sstream>

namespace fs = std::filesystem;
using U32 = uint32_t;
constexpr U32 silent_flag = 1U << 31;

template<class T> vector<T> read_array(const fs::path& path) {
    std::ifstream file(path, std::ios::binary | std::ios::ate);
    const auto bytes = file.tellg();
    if (!file || bytes < 0 || bytes % sizeof(T))
        throw std::runtime_error("invalid array: " + path.string());
    vector<T> out(static_cast<size_t>(bytes) / sizeof(T));
    file.seekg(0);
    if (bytes && !file.read(reinterpret_cast<char*>(out.data()), bytes))
        throw std::runtime_error("short array: " + path.string());
    return out;
}

struct PackedEdge { U32 u, v, group; };
static_assert(sizeof(PackedEdge) == 12 && sizeof(Edge) == 8);
struct Index {
    fs::path directory;
    corepair_meta::Identity identity;
    vector<U32> nodes, degree;
    vector<PackedEdge> edges;
    vector<u64> single_off, extra_keys, extra_off, member_off, star_off;
    vector<U32> single, extra, centers, members, star;
    explicit Index(const fs::path& d,int k) : directory(fs::absolute(d)),identity(corepair_meta::Identity::read(d,k)),
        nodes(read_array<U32>(d/"nodes.bin")), degree(read_array<U32>(d/"degrees.bin")),
        edges(read_array<PackedEdge>(d/"edges.bin")), single_off(read_array<u64>(d/"single_off.bin")),
        extra_keys(read_array<u64>(d/"extra_keys.bin")), extra_off(read_array<u64>(d/"extra_off.bin")),
        member_off(read_array<u64>(d/"star_member_off.bin")), star_off(read_array<u64>(d/"star_loss_off.bin")),
        single(read_array<U32>(d/"single_v.bin")), extra(read_array<U32>(d/"extra_v.bin")),
        centers(read_array<U32>(d/"star_center.bin")), members(read_array<U32>(d/"star_member.bin")),
        star(read_array<U32>(d/"star_loss.bin")) {
        auto valid=[](const vector<u64>& offsets, size_t count, size_t payload){
            return offsets.size()==count+1 && offsets.front()==0 && offsets.back()==payload &&
                   std::is_sorted(offsets.begin(),offsets.end());
        };
        if (single_off.empty() || nodes.size()!=degree.size() ||
            !valid(single_off,single_off.size()-1,single.size()) ||
            !valid(extra_off,extra_keys.size(),extra.size()) ||
            !valid(member_off,centers.size(),members.size()) || !valid(star_off,centers.size(),star.size()))
            throw std::runtime_error("inconsistent compact index");
        identity.finish_open(directory);
    }
    void verify_integrity() const {identity.verify_integrity(directory);}
};

struct Plan { std::string id, model; U32 scale=0, seed=0, percent=100; };
vector<Plan> plans(const fs::path& input) {
    std::ifstream file(input);
    if (!file) throw std::runtime_error("plan not found");
    std::string line;
    vector<Plan> tasks;
    while (std::getline(file,line)) {
        if (line.empty() || line.front()=='#') continue;
        std::istringstream parser(line); Plan q;
        if (!(parser>>q.id>>q.model>>q.scale>>q.seed>>q.percent) || q.percent>100)
            throw std::runtime_error("invalid plan: " + line);
        tasks.push_back(q);
    }
    return tasks;
}

u64 splitmix(u64 x) {
    x += 0x9e3779b97f4a7c15ULL; x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
    x=(x^(x>>27))*0x94d049bb133111ebULL; return x^(x>>31);
}

struct Moment {
    Wide sum=0, square=0;
    void add(U32 w) {sum+=w; square+=Wide(w)*w;}
    void add(const Moment& other) {sum+=other.sum; square+=other.square;}
    Wide pairs() const {return (sum*sum-square)/2;}
};
struct Weights { vector<U32> values; Moment all; size_t eligible=0; };
template<typename E, typename D>
Weights make_weights(const vector<E>& edges, const D& degree, const Plan& plan) {
    if (plan.model!="unit" && plan.model!="inverse" && plan.model!="skew")
        throw std::runtime_error("unknown weight model");
    Weights w; w.values.resize(edges.size());
    vector<unsigned char> member;
    if (plan.percent!=100) {
        vector<int> order(edges.size()); std::iota(order.begin(),order.end(),0);
        std::mt19937 rng(71); std::shuffle(order.begin(),order.end(),rng);
        member.resize(edges.size());
        for(size_t j=0;j<edges.size()*plan.percent/100;++j) member[order[j]]=1;
    }
    for(size_t e=0;e<edges.size();++e){
        if (!member.empty() && !member[e]) continue;
        U32 value=1;
        if(plan.model=="inverse") {
            const u64 degrees=u64(degree[edges[e].u])+degree[edges[e].v];
            value=std::max<u64>(1,u64(plan.scale)/degrees);
        } else if(plan.model=="skew") {
            const u64 bucket=splitmix(u64(e)^(u64(plan.seed)<<32))%1000;
            value=bucket<10 ? 256 : (bucket<100 ? 16 : 1);
        }
        ++w.eligible; w.values[e]=value; w.all.add(value);
    }
    return w;
}

struct Ledger {
    vector<Moment> single;
    vector<Wide> excess;
    size_t closures=0;
    explicit Ledger(size_t n):single(n),excess(n){}
};
Ledger factor_project(const Index& idx, const Weights& w) {
    Ledger out(idx.nodes.size());
    vector<Moment> group(idx.single_off.size()-1);
    for(size_t e=0;e<idx.edges.size();++e){
        const U32 i=idx.edges[e].group;
        if(!(i&silent_flag)) group[i].add(w.values[e]);
    }
    for(size_t i=0;i<group.size();++i)
        for(u64 j=idx.single_off[i];j<idx.single_off[i+1];++j) out.single[idx.single[j]].add(group[i]);
    auto group_weight=[&](U32 token)->Wide {
        return (token&silent_flag) ? Wide(w.values[token&~silent_flag]) : group[token].sum;
    };
    for(size_t i=0;i<idx.extra_keys.size();++i) {
        const auto key=idx.extra_keys[i];
        const Wide product=group_weight(U32(key>>32))*group_weight(U32(key));
        for(u64 j=idx.extra_off[i];j<idx.extra_off[i+1];++j) out.excess[idx.extra[j]]+=product;
    }
    for(size_t i=0;i<idx.centers.size();++i) {
        Moment moment;
        for(u64 j=idx.member_off[i];j<idx.member_off[i+1];++j) moment.add(w.values[idx.members[j]]);
        const Wide mass=moment.pairs();
        for(u64 j=idx.star_off[i];j<idx.star_off[i+1];++j) out.excess[idx.star[j]]+=mass;
    }
    return out;
}

struct Core {
    Graph graph; vector<int> nodes,degree;
    Core(Graph core,vector<int> ids): graph(std::move(core)), nodes(std::move(ids)),degree(nodes.size()) {
        for(int v=0;v<graph.n;++v)degree[v]=graph.degree(v);
    }
};
Core load_core(const fs::path& f,int k) {
    if(fs::file_size(f)/8>INT32_MAX/2) throw std::runtime_error("CSR exceeds signed 32-bit arc range");
    auto edges=read_array<Edge>(f);
    int n=0;
    for(auto edge:edges)n=std::max(n,1+std::max(edge.u,edge.v));
    Graph full(std::move(edges),n);
    vector<int> ids;
    auto core=induced_core(full,k,ids);
    return Core(std::move(core),std::move(ids));
}

// From-scratch weighted baseline. Profiling, star grouping and certified pair
// replay feed weighted ledger columns directly. No explanation tables are built.
Ledger fused_solve(const Core& core,int k,const Weights& w) {
    const auto& g=core.graph;
    const auto& degree=core.degree;
    Ledger out(g.n);
    vector<Scenario> active;
    vector<Moment> moments;
    {
        DSU corona(g.n);
        for(auto [u,v]:g.edge) if(degree[u]==k && degree[v]==k) corona.join(u,v);
        std::unordered_map<int,int> groups;
        for(size_t e=0;e<g.edge.size();++e) {
            if(!w.values[e])continue;
            const auto [u,v]=g.edge[e];
            const int seed=degree[u]==k ? u : (degree[v]==k ? v : -1);
            if(seed<0)continue;
            auto result=groups.emplace(corona.root(seed),int(active.size()));
            if(result.second) {active.emplace_back(int(e));moments.push_back({});}
            moments[result.first->second].add(w.values[e]);
        }
    }
    vector<vector<Entry>> posting(g.n);
    Simulator sim(g,k);
    for(size_t i=0;i<active.size();++i) {
        sim.profile(active[i]); ++out.closures;
        for(int v:active[i].fell)out.single[v].add(moments[i]);
        for(const auto& record:active[i].boundary)
            posting[record.node].push_back({int(i),&record});
    }
    std::unordered_set<u64> corrected;
    auto insert=[&](U32 a,U32 b){ if(a>b)std::swap(a,b); corrected.insert((u64(a)<<32)|b); };
    vector<Arc> silent;
    for(int v=0;v<g.n;++v) {
        const int slack=degree[v]-k;
        if(slack==0)continue;
        auto& P=posting[v];
        std::sort(P.begin(),P.end(),[](const Entry&a,const Entry&b){return a.record->unavailable.size()>b.record->unavailable.size();});
        for(size_t i=0;i<P.size();++i)for(size_t j=i+1;j<P.size();++j){
            if(P[i].record->unavailable.size()+P[j].record->unavailable.size()<=size_t(slack))break;
            if(witnesses(*P[i].record,*P[j].record,slack))insert(P[i].group,P[j].group);
        }
        if(slack!=1 && (P.empty() || P.front().record->unavailable.size()!=size_t(slack))) continue;
        silent.clear();
        g.each(v,[&](Arc arc){if(degree[arc.v]>k && w.values[arc.e])silent.push_back(arc);});
        if(slack==1 && silent.size()>=2) {
            Moment z;for(const auto arc:silent) z.add(w.values[arc.e]);
            Wide delta=z.pairs();
            const auto& fallen=sim.run(silent[0].e,silent[1].e); ++out.closures;
            for(int x:fallen)out.excess[x]+=delta;
        }
        for(const Entry& e:P) {
            const auto& lost=e.record->unavailable;
            if(lost.size()<size_t(slack))break;
            for(const auto arc:silent)
                if(!std::binary_search(lost.begin(),lost.end(),arc.v))
                    insert(e.group,silent_flag|U32(arc.e));
        }
    }
    const vector<int> empty;
    for(u64 key:corrected) {
        const U32 i=U32(key>>32), j=U32(key);
        const bool quiet=j&silent_flag;
        const int right=quiet ? int(j&~silent_flag):active[j].edge;
        const auto& right_fall=quiet ? empty : active[j].fell;
        const Wide mass=moments[i].sum*(quiet ? Wide(w.values[right]):moments[j].sum);
        const auto& fallen=sim.run(active[i].edge,right); ++out.closures;
        for(int v:fallen) {
            if(!std::binary_search(active[i].fell.begin(),active[i].fell.end(),v) &&
               !std::binary_search(right_fall.begin(),right_fall.end(),v)) out.excess[v]+=mass;
        }
    }
    return out;
}

// Two 128-bit words suffice for any addressable number of 128-bit vertex rows.
struct DiagnosticSum {
    Wide low = 0, high = 0;
    void operator+=(Wide addend) {
        const Wide previous = low;
        low += addend;
        high += low < previous;
    }
};
std::string dec(const DiagnosticSum& sum) {
    if (!sum.high) return dec(sum.low);
    std::array<u64,4> limbs{u64(sum.high >> 64), u64(sum.high), u64(sum.low >> 64), u64(sum.low)};
    std::string digits;
    while (std::any_of(limbs.begin(), limbs.end(), [](u64 x) { return x != 0; })) {
        unsigned remainder = 0;
        for (auto& limb : limbs) {
            const Wide dividend = (Wide(remainder) << 64) | limb;
            limb = u64(dividend / 10);
            remainder = unsigned(dividend % 10);
        }
        digits.push_back(char('0' + remainder));
    }
    std::reverse(digits.begin(), digits.end());
    return digits;
}

struct Totals {
    DiagnosticSum single, excess, total;
    u64 fingerprint = 1469598103934665603ULL;
};
template<class IDs,class Degrees,class Visit>
void visit_weighted_rows(const IDs& ids, const Degrees& degree, const Ledger& ledger,
                         const Weights& w, Visit visit) {
    const Wide pair_mass = w.all.pairs();
    for (size_t v=0; v<ids.size(); ++v) {
        const auto& a = ledger.single[v];
        const Moment surviving{w.all.sum-a.sum, w.all.square-a.square};
        const Wide b = ledger.excess[v];
        visit(ids[v], degree[v], a.sum, b, pair_mass-surviving.pairs()+b);
    }
}
template<class IDs,class Degrees>
void write_weighted_rows(const IDs& ids, const Degrees& degree, const Ledger& ledger,
                         const Weights& w, const fs::path& rows) {
    if (rows.empty()) return;
    AtomicCsv file(rows);
    auto& out = file.stream();
    out << "vertex,d_core,a_single,b_union_correction,all_pair_losses\n";
    visit_weighted_rows(ids, degree, ledger, w, [&](auto id, auto d, Wide a, Wide b, Wide total) {
        out << id << ',' << d << ',' << dec(a) << ',' << dec(b) << ',' << dec(total) << '\n';
    });
    file.commit();
}
template<class IDs,class Degrees>
Totals summarize(const IDs& ids, const Degrees& degree, const Ledger& ledger, const Weights& w) {
    Totals result;
    auto hash = [&](u64 x) { result.fingerprint = (result.fingerprint ^ x) * 1099511628211ULL; };
    visit_weighted_rows(ids, degree, ledger, w, [&](auto id, auto, Wide a, Wide b, Wide total) {
        result.single += a;
        result.excess += b;
        result.total += total;
        hash(id);
        for (Wide field : {a, b, total}) { hash(u64(field)); hash(u64(field >> 64)); }
    });
    return result;
}

template<typename EdgeType,typename IDs,typename Degree,typename Project>
void batch(const vector<EdgeType>& edges,const IDs& nodes,const Degree& degree,
           const vector<Plan>& plan, Project project, const char* mode,double setup,const fs::path& folder) {
    for(const auto& q:plan) {
        const double start=clock_s();
        auto w=make_weights(edges,degree,q); const double prepared=clock_s();
        auto ledger=project(w); const double projected=clock_s();
        const auto totals=summarize(nodes,degree,ledger,w);
        if (!folder.empty()) write_weighted_rows(nodes,degree,ledger,w,folder/(q.id+".csv"));
        const double done=clock_s();
        struct rusage usage{}; getrusage(RUSAGE_SELF,&usage);
        std::cout<<mode<<','<<q.id<<','<<q.model<<','<<q.scale<<','<<q.seed<<','<<q.percent<<','
          <<nodes.size()<<','<<edges.size()<<','<<w.eligible<<','<<dec(w.all.sum)<<','<<dec(w.all.square)<<','
          <<dec(w.all.pairs())<<','<<dec(totals.single)<<','<<dec(totals.excess)<<','<<dec(totals.total)<<','
          <<totals.fingerprint<<','<<ledger.closures<<','<<setup<<','<<prepared-start<<','<<projected-prepared
          <<','<<done-projected<<','<<done-start<<','<<usage.ru_maxrss<<'\n';
    }
}

int main(int argc,char** argv) try {
    if(argc!=5 && argc!=6) throw std::runtime_error("weighted {resident|direct} index_dir|graph.u32 k plan.txt [rows_dir]");
    const std::string mode=argv[1]; const int k=std::stoi(argv[3]);if(k<1)throw std::runtime_error("invalid k");
    const auto plan=plans(argv[4]); const fs::path folder=argc==6 ? argv[5]:"";
    if(!folder.empty())fs::create_directories(folder);
    std::cout.precision(9);
    std::cout<<"mode,id,model,scale,seed,percent,n,m,eligible,weight_sum,weight_square_sum,pair_mass,"
             <<"weighted_single,weighted_excess,weighted_total,full_ledger_fingerprint,peel_calls,setup_s,"
             <<"weight_s,projection_s,finalize_s,query_s,maxrss_kib\n";
    const double start=clock_s();
    if(mode=="resident") {
        Index idx(argv[2],k);const double setup=clock_s()-start;
        batch(idx.edges,idx.nodes,idx.degree,plan,[&](const auto& w){return factor_project(idx,w);},
              "resident",setup,folder);
    } else if(mode=="direct") {
        auto core=load_core(argv[2],k);const double setup=clock_s()-start;
        batch(core.graph.edge,core.nodes,core.degree,plan,[&](const auto& w){return fused_solve(core,k,w);},
              "direct",setup,folder);
    } else throw std::runtime_error("unknown engine");
    return 0;
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 2;}
