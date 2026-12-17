#define WF_ROLE_LIBRARY
#include "role.cpp"
using namespace wf;
std::string decimal128(unsigned __int128 n) {
    std::string s;
    do { s.push_back(char('0'+n%10)); n/=10; } while(n);
    std::reverse(s.begin(),s.end());
    return s;
}
struct IndependentRow { Wide singles=0, inside=0; };
int main(int argc,char**argv)try{
    if(argc<6)throw std::runtime_error("graph n view export-prefix policies...");
    auto g=read_graph(argv[1],std::stoi(argv[2]),false);RoleStore direct(g,pattern(argv[3]));
    for(int q=5;q<argc;++q){
        auto w=read_binary<U32>(argv[q]);Stats stats;
        auto direct_result=direct.solve(w,stats); // obtain b by replay of each active pair on native arcs
        std::vector<IndependentRow> result(direct.live.size());Wide bank=0;
        for(int e=0;e<int(w.size());++e)if(w[e]){
            bank+=w[e];if(!direct.used[e])continue;
            direct.erase(e);
            for(int r:direct.lost){
                auto& row=result[r];row.inside+=row.singles*w[e];row.singles+=w[e];
            }
            direct.restore();
        }
        std::ofstream out(std::string(argv[4])+std::to_string(q-5)+".csv");
        out<<"row,a,b,N\n";
        for(size_t i=0;i<result.size();++i){
            const auto row=result[i];const Wide b=direct_result.excess[i];
            if(row.singles||b)out<<i<<','<<decimal128(row.singles)<<','<<decimal128(b)<<','
                <<decimal128(row.inside+row.singles*(bank-row.singles)+b)<<'\n';
        }
        if(!out)throw std::runtime_error("write");
    }
    return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
