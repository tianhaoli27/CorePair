// Exact core-number histogram of a sorted, undirected, loop-free .u32 graph.
// Bucket-queue decomposition plus one edge scan counts each edge by min endpoint core.
#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <vector>

struct Edge { int u, v; };

template<typename F>
void scan(const char* path, F accept) {
    std::ifstream in(path, std::ios::binary);
    if (!in) throw std::runtime_error("could not open graph");
    std::vector<Edge> block(1<<17);
    while (in) {
        in.read(reinterpret_cast<char*>(block.data()), block.size()*sizeof(Edge));
        const std::streamsize bytes = in.gcount();
        if (bytes % sizeof(Edge)) throw std::runtime_error("truncated graph");
        for (std::size_t i=0; i<static_cast<std::size_t>(bytes)/sizeof(Edge); ++i)
            accept(block[i]);
    }
    if (!in.eof()) throw std::runtime_error("graph read failed");
}

int main(int argc, char** argv) {
    if (argc!=3) {std::cerr<<"core_spectrum graph.u32 vertex_count\n";return 2;}
    const int n=std::stoi(argv[2]);
    std::vector<int> deg(n);
    uint64_t m=0;
    scan(argv[1],[&](Edge e) {
        if (!(0<=e.u && e.u<e.v && e.v<n)) throw std::runtime_error("invalid normalized edge");
        ++deg[e.u]; ++deg[e.v]; ++m;
    });
    if (!n || 2*m>INT32_MAX) throw std::runtime_error("input outside int32 CSR envelope");
    std::vector<int> off(n+1), neighbor(2*m);
    std::partial_sum(deg.begin(),deg.end(),off.begin()+1);
    {
        std::vector<int> insert=off;
        scan(argv[1],[&](Edge e) {
            neighbor[insert[e.u]++]=e.v;
            neighbor[insert[e.v]++]=e.u;
        });
    }
    const int maxDegree=*std::max_element(deg.begin(),deg.end());
    std::vector<int> slots(maxDegree+1), order(n), pos(n);
    for (int d:deg) ++slots[d];
    int prefix=0;
    for (int& count:slots) {
        const int size=count; count=prefix; prefix+=size;
    }
    for (int v=0;v<n;++v) {pos[v]=slots[deg[v]]++;order[pos[v]]=v;}
    for(int d=maxDegree;d>0;--d) slots[d]=slots[d-1];
    slots[0]=0;
    for (int v:order) {
        for (int j=off[v];j<off[v+1];++j) {
            const int u=neighbor[j];
            if (deg[u]<=deg[v]) continue;
            const int suffix=slots[deg[u]]++, old=pos[u];
            const int w=order[suffix];
            order[old]=w; order[suffix]=u;
            pos[w]=old; pos[u]=suffix;
            --deg[u];
        }
    }
    const int maximum=*std::max_element(deg.begin(),deg.end());
    std::vector<uint64_t> vs(maximum+1),es(maximum+1);
    for (int k:deg) ++vs[k];
    scan(argv[1],[&](Edge e) { ++es[std::min(deg[e.u],deg[e.v])]; });
    for (int j=maximum;j>0;--j) {vs[j-1]+=vs[j];es[j-1]+=es[j];}
    std::cout<<"k,core_vertices,core_edges\n";
    for (int j=0;j<=maximum;++j) std::cout<<j<<','<<vs[j]<<','<<es[j]<<'\n';
}
