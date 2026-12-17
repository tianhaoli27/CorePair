#define WF_ROLE_LIBRARY
#include "role.cpp"
#include <sstream>
int main(int argc,char** argv)try{
 if(argc!=6)throw std::logic_error("graph n view requests out");
 auto raw=read_graph(argv[1],std::stoi(argv[2]),false);RoleStore s(raw,pattern(argv[3]));
 std::ifstream in(argv[4]);std::ofstream out(argv[5],std::ios::binary);string line;std::getline(in,line);
 while(std::getline(in,line)){std::replace(line.begin(),line.end(),',',' ');std::istringstream r(line);int id,e,f;r>>id>>e>>f;
  s.erase(e);Ints x=s.lost;s.restore();s.erase(f);x.insert(x.end(),s.lost.begin(),s.lost.end());std::sort(x.begin(),x.end());
  s.erase(e);Ints rows=s.lost;std::sort(rows.begin(),rows.end());U32 header[]={U32(e),U32(f),U32(rows.size())};out.write((char*)header,12);
  for(int row:rows){U32 v=2*row+!std::binary_search(x.begin(),x.end(),row);out.write((char*)&v,4);}s.restore();}
 return !out;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
