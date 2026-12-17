// External sort for a simple undirected SNAP projection. Binary outputs are little-endian.
#include <algorithm>
#include <charconv>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <queue>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;
constexpr size_t fan_in = 32;

void require(bool test, const std::string& message) {
    if (!test) throw std::runtime_error(message);
}

template<class T> void write_value(std::ostream& out, T number) {
    out.write(reinterpret_cast<const char*>(&number),sizeof(number));
}

template<class T> bool read_value(std::istream& in,T& number) {
    if (in.read(reinterpret_cast<char*>(&number),sizeof(number))) return true;
    require(in.eof() && in.gcount()==0,"truncated sort run or I/O error");
    return false;
}

template<class T> void spill(std::vector<T>& values,const fs::path& path) {
    std::sort(values.begin(),values.end());
    auto end=std::unique(values.begin(),values.end());
    std::ofstream out(path,std::ios::binary);
    out.write(reinterpret_cast<const char*>(values.data()),(end-values.begin())*sizeof(T));
    out.close();require(bool(out),"could not write sort run");values.clear();
}

template<class T> void merge_group(const std::vector<fs::path>& paths,size_t start,size_t end,const fs::path& dest) {
    using Head=std::pair<T,size_t>;
    std::priority_queue<Head,std::vector<Head>,std::greater<Head>> heads;
    std::vector<std::ifstream> streams;
    for (size_t i=start;i<end;++i) {
        streams.emplace_back(paths[i],std::ios::binary);
        require(bool(streams.back()),"could not open a sort run");
        T v;
        if(read_value(streams.back(),v)) heads.emplace(v,i-start);
    }
    std::ofstream out(dest,std::ios::binary);
    bool first=true;T previous{};
    while(!heads.empty()) {
        auto current=heads.top();heads.pop();
        if(first || current.first!=previous) {
            write_value(out,current.first);previous=current.first;first=false;
        }
        T next;
        if(read_value(streams[current.second],next)) heads.emplace(next,current.second);
    }
    out.close();require(bool(out),"could not complete merge run (check disk space)");
}

template<class T> fs::path merge_all(std::vector<fs::path> runs,const fs::path& prefix) {
    size_t round=0;
    while(runs.size()>1) {
        std::vector<fs::path> next;
        for(size_t i=0;i<runs.size();i+=fan_in) {
            const size_t end=std::min(i+fan_in,runs.size());
            if(end==i+1) {next.push_back(runs[i]);continue;}
            fs::path dest=prefix.string()+"_merge_"+std::to_string(round)+"_"+std::to_string(i);
            merge_group<T>(runs,i,end,dest);
            for(size_t j=i;j<end;++j) fs::remove(runs[j]);
            next.push_back(dest);
        }
        runs=std::move(next);++round;
    }
    require(!runs.empty(),"no non-loop edges in input");return runs.front();
}

uint32_t endpoint(const char*& p,const char* end) {
    while(p!=end && (*p==' ' || *p=='\t' || *p=='\r')) ++p;
    uint32_t value=0;
    auto parsed=std::from_chars(p,end,value);
    require(parsed.ec==std::errc() && (parsed.ptr==end || *parsed.ptr==' ' || *parsed.ptr=='\t' || *parsed.ptr=='\r'),"invalid unsigned endpoint field");
    p=parsed.ptr;return value;
}

void normalize(const fs::path& tmp,size_t chunk,uint64_t max_rows) {
    require(chunk>0 && chunk<=4000000,"chunk outside supported range");
    std::vector<uint64_t> edges;edges.reserve(chunk);
    std::vector<uint32_t> vertices;vertices.reserve(2*chunk);
    std::vector<fs::path> edge_runs, vertex_runs;
    auto flush=[&](){
        fs::path ep=tmp/("edges_"+std::to_string(edge_runs.size()));
        fs::path vp=tmp/("names_"+std::to_string(vertex_runs.size()));
        spill(edges,ep);spill(vertices,vp);edge_runs.push_back(ep);vertex_runs.push_back(vp);
    };
    uint64_t rows=0,loops=0;std::string line;
    while(std::getline(std::cin,line)) {
        const char* end=line.data()+line.size();const char* cursor=line.data();
        while(cursor!=end && (*cursor==' ' || *cursor=='\t' || *cursor=='\r'))++cursor;
        if(cursor==end || *cursor=='#' || *cursor=='%') continue;
        require(++rows<=max_rows,"input exceeded the declared raw row budget");
        uint32_t u=endpoint(cursor,end),v=endpoint(cursor,end);
        if(u==v){++loops;continue;}
        if(u>v)std::swap(u,v);
        edges.push_back((uint64_t(u)<<32)|v);vertices.push_back(u);vertices.push_back(v);
        if(edges.size()==chunk)flush();
    }
    require(std::cin.eof(),"failed while reading the edge list");
    if(!edges.empty())flush();
    const size_t run_count=edge_runs.size();
    fs::path ids=merge_all<uint32_t>(std::move(vertex_runs),tmp/"n");
    fs::path sorted=merge_all<uint64_t>(std::move(edge_runs),tmp/"e");
    fs::path id_out=tmp/"graph.ids.u32";fs::rename(ids,id_out);
    const size_t n=fs::file_size(id_out)/4,m=fs::file_size(sorted)/8;
    require(n<=std::numeric_limits<int>::max() && m<=std::numeric_limits<int>::max()/2,"graph exceeds native core index widths");
    std::vector<uint32_t> names(n);
    std::ifstream id_input(id_out,std::ios::binary);
    id_input.read(reinterpret_cast<char*>(names.data()),n*4);require(bool(id_input),"incomplete vertex dictionary");
    std::vector<uint32_t> direct;
    if(uint64_t(names.back())+1<=4*n && uint64_t(names.back())+1<=32*1024*1024){
        direct.resize(size_t(names.back())+1);
        for(uint32_t i=0;i<n;++i)direct[names[i]]=i;
    }
    auto id=[&](uint32_t original){return direct.empty()?uint32_t(std::lower_bound(names.begin(),names.end(),original)-names.begin()):direct[original];};
    std::ofstream out(tmp/"graph.u32",std::ios::binary);std::ifstream inp(sorted,std::ios::binary);uint64_t e;
    while(read_value(inp,e)){write_value(out,id(uint32_t(e>>32)));write_value(out,id(uint32_t(e)));}
    out.close();require(bool(out),"incomplete normalized edge list");fs::remove(sorted);
    std::cout<<"{\"raw_rows\":"<<rows<<",\"self_loops\":"<<loops<<",\"unique_edges\":"<<m<<",\"vertices\":"<<n<<",\"sort_runs\":"<<run_count<<"}\n";
}

void inspect(const fs::path& file,uint64_t max_edges) {
    uint64_t bytes=fs::file_size(file);require(bytes>0 && bytes%8==0,"invalid raw .u32 length");
    uint64_t m=bytes/8;require(m<=max_edges && m<=std::numeric_limits<int>::max()/2,"normalized input exceeds the configured edge budget");
    std::ifstream in(file,std::ios::binary);std::vector<bool> seen(2*m,false);
    bool first=true;uint64_t previous=0;uint32_t max_id=0,u,v;
    while(read_value(in,u)){
        require(read_value(in,v),"truncated endpoint");
        uint64_t e=(uint64_t(u)<<32)|v;
        require(u<v && v<2*m && (first || e>previous),"input must use sorted, unique u<v pairs and dense IDs");
        first=false;previous=e;seen[u]=seen[v]=true;max_id=std::max(max_id,v);
    }
    require(std::find(seen.begin(),seen.begin()+uint64_t(max_id)+1,false)==seen.begin()+uint64_t(max_id)+1,"vertex IDs contain gaps");
    std::cout<<"{\"unique_edges\":"<<m<<",\"vertices\":"<<uint64_t(max_id)+1<<"}\n";
}

int main(int argc,char** argv) {
    std::ios::sync_with_stdio(false); std::cin.tie(nullptr);
    try {
        uint32_t one=1;require(*reinterpret_cast<uint8_t*>(&one)==1,"little-endian host required");
        if(argc==5 && std::string(argv[1])=="normalize") normalize(argv[2],std::stoull(argv[3]),std::stoull(argv[4]));
        else if(argc==4 && std::string(argv[1])=="inspect")inspect(argv[2],std::stoull(argv[3]));
        else throw std::runtime_error("usage: normalize normalize DIR CHUNK MAX_RAW_ROWS, or normalize inspect FILE MAX_EDGES");
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
