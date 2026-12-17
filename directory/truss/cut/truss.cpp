#include "api.hpp"
#include "../truss/truss_api.hpp"

cut::Answer cut::evaluate(std::string graph, int k, int want, int mode,
                          cut::Clock& clk, std::vector<int>& bank) {
    if (k < 3 || want < 0 || mode < 0) throw std::invalid_argument("truss arguments");
    truss_query::Truss g(truss_query::read_input(graph), k);
    bank = truss_query::choose(g, want);
    clk.mark("common_ns");
    if (mode == 0) {
        clk.mark("prepare_ns");
        truss_query::Engine query(g, bank, "compact", 0, false);
        Answer out;
        out.Q = query.r.t.Q;
        out.B = query.r.t.B;
        out.K = query.r.t.keys;
        out.data = std::move(query.r.ledger);
        // Pair coverage is ambiguous when either zero or one singleton preserves a row.
        // Recover the singleton coefficient from the retained closures instead.
        std::fill_n(out.data.begin(), g.m, Num(0));
        for (size_t i = 0; i < query.F.size(); ++i) {
            const Num multiplicity = query.mult[i];
            for (int e : query.F[i]) out.data[e] += multiplicity;
            out.single += multiplicity * query.F[i].size();
        }
        clk.mark("compute_ns");
        return out;
    }

    Model s(g.m, g.m);
    s.cs.reserve(2ULL * g.csize);
    s.ws.reserve(g.csize + 3ULL * std::count(g.ok.begin(), g.ok.end(), 1));
    for (int x = 0; x < g.m; ++x) if (g.live[x]) {
        s.clause(x, 1);
        s.witness(x);
        s.clause(x, k - 2);
        for (int t : g.adj[x]) {
            const auto& tri = g.ts[t];
            const int a = tri[0] == x ? tri[2] : tri[0];
            const int b = tri[1] == x ? tri[2] : tri[1];
            assert(g.ok[t] && a != x && b != x && a != b && g.live[a] && g.live[b]);
            s.witness(-1, a, b);
        }
    }
    clk.mark("prepare_ns");
    return solve(s, bank, mode, clk);
}
