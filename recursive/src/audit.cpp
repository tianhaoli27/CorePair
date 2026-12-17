#include "pairs.hpp"
using namespace wf;
int main(int argc,char** argv)try{
    if(argc!=4)throw std::runtime_error("audit RAW N PATTERN");
    string q=argv[3];auto g=read_graph(argv[1],std::stoi(argv[2]),false);auto s=compile_sim(g,pattern(q));
    Stats st;Builder b(s,st,true,false);auto f=b.build(vector<U32>(s.m,1),"IMPLICIT");
    std::map<Ints,Ints> identical;for(int i=0;i<int(f.single.size());++i)if(!f.single[i].empty())identical[f.single[i]].push_back(i);
    vector<std::map<int,int>> adj(f.single.size());for(auto x:f.keys){adj[x.a][x.b]=x.payload;adj[x.b][x.a]=x.payload;}
    U64 ambiguous=0,different=0;Ints trace,first_rows;static const Ints empty;
    auto payload=[&](int i,int j)->const Ints&{auto h=adj[i].find(j);return h==adj[i].end()?empty:f.extra[h->second];};
    Ints second(f.single.size(),-1);for(int e=0;e<s.m;++e)if(f.group[e]>=0 && b.representatives[f.group[e]]!=e)second[f.group[e]]=e;
    for(const auto& [loss,classes]:identical)if(classes.size()>1){
        for(size_t i=0;i<classes.size();++i)for(size_t j=i+1;j<classes.size();++j){
            ++ambiguous;int a=classes[i],z=classes[j];Ints neighbors;
            for(auto [t,p]:adj[a])neighbors.push_back(t);
            for(auto [t,p]:adj[z])neighbors.push_back(t);
            std::sort(neighbors.begin(),neighbors.end());neighbors.erase(std::unique(neighbors.begin(),neighbors.end()),neighbors.end());
            for(int t:neighbors){
                int third=t==a||t==z?second[t]:b.representatives[t];if(third<0)continue;
                if(payload(a,t)!=payload(z,t)){
                    ++different;if(trace.empty()){trace={b.representatives[a],b.representatives[z],third};first_rows=loss;}break;
                }
            }
        }
    }
    auto list=[](const Ints& x){std::cout<<'[';for(size_t i=0;i<x.size();++i)std::cout<<(i?",":"")<<x[i];std::cout<<']';};
    std::cout<<"{\"groups\":"<<st.groups<<",\"keys\":"<<st.keys<<",\"nonempty_retained_witness_profiles\":"<<st.nscar<<",\"equal_loss_distinct_signature_class_pairs\":"<<ambiguous<<",\"distinguished_class_pairs\":"<<different<<",\"first_raw_edge_triple\":";list(trace);std::cout<<",\"common_single_rows\":";list(first_rows);std::cout<<"}\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
