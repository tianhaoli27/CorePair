#pragma once
#include "index_metadata.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <span>
#include <stdexcept>
#include <vector>

// v1 little endian. Offsets count 32-bit entries rather than bytes.
namespace factors {
using Id=std::uint32_t;
using Offset=std::uint64_t;
constexpr Id quiet_tag=Id(1)<<31;
constexpr std::size_t absent=std::size_t(-1);
struct EdgeRow {Id u,v,group;};
static_assert(sizeof(EdgeRow)==12 && std::endian::native==std::endian::little);

template<class T>
std::vector<T> read_array(const std::filesystem::path& root,const char* name) {
    const auto path=root/(std::string(name)+".bin");
    const auto bytes=std::filesystem::file_size(path);
    if (bytes%sizeof(T)) throw std::runtime_error("Unexpected record size "+path.string());
    std::vector<T> v(bytes/sizeof(T));
    std::ifstream in(path,std::ios::binary);
    if (!in || (bytes&&!in.read(reinterpret_cast<char*>(v.data()),static_cast<std::streamsize>(bytes))))
        throw std::runtime_error("Could not read "+path.string());
    return v;
}

struct Rows {
    std::vector<Offset> off;
    std::vector<Id> v;
    Rows(const std::filesystem::path& root,const char* off_name,const char* data_name)
        :off(read_array<Offset>(root,off_name)),v(read_array<Id>(root,data_name)) {
        if (off.empty() || off.front()!=0 || off.back()!=v.size() || !std::is_sorted(off.begin(),off.end()))
            throw std::runtime_error("Invalid offsets in "+std::string(off_name));
    }
    std::size_t size() const {return off.size()-1;}
    std::span<const Id> row(std::size_t i) const {
        return std::span<const Id>(v).subspan(off[i],off[i+1]-off[i]);
    }
    std::uint64_t bytes() const {return off.capacity()*sizeof(Offset)+v.capacity()*sizeof(Id);}
};

struct Index {
    std::filesystem::path directory;
    corepair_meta::Identity identity;
    std::vector<Id> nodes, degrees;
    std::vector<EdgeRow> edges;
    Rows singles;
    std::vector<Offset> keys;
    Rows extras;
    std::vector<Id> centers;
    Rows members,stars;
    explicit Index(const std::filesystem::path& root,int k=0,const std::string& snapshot={})
        : directory(std::filesystem::absolute(root)),identity(corepair_meta::Identity::read(root,k,snapshot)),nodes(read_array<Id>(root,"nodes")),degrees(read_array<Id>(root,"degrees")),
          edges(read_array<EdgeRow>(root,"edges")),singles(root,"single_off","single_v"),
          keys(read_array<Offset>(root,"extra_keys")),extras(root,"extra_off","extra_v"),
          centers(read_array<Id>(root,"star_center")),members(root,"star_member_off","star_member"),
          stars(root,"star_loss_off","star_loss") {
        if (nodes.size()!=degrees.size() || keys.size()!=extras.size() || centers.size()!=members.size() ||
                centers.size()!=stars.size() || !std::is_sorted(keys.begin(),keys.end()) ||
                !std::is_sorted(centers.begin(),centers.end()) || !std::is_sorted(nodes.begin(),nodes.end()))
            throw std::runtime_error("Inconsistent group directory");
        identity.finish_open(directory);
    }
    void verify_integrity() const {identity.verify_integrity(directory);}
    std::uint64_t bytes() const {
        return sizeof(Id)*(nodes.capacity()+degrees.capacity()+centers.capacity())+
               sizeof(EdgeRow)*edges.capacity()+sizeof(Offset)*keys.capacity()+
               singles.bytes()+extras.bytes()+members.bytes()+stars.bytes();
    }
    static Offset key(Id a,Id b) {
        if(a>b)std::swap(a,b);
        return (Offset(a)<<32)|b;
    }
    template<class K>
    static std::size_t lookup(const std::vector<K>& keys,const K target) {
        const auto it=std::lower_bound(keys.begin(),keys.end(),target);
        return it==keys.end()||*it!=target?absent:static_cast<std::size_t>(it-keys.begin());
    }
    std::size_t center(const EdgeRow& e,const EdgeRow& f) const {
        if(e.u==f.u || e.u==f.v) return lookup(centers,e.u);
        if(e.v==f.u || e.v==f.v) return lookup(centers,e.v);
        return absent;
    }
    bool corrected(Id e,Id f) const {
        const auto& a=edges[e];const auto& b=edges[f];
        if ((a.group&b.group&quiet_tag)!=0) return center(a,b)!=absent;
        if (a.group==b.group) return false;
        return lookup(keys,key(a.group,b.group))!=absent;
    }

    // Return canonical original vertex IDs. Payloads in excess and singleton union are disjoint.
    void decode(Id e,Id f,std::vector<Id>& out,std::vector<Id>& temp) const {
        if(e==f || e>=edges.size() || f>=edges.size()) throw std::invalid_argument("Invalid pair");
        const auto& ea=edges[e];const auto& eb=edges[f];Id a=ea.group,b=eb.group;
        out.clear();
        if(a>b)std::swap(a,b);
        if (a&quiet_tag) {
            const auto c=center(ea,eb);
            if(c==absent)return;
            const auto row=stars.row(c);out.assign(row.begin(),row.end());
        } else {
            const auto sa=singles.row(a);
            if(a==b || (b&quiet_tag)) out.assign(sa.begin(),sa.end());
            else {
                const auto sb=singles.row(b);
                std::set_union(sa.begin(),sa.end(),sb.begin(),sb.end(),std::back_inserter(out));
            }
            if(a!=b) {
                const auto p=lookup(keys,key(a,b));
                if(p!=absent) {
                    const auto row=extras.row(p);
                    temp.clear();
                    std::merge(out.begin(),out.end(),row.begin(),row.end(),std::back_inserter(temp));
                    out.swap(temp);
                }
            }
        }
        for(Id& v:out)v=nodes[v];
    }
};
}
