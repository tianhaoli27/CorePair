// Plan A. Every call profiles the eligible edges and regroups conditional coronas.
// The original weight parser, projection and ledger definitions stay shared.
#define main corepair_frozen_weight_driver
#include "../weights/weighted.cpp"
#undef main
#include "guarded_primitives.hpp"

struct ActiveProfile {
    Scenario single;
    int seed;
    Moment mass;
    ActiveProfile(int edge, int vertex) : single(edge), seed(vertex) {}
};
struct ResidualClass {
    int representative;
    Wide mass = 0;
    vector<int> active;
    explicit ResidualClass(int edge) : representative(edge) {}
};
struct LengthPosting { int group, length; };

Ledger weighted_guarded(const Core& core, int k, const Weights& weights) {
    const Graph& graph = core.graph;
    const auto& degree = core.degree;
    const auto& weight = weights.values;
    Ledger ledger(graph.n);
    DSU corona(graph.n);
    for (auto [u, v] : graph.edge)
        if (degree[u] == k && degree[v] == k) corona.join(u, v);
    vector<int> component(graph.n, -1), group_at_root(graph.n, -1);
    for (int v = 0; v < graph.n; ++v)
        if (degree[v] == k) component[v] = corona.root(v);
    vector<ActiveProfile> profiles;
    for (size_t e = 0; e < graph.edge.size(); ++e) {
        if (!weight[e]) continue;
        auto [u, v] = graph.edge[e];
        int seed = component[u] >= 0 ? u : v;
        if (component[seed] < 0) continue;
        int& id = group_at_root[component[seed]];
        if (id < 0) {
            id = static_cast<int>(profiles.size());
            profiles.emplace_back(e, seed);
        }
        profiles[id].mass.add(weight[e]);
    }
    Simulator sim(graph, k);
    vector<vector<LengthPosting>> postings(graph.n);
    for (int i = 0; i < int(profiles.size()); ++i) {
        auto& profile = profiles[i];
        sim.profile(profile.single);
        ++ledger.closures;
        for (int v : profile.single.fell) ledger.single[v].add(profile.mass);
        for (const auto& rec : profile.single.boundary)
            postings[rec.node].push_back({i, int(rec.unavailable.size())});
    }
    for (auto& row : postings)
        std::sort(row.begin(), row.end(), [](auto a, auto b) { return a.length > b.length; });

    Residual residual(graph, k);
    SparseDSU classes(graph.n);
    vector<int> seen(profiles.size(), -1), bucket_at(graph.n, -1), roots;
    vector<std::pair<int, int>> quiet_candidates;
    vector<ResidualClass> buckets;
    auto base = [&](int v) { return component[v] < 0 ? v : component[v]; };
    for (int i = 0; i < int(profiles.size()); ++i) {
        auto& first = profiles[i];
        residual.install(first.single);
        classes.epoch = i;
        quiet_candidates.clear();
        for (const auto& rec : first.single.boundary) {
            int v = rec.node;
            if (residual.degree(v) != k) continue;
            graph.each(v, [&](Arc a) {
                if (residual.first_lost[a.v]) return;
                const bool tight = residual.degree(a.v) == k;
                if (tight) classes.join(v, base(a.v));
                if (degree[a.v] > k && weight[a.e] && (!tight || v < a.v))
                    quiet_candidates.emplace_back(v, a.e);
            });
        }
        roots.clear();
        buckets.clear();
        auto bucket = [&](int v, int e) -> ResidualClass& {
            int root = classes.root(base(v));
            int& id = bucket_at[root];
            if (id < 0) {
                id = static_cast<int>(buckets.size());
                roots.push_back(root);
                buckets.emplace_back(e);
            }
            return buckets[id];
        };
        for (const auto& rec : first.single.boundary) {
            const int room = degree[rec.node] - k - int(rec.unavailable.size());
            for (auto [j, length] : postings[rec.node]) {
                if (length <= room) break;
                if (j <= i || seen[j] == i) continue;
                seen[j] = i;
                const auto& other = profiles[j];
                if (residual.first_lost[other.seed]) continue;
                auto& dest = bucket(other.seed, other.single.edge);
                dest.active.push_back(j);
                dest.mass += other.mass.sum;
            }
        }
        for (auto [v,e] : quiet_candidates) bucket(v,e).mass += weight[e];
        for (const auto& group : buckets) {
            const auto& gone = residual.peel(group.representative);
            ++ledger.closures;
            const Wide credit = first.mass.sum * group.mass;
            for (int v : gone) ledger.excess[v] += credit;
            for (int j : group.active) {
                const Wide baseline = first.mass.sum * profiles[j].mass.sum;
                for (int v : profiles[j].single.fell) {
                    if (residual.first_lost[v]) continue;
                    if (residual.dead[v] != residual.epoch || ledger.excess[v] < baseline)
                        throw std::logic_error("inconsistent residual singleton support");
                    ledger.excess[v] -= baseline;
                }
            }
        }
        for (int root : roots) bucket_at[root] = -1;
        residual.undo(first.single);
    }
    for (int v = 0; v < graph.n; ++v) {
        if (degree[v] != k + 1) continue;
        int first = -1, second = -1;
        Moment incident;
        graph.each(v, [&](Arc a) {
            if (!weight[a.e] || degree[a.v] <= k) return;
            if (first < 0) first = a.e;
            else if (second < 0) second = a.e;
            incident.add(weight[a.e]);
        });
        if (second < 0) continue;
        const Wide credit = incident.pairs();
        for (int u : sim.run(first, second)) ledger.excess[u] += credit;
        ++ledger.closures;
    }
    return ledger;
}

Weights caller_weights(const fs::path& input, const fs::path& mask, size_t m) {
    Weights w;
    w.values = read_array<U32>(input);
    if (w.values.size() != m) throw std::runtime_error("expected one uint32 per core edge");
    vector<unsigned char> bits;
    if (!mask.empty()) {
        bits = read_array<unsigned char>(mask);
        if (bits.size() != (m + 7) / 8) throw std::runtime_error("invalid bitmap length");
    }
    for (size_t e = 0; e < m; ++e) {
        if (!bits.empty() && !(bits[e/8] & (1U << (e%8)))) w.values[e] = 0;
        w.all.add(w.values[e]);
        w.eligible += w.values[e] != 0;
    }
    return w;
}

#ifndef COREPAIR_SESSION
int main(int argc, char** argv) try {
    if (argc != 5 && argc != 6)
        throw std::runtime_error("weighted_rca GRAPH K WEIGHTS.u32 OUTPUT.csv [BANK.bits]");
    const int k = std::stoi(argv[2]);
    if (k < 1) throw std::runtime_error("invalid threshold");
    auto core = load_core(argv[1], k);
    auto w = caller_weights(argv[3], argc == 6 ? argv[5] : "", core.graph.edge.size());
    auto ledger = weighted_guarded(core, k, w);
    // Only per-target quantities are required. A sum over all targets can
    // exceed 128 bits even when every individual target is representable.
    std::ofstream out(argv[4]);
    out.exceptions(std::ios::badbit | std::ios::failbit);
    out << "vertex,d_core,a_single,b_union_correction,all_pair_losses\n";
    const Wide pairs = w.all.pairs();
    for (size_t i = 0; i < core.nodes.size(); ++i) {
        const auto& a = ledger.single[i];
        const Moment survive{w.all.sum - a.sum, w.all.square - a.square};
        const Wide b = ledger.excess[i];
        out << core.nodes[i] << ',' << core.degree[i] << ',' << dec(a.sum) << ','
            << dec(b) << ',' << dec(pairs - survive.pairs() + b) << '\n';
    }
    out.close();
    return 0;
} catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 2; }
#endif
