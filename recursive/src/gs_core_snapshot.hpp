#pragma once
#include <numeric>
// Recompact the fixed-k core before GS initialization. Keep original edge and
// vertex identities for reading policy vectors and returning the original rows.
struct FixedCore {
    std::vector<int> vertices, raw_edges;
    FixedCore(std::vector<lab::Pair>& edges, int& n, int k) {
        std::vector<int> offset(n+1),degree(n),queue;
        for(auto [u,v]:edges){++offset[u+1];++offset[v+1];}
        std::partial_sum(offset.begin(),offset.end(),offset.begin());
        auto cursor=offset;std::vector<int> neighbors(offset.back());
        for(auto [u,v]:edges){neighbors[cursor[u]++]=v;neighbors[cursor[v]++]=u;}
        std::vector<char> live(n,1);std::vector<int> mapped(n);
        for(int u=0;u<n;++u){degree[u]=offset[u+1]-offset[u];if(degree[u]<k){queue.push_back(u);live[u]=0;}}
        for(size_t i=0;i<queue.size();++i){int u=queue[i];for(int j=offset[u];j<offset[u+1];++j){int v=neighbors[j];if(live[v]&&--degree[v]<k){live[v]=0;queue.push_back(v);}}}
        for(int u=0;u<n;++u)if(live[u]){mapped[u]=vertices.size();vertices.push_back(u);}
        std::vector<lab::Pair> filtered;
        for(size_t i=0;i<edges.size();++i){auto [u,v]=edges[i];if(live[u]&&live[v]){filtered.push_back({mapped[u],mapped[v]});raw_edges.push_back(i);}}
        edges.swap(filtered);n=vertices.size();
    }
};
