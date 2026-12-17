#pragma once
#include "sha256.hpp"
#include <cstdlib>
#include <sstream>
#include <optional>
#include <limits>

namespace corepair_meta {
namespace fs=std::filesystem;
inline bool sha_string(const std::string& s) {
    return s.size()==64 && s.find_first_not_of("0123456789abcdef")==std::string::npos;
}
inline constexpr std::array<const char*,13> file_names={"nodes","degrees","edges","single_off","single_v",
    "extra_keys","extra_off","extra_v","star_center","star_member_off","star_member","star_loss_off","star_loss"};
using Sizes=std::array<std::uint64_t,file_names.size()>;
inline Sizes file_sizes(const fs::path& root) {
    Sizes sizes;
    for (std::size_t i=0;i<sizes.size();++i) sizes[i]=fs::file_size(root/(std::string(file_names[i])+".bin"));
    return sizes;
}
struct Identity {
    int k;
    std::uint64_t n,m;
    std::string snapshot, nodes_hash, edges_hash;
    std::optional<Sizes> sizes;
    std::string record() const {
        std::string result="CorePairFactors 1 "+std::to_string(k)+" "+std::to_string(n)+" "+std::to_string(m)+
            " "+snapshot+" "+nodes_hash+" "+edges_hash;
        if (sizes) for (auto nbytes:*sizes) result+=" "+std::to_string(nbytes);
        return result;
    }
    static Identity read(const fs::path& root,int expected_k=0,const std::string& expected_snapshot={}) {
        if (fs::exists(root/".building")) throw std::runtime_error("Index build in progress");
        std::ifstream in(root/"index.meta",std::ios::binary);
        if (!in) throw std::runtime_error("Missing index.meta: attach the array manifest with factors/bind_v1.py");
        std::string line,checksum,extra,magic;
        int layout=0;
        Identity id{};
        if (!std::getline(in,line) || !std::getline(in,checksum) || std::getline(in,extra) ||
            checksum!=digest(line.data(),line.size())) throw std::runtime_error("Invalid index metadata checksum");
        std::istringstream fields(line);
        if (!(fields>>magic>>layout>>id.k>>id.n>>id.m>>id.snapshot>>id.nodes_hash>>id.edges_hash))
            throw std::runtime_error("Malformed factor descriptor");
        if (fields.peek()!=std::char_traits<char>::eof()) {
            Sizes stored;
            for (auto& bytes:stored) if (!(fields>>bytes)) throw std::runtime_error("Incomplete array sizes");
            id.sizes=stored;
        }
        if (magic!="CorePairFactors" || layout!=1 || id.k<1 || line!=id.record() ||
            !sha_string(id.snapshot) || !sha_string(id.nodes_hash) || !sha_string(id.edges_hash))
            throw std::runtime_error("Unsupported factor layout or malformed snapshot descriptor");
        auto disk=file_sizes(root);
        if ((id.sizes && disk!=*id.sizes) || disk[0]%4 || disk[2]%12 ||
            disk[0]/4!=id.n || disk[1]!=disk[0] || disk[2]/12!=id.m)
            throw std::runtime_error("Inconsistent index file lengths");
        const char* env=std::getenv("PAIRCORE_EXPECT_SNAPSHOT_SHA256");
        if ((expected_k && id.k!=expected_k) || (!expected_snapshot.empty() && id.snapshot!=expected_snapshot) ||
            (env && *env && id.snapshot!=env)) throw std::runtime_error("Index snapshot or k mismatch");
        return id;
    }
    void check_current(const fs::path& root) const {
        if (read(root).record()!=record()) throw std::runtime_error("Index changed during open");
    }
    void verify_integrity(const fs::path& root) const {
        if (file_digest(root/"nodes.bin")!=nodes_hash || file_digest(root/"edges.bin")!=edges_hash)
            throw std::runtime_error("Index directory content digest mismatch");
        check_current(root);
    }
    void finish_open(const fs::path& root) const {
        const char* flag=std::getenv("PAIRCORE_VERIFY_SHA256");
        if (flag && std::string_view(flag)=="1") verify_integrity(root);
        else check_current(root);
    }
};
class BuildGuard {
    fs::path root_;
public:
    explicit BuildGuard(const fs::path& root):root_(root) {
        fs::create_directories(root_);
        if (!fs::create_directory(root_/".building")) throw std::runtime_error("Index already being built");
        try {fs::remove(root_/"index.meta");}
        catch (...) {std::error_code ec;fs::remove(root_/".building",ec);throw;}
    }
    BuildGuard(const BuildGuard&)=delete;
    ~BuildGuard() {std::error_code ec;fs::remove_all(root_/".building",ec);}
    void publish(int k,const std::string& snapshot,const std::string& nodes_hash,const std::string& edges_hash) const {
        const auto n=fs::file_size(root_/"nodes.bin")/4;
        const auto m=fs::file_size(root_/"edges.bin")/12;
        const Identity id{k,n,m,snapshot,nodes_hash,edges_hash,file_sizes(root_)};
        const auto body=id.record();
        const auto staging=root_/".building"/"index.meta";
        std::ofstream out;
        out.exceptions(std::ios::badbit|std::ios::failbit);
        out.open(staging,std::ios::binary);
        out<<body<<'\n'<<digest(body.data(),body.size())<<'\n';
        out.close();
        fs::rename(staging,root_/"index.meta");
    }
};
}
