// ABI-compatible indexstar query on a simple undirected, canonically ordered input.
// Silent failures have an empty closure and two single-neighbor boundary records.
// We reconstruct those records at their endpoints from CSR and bank membership.
#include "corepair_common.hpp"
#include <limits>

using Token = uint32_t;
constexpr Token silent_tag = Token(1) << 31;
Token silent_token(int edge) { return silent_tag | Token(edge); }
u64 pair_key(Token a, Token b) {
    if (a > b) std::swap(a, b);
    return (u64(a) << 32) | b;
}

struct Factors {
    bool enabled;
    std::ofstream members, singles, extra, star_members, star_losses;
    explicit Factors(const char* root) : enabled(root != nullptr) {
        if (!enabled) return;
        std::filesystem::path dir(root);
        std::filesystem::create_directories(dir);
        members.open(dir/"edges.csv"); singles.open(dir/"single.csv"); extra.open(dir/"extra.csv");
        star_members.open(dir/"star_groups.csv"); star_losses.open(dir/"star_nodes.csv");
        if (!members || !singles || !extra || !star_members || !star_losses)
            throw std::runtime_error("cannot open factor files");
        members<<"core_edge,u,v,group\n"; singles<<"group,vertex\n"; extra<<"group1,group2,vertex\n";
        star_members<<"center,group\n"; star_losses<<"center,vertex\n";
    }
    void flush() {
        if (!enabled) return;
        for (auto* s : {&members,&singles,&extra,&star_members,&star_losses}) {
            s->flush(); if (!*s) throw std::runtime_error("factor write failed");
        }
    }
};

// Full banks need no edge-indexed lookup at all. A partial bank needs one bit per
// core edge for silent members. Populating the bit once avoids B-dependent CSR scans.
struct SilentBank {
    const Graph& graph;
    int k;
    bool full;
    vector<u64> bits;
    SilentBank(const Graph& g, int threshold, bool full_bank)
      : graph(g), k(threshold), full(full_bank), bits(full ? 0 : (g.edge.size()+63)/64) {}
    void mark(int e) { if (!full) bits[e/64] |= u64(1) << (e%64); }
    bool contains(Arc link) const {
        if (!full) return (bits[link.e/64] >> (link.e%64)) & 1;
        // Called only at a vertex of positive slack.
        return graph.degree(link.v)>k;
    }
};

struct ProfileSet {
    vector<Scenario> active;
    vector<u64> a;
    SilentBank quiet;
    u64 silent=0, explicit_posts=0;
    ProfileSet(const Graph& graph, int k, bool full) : a(graph.n), quiet(graph,k,full) {}
};

ProfileSet build_profiles(const Graph& g, int k, const vector<int>& bank,
                          const vector<int>& ids, Factors& factors) {
    ProfileSet profiles(g,k,bank.size()==g.edge.size());
    DSU corona(g.n);
    for (auto [u,v] : g.edge)
        if (g.degree(u)==k && g.degree(v)==k) corona.join(u,v);
    std::unordered_map<int, int> active_index;
    for (int edge : bank) {
        const auto [u,v]=g.edge[edge];
        const int seed = g.degree(u)==k ? u : (g.degree(v)==k ? v : -1);
        Token group;
        if (seed<0) {
            ++profiles.silent; profiles.quiet.mark(edge); group=silent_token(edge);
        } else {
            const int component=corona.root(seed);
            auto [it,fresh]=active_index.emplace(component,static_cast<int>(profiles.active.size()));
            if (fresh) profiles.active.emplace_back(edge);
            group=it->second;
            ++profiles.active[group].weight;
        }
        if (factors.enabled) factors.members<<edge<<','<<ids[u]<<','<<ids[v]<<','<<group<<'\n';
    }
    Simulator sim(g,k);
    for (size_t group=0; group<profiles.active.size(); ++group) {
        Scenario& sc=profiles.active[group];
        sim.profile(sc);
        if (sc.fell.empty()) throw std::logic_error("active edge has no follower");
        profiles.explicit_posts += sc.boundary.size();
        for (int v : sc.fell) {
            profiles.a[v]+=sc.weight;
            if (factors.enabled) factors.singles<<group<<','<<ids[v]<<'\n';
        }
    }
    return profiles;
}

struct Access { u64 csr_rows=0, csr_arcs=0; };
Result query(const Graph& g, int k, const vector<int>& ids, const ProfileSet& profiles,
             Factors& factors, Access& access) {
    Result out; out.node.resize(g.n);
    Simulator sim(g,k);
    vector<vector<Entry>> posting(g.n);
    for (int i=0; i<static_cast<int>(profiles.active.size()); ++i)
        for (const Record& boundary : profiles.active[i].boundary)
            posting[boundary.node].push_back({i,&boundary});
    std::unordered_set<u64> touched;
    vector<Arc> silent_neighbors;
    for (int v=0; v<g.n; ++v) {
        const int slack=g.degree(v)-k;
        if (slack==0) continue; // every survivor at slack zero has an empty boundary
        auto& items=posting[v];
        std::sort(items.begin(),items.end(),[](const Entry& a,const Entry& b) {
            return a.record->unavailable.size()>b.record->unavailable.size();
        });
        for (size_t i=0; i<items.size(); ++i) {
            const Entry& a=items[i];
            for (size_t j=i+1; j<items.size(); ++j) {
                const Entry& b=items[j];
                if (int(a.record->unavailable.size()+b.record->unavailable.size())<=slack) break;
                ++out.scans;
                if (witnesses(*a.record,*b.record,slack)) {
                    touched.insert(pair_key(a.group,b.group)); ++out.witnesses;
                }
            }
        }
        // With one silent edge, the active record must already attain slack.
        if (slack!=1 && (items.empty() || int(items.front().record->unavailable.size())!=slack))
            continue;
        silent_neighbors.clear(); ++access.csr_rows; access.csr_arcs+=g.degree(v);
        g.each(v,[&](Arc arc) {
            if (profiles.quiet.contains(arc)) silent_neighbors.push_back(arc);
        });
        if (slack==1 && silent_neighbors.size()>=2) {
            const auto& gone=sim.run(silent_neighbors[0].e,silent_neighbors[1].e);
            const u64 weight=c2(silent_neighbors.size());
            out.extra+=Wide(gone.size())*weight;
            out.pairs+=weight; out.silent_synergy+=weight; out.group_pairs+=weight;
            out.witnesses+=weight; ++out.replays; ++out.stars;
            out.max_extra=std::max<u64>(out.max_extra,gone.size());
            for (int x:gone) {
                out.node[x]+=weight;
                if (factors.enabled) factors.star_losses<<ids[v]<<','<<ids[x]<<'\n';
            }
            if (factors.enabled) for (Arc s : silent_neighbors)
                factors.star_members<<ids[v]<<','<<silent_token(s.e)<<'\n';
        }
        for (const Entry& a : items) {
            const auto& unavailable=a.record->unavailable;
            if (int(unavailable.size())<slack) break;
            for (Arc s : silent_neighbors) {
                ++out.scans;
                if (!std::binary_search(unavailable.begin(),unavailable.end(),s.v)) {
                    touched.insert(pair_key(a.group,silent_token(s.e))); ++out.witnesses;
                }
            }
        }
    }
    const vector<int> empty;
    for (u64 key : touched) {
        Token i=static_cast<Token>(key>>32), j=static_cast<Token>(key);
        const Scenario& a=profiles.active.at(i);
        const bool silent=(j & silent_tag)!=0;
        const Scenario* b=silent ? nullptr : &profiles.active.at(j);
        const int e2=b ? b->edge : int(j & ~silent_tag);
        const auto& b_gone=b ? b->fell : empty;
        const u64 weight=u64(a.weight)*(b ? b->weight : 1);
        const int union_size=int(a.fell.size()+b_gone.size())-overlap(a.fell,b_gone);
        const auto& joint=sim.run(a.edge,e2);
        const int excess=int(joint.size())-union_size;
        if (excess<=0) throw std::logic_error("certified witness without excess");
        out.extra+=Wide(excess)*weight; out.pairs+=weight; ++out.group_pairs; ++out.replays;
        out.max_extra=std::max<u64>(out.max_extra,excess);
        for (int v:joint) {
            if (std::binary_search(a.fell.begin(),a.fell.end(),v) ||
                std::binary_search(b_gone.begin(),b_gone.end(),v)) continue;
            out.node[v]+=weight;
            if (factors.enabled) factors.extra<<i<<','<<j<<','<<ids[v]<<'\n';
        }
    }
    return out;
}

int main(int argc,char** argv) {
    if (argc!=7 || std::string(argv[5])!="indexstar") {
        std::cerr<<"paircore_implicit edges.u32 k bank seed indexstar reps\n"; return 2;
    }
    int k=std::stoi(argv[2]), bank=std::stoi(argv[3]),seed=std::stoi(argv[4]),reps=std::stoi(argv[6]);
    if (k<1 || bank<0 || reps<1) return 2;
    const double load=clock_s();
    std::ifstream in(argv[1],std::ios::binary|std::ios::ate); if (!in) return 3;
    const auto size=in.tellg();
    if (size<0 || size%8!=0 || size/8>std::numeric_limits<int>::max()/2) return 4;
    in.seekg(0); vector<Edge> es(size_t(size)/8);
    if (size && !in.read(reinterpret_cast<char*>(es.data()),size)) return 4;
    int n=0; for (auto [u,v]:es) n=std::max(n,1+std::max(u,v));
    Graph full(std::move(es),n); const double before=clock_s();
    vector<int> ids; Graph g=induced_core(full,k,ids);const double core_done=clock_s();
    vector<int> edges(g.edge.size()); std::iota(edges.begin(),edges.end(),0);
    if (bank>0 && bank<int(edges.size())) {
        std::mt19937 rng(seed); std::shuffle(edges.begin(),edges.end(),rng);
        edges.resize(bank); std::sort(edges.begin(),edges.end());
    }
    const double selected=clock_s(); const u64 B=edges.size();
    std::cout<<"rep,k,seed,vertices,edges,core_v,core_e,bank,groups,profile_items,total_pairs,base,extra,total,synergy_pairs,witness_hits,join_scans,load_s,core_s,profile_s,query_s,including_core_s,mode,single_loss,overlap_loss,silent_scenarios,both_silent_synergy_pairs,zero_loss_pairs,union_only_nonempty_pairs,corrected_group_pairs,max_extra,a0_bpos_vertices,a0_bpos_mass,a_pos_vertices,b_pos_vertices,first_order_coefficient,second_order_positive,second_order_negative,global_all_edges_total,maxrss_kib,joint_replays,silent_star_count,selection_s,result_finalize_s,all_in_s,answer_fingerprint,explicit_active_profiles,explicit_active_posts,virtual_silent_posts,csr_probe_rows,csr_probe_arcs,bank_bit_bytes\n";
    for (int rep=0;rep<reps;++rep) {
        const double st=clock_s();
        Factors factors(rep==0 ? std::getenv("PAIRCORE_FACTORS") : nullptr);
        const auto profiles=build_profiles(g,k,edges,ids,factors);
        const auto& tails=profiles.a;
        Wide base=0,single=0,neg=0;
        for (u64 count:tails) {base+=c2(B)-c2(B-count);single+=count;neg+=c2(count);}
        Access access;
        const double qstart=clock_s();
        const auto res=query(g,k,ids,profiles,factors,access); factors.flush();
        const double end=clock_s();
        u64 hidden=0,first_hit=0,second_hit=0,digest=1469598103934665603ULL;
        Wide hidden_mass=0,pos=0,negative=0;
        std::ofstream nodes;
        if (const char* file=std::getenv("PAIRCORE_NODES")) {
            nodes.open(file); if (!nodes) throw std::runtime_error("node output open failure");
            nodes<<"vertex,d_core,a_single,b_union_correction,all_pair_losses\n";
        }
        for (int v=0;v<g.n;v++) {
            const Wide marginal=c2(B)-c2(B-tails[v]), bval=res.node[v];
            digest^=u64(ids[v]);digest*=1099511628211ULL;
            digest^=tails[v];digest*=1099511628211ULL;digest^=u64(bval);digest*=1099511628211ULL;
            if (bval>0) ++second_hit;
            if (tails[v]>0) ++first_hit;
            if (tails[v]==0 && bval>0) {++hidden;hidden_mass+=bval;}
            Wide lost=c2(tails[v]);if (bval>=lost) pos+=bval-lost; else negative+=lost-bval;
            if (nodes.is_open()) nodes<<ids[v]<<','<<g.degree(v)<<','<<tails[v]<<','<<dec(bval)<<','<<dec(marginal+bval)<<'\n';
        }
        if (nodes.is_open()) {nodes.flush(); if (!nodes) throw std::runtime_error("node output write failure");}
        const double finalized=clock_s();struct rusage ru{};getrusage(RUSAGE_SELF,&ru);
        const Wide total=base+res.extra, zero=c2(profiles.silent)-res.silent_synergy;
        std::cout<<rep<<','<<k<<','<<seed<<','<<n<<','<<full.edge.size()<<','<<g.n<<','<<g.edge.size()<<','<<B<<','<<profiles.active.size()+profiles.silent<<','<<profiles.explicit_posts+2*profiles.silent<<','<<dec(c2(B))<<','<<dec(base)<<','<<dec(res.extra)<<','<<dec(total)<<','<<res.pairs<<','<<res.witnesses<<','<<res.scans<<','<<before-load<<','<<core_done-before<<','<<qstart-st<<','<<end-qstart<<','<<end-st+core_done-before<<",indexstar_implicit,"<<dec(single)<<','<<dec(neg)<<','<<profiles.silent<<','<<res.silent_synergy<<','<<dec(zero)<<','<<dec(c2(B)-zero-res.pairs)<<','<<res.group_pairs<<','<<res.max_extra<<','<<hidden<<','<<dec(hidden_mass)<<','<<first_hit<<','<<second_hit<<','<<dec(single)<<','<<dec(pos)<<','<<dec(negative)<<','<<(B==g.edge.size()?dec(total+Wide(full.edge.size()-g.edge.size())*single):"")<<','<<ru.ru_maxrss<<','<<res.replays<<','<<res.stars<<','<<selected-core_done<<','<<finalized-end<<','<<finalized-st+selected-load<<','<<digest<<','<<profiles.active.size()<<','<<profiles.explicit_posts<<','<<2*profiles.silent<<','<<access.csr_rows<<','<<access.csr_arcs<<','<<profiles.quiet.bits.size()*sizeof(u64)<<'\n';
    }
}
