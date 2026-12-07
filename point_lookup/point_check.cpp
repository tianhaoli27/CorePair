#include <algorithm>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include "index.hpp"
#include "ours-csr-new/seq-csr-new.h"

int cnt_Vs=0, cnt_Vp=0, cnt_S=0, cnt_tag=0, cnt_rebalance_max_tag=0;
int cnt_edge=0, cnt_edge2=0, cnt_omorder=0, cnt_ominsert=0, cnt_omdelete=0;
int cnt_ominsert_mid=0, cnt_omsplit=0, cnt_Q_size=0, g_debug=0;

using Id = factors::Id;
using Clock = std::chrono::steady_clock;
struct Query {
    int row;
    Id first, second;
    std::vector<Id> expected;
};
template<class F> long long elapsed(F function) {
    auto start = Clock::now();
    function();
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
}
int main(int argc, char** argv) {
    if (argc != 3) { std::cerr << "usage: point_check ASTRO10_INDEX QUERIES\n"; return 2; }
    constexpr int threshold = 10;
    factors::Index index(argv[1], threshold);
    std::ifstream input(argv[2]);
    if (!input) throw std::runtime_error("cannot read query trace");
    std::vector<Query> queries;
    for (std::string line; std::getline(input, line);) {
        std::istringstream words(line);
        Query q{};
        if (!(words >> q.row >> q.first >> q.second)) throw std::runtime_error("invalid query");
        for (Id v; words >> v;) q.expected.push_back(v);
        if (!words.eof()) throw std::runtime_error("invalid answer list");
        queries.push_back(q);
    }
    if (queries.size()!=52 || index.nodes.size()!=8177 || index.edges.size()!=158774)
        throw std::runtime_error("unexpected trace or core dimensions");
    std::vector<std::pair<int,int>> edges;
    for (const auto& e : index.edges) edges.emplace_back(e.u, e.v);
    std::vector<Id> decoded, scratch, maintained;
    for (auto* v : {&decoded,&scratch,&maintained}) v->reserve(index.nodes.size());
    std::vector<int> perm(queries.size());
    std::iota(perm.begin(), perm.end(), 0);
    std::mt19937 order(71);
    std::cout << "pass,row,edge1,edge2,first_route,exits,decode_ns,maintenance_and_projection_ns\n";
    for (int pass = -1; pass < 6; ++pass) {
        std::shuffle(perm.begin(), perm.end(), order);
        for (int at : perm) {
            const auto& q = queries[at];
            auto graph = gadget::CreateOurCSRGRAPH(edges, index.nodes.size(), edges.size());
            std::vector<int> core(index.nodes.size()), vertex_order(core.size());
            SeqCM::CoreMaint engine(core.size(), graph, core);
            engine.ComputeCore(core, vertex_order, true);
            engine.Init(vertex_order);
            if (*std::min_element(core.begin(), core.end()) < threshold)
                throw std::runtime_error("initial core below threshold");
            auto decode = [&] { index.decode(q.first, q.second, decoded, scratch); };
            auto maintain = [&] {
                const auto& a = index.edges.at(q.first);
                const auto& b = index.edges.at(q.second);
                engine.EdgeRemove(a.u, a.v);
                engine.EdgeRemove(b.u, b.v);
                maintained.clear();
                for (Id i = 0; i < core.size(); ++i)
                    if (core[i] < threshold) maintained.push_back(index.nodes[i]);
            };
            long long dc, mc;
            bool decode_first = (at + pass + 1) % 2 == 0;
            if (decode_first) { dc = elapsed(decode); mc = elapsed(maintain); }
            else { mc = elapsed(maintain); dc = elapsed(decode); }
            if (decoded != q.expected || maintained != q.expected)
                throw std::runtime_error("sorted canonical IDs differ from the archived answer");
            if (pass >= 0)
                std::cout << pass+1 << ',' << q.row << ',' << q.first << ',' << q.second << ','
                          << (decode_first ? "decode" : "maintenance") << ',' << decoded.size()
                          << ',' << dc << ',' << mc << '\n';
        }
    }
}
