#include "pairs.hpp"
using namespace wf;
int main(int argc,char **argv){
 if(argc!=5)return 1;
 auto g=read_graph(argv[1],std::stoi(argv[2]),false);
 auto s=compile_sim(g,pattern("nested"));auto w=read_binary<U32>(argv[3]);
 Stats counter;
 incremental(s,w,counter).finish(argv[4]);
}
