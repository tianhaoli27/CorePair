#pragma once
#include <openssl/evp.h>
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace corepair_meta {
// EVP selects the platform SHA-256 implementation, including CPU SHA instructions.
class Sha256 {
    std::unique_ptr<EVP_MD_CTX, decltype(&EVP_MD_CTX_free)> ctx{EVP_MD_CTX_new(), EVP_MD_CTX_free};
public:
    Sha256() {
        if (!ctx || EVP_DigestInit_ex(ctx.get(), EVP_sha256(), nullptr) != 1)
            throw std::runtime_error("Cannot initialize SHA-256");
    }
    void update(const void* bytes, std::size_t length) {
        if (length && EVP_DigestUpdate(ctx.get(),bytes,length) != 1)
            throw std::runtime_error("SHA-256 update failed");
    }
    std::string finish() {
        unsigned char bytes[EVP_MAX_MD_SIZE];
        unsigned size=0;
        if (EVP_DigestFinal_ex(ctx.get(),bytes,&size)!=1 || size!=32)
            throw std::runtime_error("SHA-256 finalization failed");
        constexpr char digits[]="0123456789abcdef";
        std::string result;
        result.reserve(64);
        for(unsigned i=0;i<size;++i) {result+=digits[bytes[i]>>4];result+=digits[bytes[i]&15];}
        return result;
    }
};
inline std::string digest(const void* bytes,std::size_t length) {
    Sha256 sha; sha.update(bytes,length); return sha.finish();
}
template<class T> std::string array_digest(const std::vector<T>& array) {
    return digest(array.data(),array.size()*sizeof(T));
}
inline std::string file_digest(const std::filesystem::path& path) {
    std::ifstream in(path,std::ios::binary);
    if (!in) throw std::runtime_error("Cannot open "+path.string());
    Sha256 sha;
    std::array<char,65536> buf;
    while (in) {in.read(buf.data(),buf.size());sha.update(buf.data(),in.gcount());}
    if (!in.eof() || in.bad()) throw std::runtime_error("Error reading "+path.string());
    return sha.finish();
}
}
