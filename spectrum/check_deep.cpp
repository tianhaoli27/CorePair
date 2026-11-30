// Independent confirmation with the unchanged frozen induced_core() implementation.
#include "corepair_common.hpp"
#include <limits>
int main(int argc,char** argv) {
    if(argc<4) return 2;
    std::ifstream input(argv[1],std::ios::binary|std::ios::ate);
    if(!input) return 3;
    const auto bytes=input.tellg();
    if(bytes<0 || bytes%sizeof(Edge)!=0 || bytes/8>std::numeric_limits<int>::max()/2) return 4;
    input.seekg(0);
    vector<Edge> edge(std::size_t(bytes)/sizeof(Edge));
    if(!input.read(reinterpret_cast<char*>(edge.data()),bytes)) return 5;
    Graph full(std::move(edge),std::stoi(argv[2]));
    std::cout<<"k,core_vertices,core_edges\n";
    for(int i=3;i<argc;++i) {
        const int k=std::stoi(argv[i]);
        vector<int> id;
        Graph core=induced_core(full,k,id);
        std::cout<<k<<','<<core.n<<','<<core.edge.size()<<'\n';
    }
}
