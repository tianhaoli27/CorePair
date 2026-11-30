#define COREPAIR_SESSION
#include "weighted_rca.cpp"
#include "../factors/index.hpp"
#include "factor_projection.hpp"
#include <optional>
#include <time.h>

u64 now_ns() {
    timespec t{};
    if (clock_gettime(CLOCK_MONOTONIC, &t)) throw std::runtime_error("clock_gettime");
    return u64(t.tv_sec) * 1000000000ULL + t.tv_nsec;
}
struct Request {
    std::string id, kind;
    U32 scale{}, seed{};
    fs::path input;
};
vector<Request> read_requests(const fs::path& path) {
    std::ifstream in(path);
    vector<Request> requests;
    std::string line;
    while (std::getline(in,line)) {
        std::istringstream parser(line);
        Request r;
        std::string name;
        if (!(parser >> r.id >> r.kind >> r.scale >> r.seed >> name))
            throw std::runtime_error("malformed request");
        if (name != "-") r.input = path.parent_path()/name;
        requests.push_back(r);
    }
    if (!in.eof() || requests.empty()) throw std::runtime_error("missing requests");
    return requests;
}
void generate_mask(size_t m, U32 pct, U32 seed, const fs::path& path) {
    if (pct > 100 || m > INT32_MAX) throw std::runtime_error("invalid mask size");
    vector<int> order(m);
    std::iota(order.begin(),order.end(),0);
    std::mt19937 rng(seed);
    std::shuffle(order.begin(),order.end(),rng);
    vector<unsigned char> bits((m+7)/8);
    for (size_t j=0;j<m*pct/100;++j) bits[order[j]/8] |= (1U << (order[j]%8));
    std::ofstream out(path,std::ios::binary);
    out.exceptions(std::ios::badbit|std::ios::failbit);
    out.write(reinterpret_cast<const char*>(bits.data()),bits.size());
    out.close();
}
template<class Edges, class Degrees>
Weights policy_weights(const Request& r, const Edges& edges, const Degrees& degree) {
    if (r.kind != "bitmap")
        return make_weights(edges,degree,Plan{r.id,r.kind,r.scale,r.seed,100});
    const auto bits = read_array<unsigned char>(r.input);
    if (bits.size() != (edges.size()+7)/8) throw std::runtime_error("invalid bank size");
    Weights w;
    w.values.resize(edges.size());
    for (size_t e=0;e<edges.size();++e) {
        U32 value=(bits[e/8]>>(e%8)) & 1U;
        w.values[e]=value;
        w.eligible+=value;
    }
    w.all.sum=w.eligible;
    w.all.square=w.eligible;
    return w;
}
struct Reply {
    DiagnosticSum single, excess, total;
    u64 fingerprint=1469598103934665603ULL;
    size_t members=0, points=0, peels=0;
    u64 weight_ns=0, project_ns=0;
};
template<class Edges, class IDs, class Degrees, class Project>
Reply aggregate_request(const Request& r, const Edges& edges, const IDs& ids, const Degrees& degree,
                        Project project, const fs::path& output) {
    const u64 t0=now_ns();
    auto w=policy_weights(r,edges,degree);
    const u64 t1=now_ns();
    auto ledger=project(w);
    const u64 t2=now_ns();
    auto totals=summarize(ids,degree,ledger,w);
    write_weighted_rows(ids,degree,ledger,w,output);
    return {totals.single,totals.excess,totals.total,totals.fingerprint,
            w.eligible,0,ledger.closures,t1-t0,t2-t1};
}
template<class Lookup>
Reply point_request(const Request& r, Lookup lookup, const fs::path& output) {
    std::ifstream in(r.input);
    if (!in) throw std::runtime_error("missing point requests");
    std::ofstream rows;
    if (!output.empty()) {
        rows.open(output);
        rows.exceptions(std::ios::badbit|std::ios::failbit);
    }
    vector<U32> answer, temp;
    Reply reply;
    U32 e,f;
    auto add=[&](u64 x) {reply.fingerprint=(reply.fingerprint^x)*1099511628211ULL;};
    while (in>>e>>f) {
        lookup(e,f,answer,temp);
        add(e);add(f);add(answer.size());
        if (rows.is_open()) rows<<e<<','<<f;
        for (U32 v:answer) {add(v);if (rows.is_open()) rows<<','<<v;}
        if (rows.is_open()) rows<<'\n';
        ++reply.points;
        reply.total+=answer.size();
    }
    if (!in.eof() || reply.points!=1024) throw std::runtime_error("invalid point trace");
    return reply;
}
int main(int argc, char** argv) try {
    if (argc == 6 && std::string(argv[1])=="mask") {
        generate_mask(std::stoull(argv[2]),std::stoul(argv[3]),std::stoul(argv[4]),argv[5]);
        return 0;
    }
    if (argc!=6 && argc!=7) throw std::runtime_error("session A|B|C GRAPH|INDEX K REQUESTS ORIGIN_NS [EXPORT_DIR]");
    const std::string mode=argv[1];
    const int k=std::stoi(argv[3]);
    if (k<=0 || (mode!="A" && mode!="B" && mode!="C")) throw std::runtime_error("invalid plan or k");
    const auto requests=read_requests(argv[4]);
    const u64 origin=std::stoull(argv[5]);
    const fs::path folder=argc==7 ? argv[6] : "";
    if (!folder.empty()) fs::create_directories(folder);
    std::optional<factors::Index> index;
    std::optional<Core> core;
    const u64 loading=now_ns();
    if (mode=="C") index.emplace(argv[2],k);
    else core.emplace(load_core(argv[2],k));
    const u64 ready=now_ns();
    std::cout<<"step,id,kind,eligible,points,single,excess,total,fingerprint,peels,load_ns,"
             <<"weight_ns,project_ns,operation_ns,resident_prefix_ns,cold_prefix_ns,rss_kib\n";
    size_t step=0;
    for (const auto& req:requests) {
        auto output=folder.empty()?fs::path{}:folder/(req.id+".csv");
        const u64 begin=now_ns();
        Reply reply;
        if (req.kind=="points") {
            if (index) {
                reply=point_request(req,[&](U32 e,U32 f,auto& ans,auto& tmp){index->decode(e,f,ans,tmp);},output);
            } else {
                Simulator rollback(core->graph,k);
                reply=point_request(req,[&](U32 e,U32 f,auto& ans,auto&) {
                    if (e==f || std::max(e,f)>=core->graph.edge.size()) throw std::runtime_error("invalid pair");
                    const auto& gone=rollback.run(e,f);
                    ans.clear();
                    for (int v:gone) ans.push_back(core->nodes[v]);
                    std::sort(ans.begin(),ans.end());
                },output);
                reply.peels=reply.points;
            }
        } else if (index) {
            reply=aggregate_request(req,index->edges,index->nodes,index->degrees,
                        [&](const auto& w){return project_open_index(*index,w);},output);
        } else {
            reply=aggregate_request(req,core->graph.edge,core->nodes,core->degree,
                        [&](const auto& w){return mode=="A" ? weighted_guarded(*core,k,w) : fused_solve(*core,k,w);},output);
        }
        const u64 end=now_ns();
        rusage usage{};
        getrusage(RUSAGE_SELF,&usage);
        std::cout<<++step<<','<<req.id<<','<<req.kind<<','<<reply.members<<','<<reply.points<<','
                 <<dec(reply.single)<<','<<dec(reply.excess)<<','<<dec(reply.total)<<','<<reply.fingerprint<<','
                 <<reply.peels<<','<<ready-loading<<','<<reply.weight_ns<<','<<reply.project_ns<<','
                 <<end-begin<<','<<end-ready<<','<<end-origin<<','<<usage.ru_maxrss<<'\n';
    }
    return 0;
} catch (const std::exception& e) {std::cerr<<e.what()<<'\n';return 2;}
