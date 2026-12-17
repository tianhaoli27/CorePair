#pragma once
#include <algorithm>
#include <stdexcept>
#include <utility>
#include <vector>
#include "gadget/gadget.h"

// Each cell belongs to a fixed-size upstream CSR or core/MCD vector.
inline std::vector<std::pair<int*,int>> undo_log;
inline std::vector<std::pair<int,int>> changed;
inline void remember(int& x) { undo_log.emplace_back(&x,x); }
inline void rewind_log(size_t mark) {
    while(undo_log.size()>mark) {
        auto [cell,old]=undo_log.back();
        *cell=old;
        undo_log.pop_back();
    }
}
inline void remove_logged(GRAPH& graph,int u,int v) {
    auto erase=[&](int a,int b) {
        int* begin=graph.node_idx.data()+graph.begin[a];
        int* end=graph.node_idx.data()+graph.end[a];
        int* pos=std::find(begin,end,b);
        if(pos==end)throw std::logic_error("edge missing from pre-branch snapshot");
        remember(*pos);remember(graph.end[a]);
        *pos=end[-1];--graph.end[a];
    };
    erase(u,v);erase(v,u);
}
