// Conditional corona aggregation on the exact post-singleton residual core.
// Optional "complete" mode bypasses the shared-boundary reuse of unchanged outcomes.
#include "frozen/corepair_common.hpp"
#include <limits>
#include <sstream>

struct Metrics {
    u64 active_first = 0, active_candidates = 0, second_edge_checks = 0;
    u64 queries_with_lost_seed = 0, tight_rows = 0, tight_arcs = 0;
    u64 residual_classes = 0, merged_labels = 0, mixed_classes = 0;
    u64 second_edges_active = 0, second_edges_silent = 0;
    u64 residual_peel_arcs = 0, nonempty_classes = 0;
    u64 synergistic_pairs = 0, star_pairs = 0, star_replays = 0;
};
struct FirstIndex {
    vector<Scenario> groups;
    vector<int> seed, component;
    vector<u64> a, silent_bits;
    u64 silent_edges=0;
    bool full;
    FirstIndex(int n, size_t m, bool entire):
        component(n,-1), a(n), silent_bits(entire ? 0 : (m+63)/64), full(entire) {}
    bool silent(Arc arc, const Graph& g, int k) const {
        // Caller already knows the row endpoint was initially positive-slack.
        return full ? (g.degree(arc.v)>k) : ((silent_bits[arc.e/64]>>(arc.e%64))&1);
    }
};
FirstIndex profile(const Graph& g, int k, const vector<int>& bank) {
    FirstIndex out(g.n,g.edge.size(),bank.size()==g.edge.size());
    DSU d(g.n);
    for(auto [u,v]:g.edge) if(g.degree(u)==k && g.degree(v)==k) d.join(u,v);
    for(int u=0;u<g.n;++u) if(g.degree(u)==k) out.component[u]=d.root(u);
    vector<int> index_by_root(g.n,-1);
    for(int edge:bank) {
        auto [u,v]=g.edge[edge];
        int seed=out.component[u]>=0 ? u : (out.component[v]>=0 ? v : -1);
        if(seed<0) {
            ++out.silent_edges;
            if(!out.full) out.silent_bits[edge/64]|=u64(1)<<(edge%64);
            continue;
        }
        int& idx=index_by_root[out.component[seed]];
        if(idx<0) {
            idx=static_cast<int>(out.groups.size());
            out.groups.emplace_back(edge);
            out.seed.push_back(seed);
        }
        ++out.groups[idx].weight;
    }
    Simulator sim(g,k);
    for(auto& sc:out.groups) {
        sim.profile(sc);
        for(int u:sc.fell) out.a[u]+=sc.weight;
    }
    return out;
}

// Surviving original degree-k components never split. Reuse their roots and
// union only newly tight residual vertices with adjacent persistent roots.
struct SparseDSU {
    vector<int> parent,stamp;
    int epoch=0;
    explicit SparseDSU(int n):parent(n),stamp(n,-1){}
    int root(int u) {
        if(stamp[u]!=epoch) {stamp[u]=epoch;parent[u]=-1;}
        return parent[u]<0 ? u : parent[u]=root(parent[u]);
    }
    void join(int x,int y) {
        x=root(x);y=root(y);
        if(x==y) return;
        if(parent[x]>parent[y]) std::swap(x,y);
        parent[x]+=parent[y];parent[y]=x;
    }
};

struct Residual {
    const Graph& g;
    int k;
    vector<unsigned char> first_lost;
    vector<int> missing;
    vector<u64> stamp,dead;
    vector<int> loss,queue;
    u64 epoch=0,visited_arcs=0;
    Residual(const Graph& graph,int degree):g(graph),k(degree),first_lost(g.n),missing(g.n),
        stamp(g.n),dead(g.n),loss(g.n){}
    int degree(int u) const {return g.degree(u)-missing[u];}
    void install(const Scenario& sc) {
        for(int u:sc.fell) first_lost[u]=1;
        for(const Record& rec:sc.boundary) missing[rec.node]=int(rec.unavailable.size());
    }
    void undo(const Scenario& sc) {
        for(int u:sc.fell) first_lost[u]=0;
        for(const Record& rec:sc.boundary) missing[rec.node]=0;
    }
    const vector<int>& peel(int e) {
        ++epoch;queue.clear();
        auto decrement=[&](int u) {
            if(stamp[u]!=epoch) {stamp[u]=epoch;loss[u]=0;}
            if(++loss[u]==degree(u)-k+1) {dead[u]=epoch;queue.push_back(u);}
        };
        auto [u,v]=g.edge[e];
        if(first_lost[u] || first_lost[v]) throw std::logic_error("deleted residual representative");
        decrement(u);decrement(v);
        for(size_t head=0;head<queue.size();++head) {
            int x=queue[head];visited_arcs+=g.degree(x);
            g.each(x,[&](Arc a){
                if(a.e!=e && !first_lost[a.v] && dead[a.v]!=epoch) decrement(a.v);
            });
        }
        return queue;
    }
};

struct Class {
    int representative;
    u64 weight=0,silent=0;
    vector<int> active;
    explicit Class(int e):representative(e){}
};
vector<u64> aggregate(const Graph& g,int k,const FirstIndex& ix,bool reuse,Metrics& stat) {
    vector<u64> out(g.n);
    // First-order support lengths certify an unchanged residual result
    // whenever both original postings fit in the surviving slack.
    struct Posting {int group, missing;};
    vector<vector<Posting>> original_posts(reuse?g.n:0);
    if(reuse) {
        for(int j=0;j<int(ix.groups.size());++j)
            for(const Record& rec:ix.groups[j].boundary)
                original_posts[rec.node].push_back({j,int(rec.unavailable.size())});
        for(auto& row:original_posts)
            std::sort(row.begin(),row.end(),[](Posting a,Posting b){return a.missing>b.missing;});
    }
    SparseDSU classes(g.n);
    Residual residual(g,k);
    vector<int> seen_ix(ix.groups.size(),-1), class_pos(g.n,-1), roots, newly_tight;
    vector<Class> batches;
    vector<std::pair<int,int>> silent_candidates;
    auto base_id=[&](int u){return ix.component[u]>=0 ? ix.component[u] : u;};
    for(int i=0;i<int(ix.groups.size());++i) {
        const auto& first=ix.groups[i]; ++stat.active_first;
        residual.install(first);classes.epoch=i;
        // The first representative is incident to an original tight endpoint,
        // hence at least one endpoint is absent from H_i.
        auto endpoints=g.edge[first.edge];
        if(!residual.first_lost[endpoints.u] && !residual.first_lost[endpoints.v])
            throw std::logic_error("surviving first deletion in active residual");
        newly_tight.clear();
        for(const Record& rec:first.boundary)
            if(residual.degree(rec.node)==k) newly_tight.push_back(rec.node);
        silent_candidates.clear();
        for(int v:newly_tight) {
            ++stat.tight_rows;stat.tight_arcs+=g.degree(v);
            g.each(v,[&](Arc a){
                ++stat.second_edge_checks;
                if(residual.first_lost[a.v]) return;
                const bool other_tight=residual.degree(a.v)==k;
                if(other_tight) classes.join(v,base_id(a.v));
                if(ix.silent(a,g,k) && (!other_tight || v<a.v))
                    silent_candidates.emplace_back(v,a.e);
            });
        }
        roots.clear();batches.clear();
        auto bucket=[&](int vertex,int edge)->Class& {
            int root=classes.root(base_id(vertex));
            if(class_pos[root]<0) {
                class_pos[root]=static_cast<int>(batches.size());
                roots.push_back(root);batches.emplace_back(edge);
            }
            return batches[class_pos[root]];
        };
        auto add_active=[&](int j) {
            ++stat.active_candidates;
            if(residual.first_lost[ix.seed[j]]) {++stat.queries_with_lost_seed;return;}
            const auto& second=ix.groups[j];
            auto& target=bucket(ix.seed[j],second.edge);
            target.active.push_back(j);target.weight+=second.weight;
            stat.second_edges_active+=second.weight;
        };
        if(!reuse) {
            for(int j=i+1;j<int(ix.groups.size());++j) add_active(j);
        } else {
            // Descending length is a conservative bound, not the union test.
            // All admitted candidates still undergo residual class aggregation.
            for(const Record& rec:first.boundary) {
                const int room=g.degree(rec.node)-k-int(rec.unavailable.size());
                for(auto post:original_posts[rec.node]) {
                    if(post.missing<=room) break;
                    const int j=post.group;
                    if(j<=i || seen_ix[j]==i) continue;
                    seen_ix[j]=i;add_active(j);
                }
            }
        }
        for(auto [v,e]:silent_candidates) {
            auto& target=bucket(v,e);
            ++target.weight;++target.silent;++stat.second_edges_silent;
        }
        for(const auto& group:batches) {
            ++stat.residual_classes;
            if(group.active.size()+group.silent>1) ++stat.merged_labels;
            if(!group.active.empty() && group.silent) ++stat.mixed_classes;
            const auto& lost=residual.peel(group.representative);
            if(lost.empty()) throw std::logic_error("tight residual class has empty deletion");
            const u64 weight=u64(first.weight)*group.weight;
            for(int u:lost) out[u]+=weight;
            bool positive=group.silent>0;
            stat.synergistic_pairs+=u64(first.weight)*group.silent;
            for(int j:group.active) {
                const auto& second=ix.groups[j];
                const u64 contribution=u64(first.weight)*second.weight;
                size_t singles=0;
                for(int u:second.fell) {
                    if(residual.first_lost[u]) continue;
                    if(residual.dead[u]!=residual.epoch || out[u]<contribution)
                        throw std::logic_error("residual single-loss monotonicity");
                    out[u]-=contribution;++singles;
                }
                if(lost.size()>singles){positive=true;stat.synergistic_pairs+=contribution;}
            }
            stat.nonempty_classes+=positive;
        }
        for(int r:roots) class_pos[r]=-1;
        residual.undo(first);
    }
    stat.residual_peel_arcs=residual.visited_arcs;
    Simulator sim(g,k);
    for(int v=0;v<g.n;++v) {
        if(g.degree(v)!=k+1) continue;
        int first=-1,second=-1;u64 incident=0;
        g.each(v,[&](Arc a){
            if(!ix.silent(a,g,k)) return;
            if(incident==0) first=a.e;
            if(incident==1) second=a.e;
            ++incident;
        });
        if(incident<2) continue;
        u64 pairs=static_cast<u64>(c2(incident));
        for(int u:sim.run(first,second)) out[u]+=pairs;
        stat.synergistic_pairs+=pairs;stat.star_pairs+=pairs;++stat.star_replays;
    }
    return out;
}

int main(int argc,char** argv) {
    if(argc!=7) {std::cerr<<"residual edges.u32 k bank seed {residual|complete} 1\n";return 2;}
    int k=std::stoi(argv[2]),limit=std::stoi(argv[3]),seed=std::stoi(argv[4]);
    const std::string mode=argv[5];
    if(k<1||limit<0||(mode!="residual"&&mode!="complete")||std::stoi(argv[6])!=1) return 2;
    const double start=clock_s();
    std::ifstream file(argv[1],std::ios::binary|std::ios::ate);
    if(!file) return 3;
    const auto size=file.tellg();
    if(size<0||size%8||size/8>std::numeric_limits<int>::max()/2) return 4;
    file.seekg(0);vector<Edge> input(static_cast<size_t>(size)/8);
    if(size && !file.read(reinterpret_cast<char*>(input.data()),size)) return 4;
    int n=0;for(auto [u,v]:input)n=std::max(n,1+std::max(u,v));
    Graph full(std::move(input),n);
    const double loaded=clock_s();
    vector<int> ids;Graph g=induced_core(full,k,ids);
    const double core_done=clock_s();
    vector<int> bank(g.edge.size());std::iota(bank.begin(),bank.end(),0);
    if(limit>0 && limit<int(bank.size())) {
        std::mt19937 rng(seed);std::shuffle(bank.begin(),bank.end(),rng);
        bank.resize(limit);std::sort(bank.begin(),bank.end());
    }
    const auto B=bank.size();const double selected=clock_s();
    auto ix=profile(g,k,bank);
    Wide base=0,single=0;
    for(u64 a:ix.a){base+=c2(B)-c2(B-a);single+=a;}
    Metrics m;const double profiled=clock_s();
    auto b=aggregate(g,k,ix,mode=="residual",m);
    const double queried=clock_s();
    u64 digest=1469598103934665603ULL,hidden=0;
    Wide extra=0,hidmass=0;
    std::ofstream nodes;
    if(const char* p=std::getenv("PAIRCORE_NODES")) {
        nodes.open(p);if(!nodes) return 5;
        nodes<<"vertex,d_core,a_single,b_union_correction,all_pair_losses\n";
    }
    for(int u=0;u<g.n;++u) {
        const auto a=ix.a[u],bv=b[u];extra+=bv;
        digest^=u64(ids[u]);digest*=1099511628211ULL;digest^=a;digest*=1099511628211ULL;
        digest^=bv;digest*=1099511628211ULL;
        if(!a&&bv){++hidden;hidmass+=bv;}
        if(nodes.is_open()) nodes<<ids[u]<<','<<g.degree(u)<<','<<a<<','<<bv<<','<<dec(c2(B)-c2(B-a)+bv)<<'\n';
    }
    if(nodes.is_open()){nodes.flush();if(!nodes)return 5;}
    const double end=clock_s();rusage ru{};getrusage(RUSAGE_SELF,&ru);
    std::cout<<"mode,k,seed,core_v,core_e,bank,total_pairs,base,extra,total,single_loss,synergy_pairs,both_silent_synergy_pairs,a0_bpos_vertices,a0_bpos_mass,answer_fingerprint,load_s,core_s,selection_s,profile_s,query_s,result_finalize_s,all_in_s,maxrss_kib,active_first,active_candidates,lost_seed_skips,new_tight_rows,new_tight_csr_union_arcs,silent_csr_checks,second_active_edges_weighted,second_silent_edges,residual_classes,reused_labels_classes,mixed_classes,positive_classes,residual_peel_arcs,silent_star_replays\n";
    std::cout<<mode<<','<<k<<','<<seed<<','<<g.n<<','<<g.edge.size()<<','<<B<<','<<dec(c2(B))<<','<<dec(base)<<','<<dec(extra)<<','<<dec(base+extra)<<','<<dec(single)<<','<<m.synergistic_pairs<<','<<m.star_pairs<<','<<hidden<<','<<dec(hidmass)<<','<<digest<<','<<loaded-start<<','<<core_done-loaded<<','<<selected-core_done<<','<<profiled-selected<<','<<queried-profiled<<','<<end-queried<<','<<end-start<<','<<ru.ru_maxrss<<','<<m.active_first<<','<<m.active_candidates<<','<<m.queries_with_lost_seed<<','<<m.tight_rows<<','<<m.tight_arcs<<','<<m.second_edge_checks<<','<<m.second_edges_active<<','<<m.second_edges_silent<<','<<m.residual_classes<<','<<m.merged_labels<<','<<m.mixed_classes<<','<<m.nonempty_classes<<','<<m.residual_peel_arcs<<','<<m.star_replays<<'\n';
}
