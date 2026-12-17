#pragma once
#include "pairs.hpp"
namespace wf {
inline void put(std::ostream& out,const void* p,size_t n){if(n)out.write(static_cast<const char*>(p),n);}
template<class T> void put_vec(std::ostream& out,const vector<T>& v){U64 n=v.size();put(out,&n,8);put(out,v.data(),sizeof(T)*n);}
template<class T> vector<T> get_vec(std::istream& in){U64 n=0;in.read(reinterpret_cast<char*>(&n),8);
    if(n>(1ULL<<31))throw std::runtime_error("oversize vector");
    vector<T> v(n);if(n)in.read(reinterpret_cast<char*>(v.data()),n*sizeof(T));return v;}
inline void save(const Factors& f,const string& path){
    std::ofstream o;o.exceptions(std::ios::badbit|std::ios::failbit);o.open(path,std::ios::binary);
    put(o,"WFPAIR01",8);put(o,&f.n,4);put_vec(o,f.eligible);put_vec(o,f.group);
    for(auto* lists:{&f.single,&f.extra}){
        vector<U64> off{0};Ints data;
        for(auto& v:*lists){data.insert(data.end(),v.begin(),v.end());off.push_back(data.size());}
        put_vec(o,off);put_vec(o,data);
    }
    put_vec(o,f.keys);o.close();
}
inline Factors open_index(const string& p){
    std::ifstream in;in.exceptions(std::ios::badbit|std::ios::failbit);in.open(p,std::ios::binary);char hdr[8];
    in.read(hdr,8);if(string(hdr,8)!="WFPAIR01")throw std::runtime_error("factor file header");
    Factors f;in.read(reinterpret_cast<char*>(&f.n),4);f.eligible=get_vec<unsigned char>(in);f.group=get_vec<int>(in);
    if(f.n<0||f.eligible.size()!=f.group.size())throw std::runtime_error("directory size");
    for(auto* lists:{&f.single,&f.extra}){
        auto off=get_vec<U64>(in);auto d=get_vec<int>(in);
        if(off.empty()||off.front()!=0||off.back()!=d.size()||!std::is_sorted(off.begin(),off.end()))throw std::runtime_error("offsets");
        for(size_t i=1;i<off.size();++i)lists->emplace_back(d.begin()+off[i-1],d.begin()+off[i]);
        for(int r:d)if(r<0||r>=f.n)throw std::runtime_error("row id");
    }
    f.keys=get_vec<PairFactor>(in);
    for(int g:f.group)if(g < -1 || g>=int(f.single.size()))throw std::runtime_error("class");
    for(auto k:f.keys)if(k.a<0||k.a>=k.b||k.b>=int(f.single.size())||k.payload<0||k.payload>=int(f.extra.size()))throw std::runtime_error("key");
    return f;
}
}
