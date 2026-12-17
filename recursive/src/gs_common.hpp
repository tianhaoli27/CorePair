#pragma once
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>

namespace lab {
using U = unsigned __int128;
inline uint64_t ns() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}
inline std::string decimal(U x) {
    std::string digits;
    do { digits.push_back(char('0' + x%10)); x /= 10; } while (x);
    std::reverse(digits.begin(),digits.end());
    return digits;
}
struct Row { int k, v; U a, b, total; };
class Output {
public:
    std::vector<Row> rows;
    uint64_t fingerprint = 1469598103934665603ULL;
    void add(int k, int v, U a, U b, U total) {
        if (a || b || total) rows.push_back({k,v,a,b,total});
    }
    void finish(const std::string& path) {
        std::sort(rows.begin(),rows.end(),[](const Row& a,const Row& b) {
            return std::tie(a.k,a.v) < std::tie(b.k,b.v);
        });
        std::ofstream file;
        if (path != "-") {
            file.exceptions(std::ios::badbit|std::ios::failbit);
            file.open(path);
            file << "row,a,b,N\n";
        }
        auto add_word = [&](uint64_t x){fingerprint=(fingerprint^x)*1099511628211ULL;};
        for (auto r:rows) {
            add_word(r.v);
            for (U x:{r.a,r.b,r.total}) {add_word(uint64_t(x));add_word(uint64_t(x>>64));}
            if (file.is_open()) file<<r.v<<','<<decimal(r.a)<<','<<decimal(r.b)<<','<<decimal(r.total)<<'\n';
        }
        if(file.is_open())file.close();
    }
};
struct Pair {int u,v;};
template<class T> std::vector<T> load(const std::string& path) {
    std::ifstream file(path,std::ios::binary|std::ios::ate);
    auto len=file.tellg();
    if (!file || len<0 || len%sizeof(T)) throw std::runtime_error("invalid array: "+path);
    std::vector<T> a(size_t(len)/sizeof(T));
    file.seekg(0);
    if(len && !file.read(reinterpret_cast<char*>(a.data()),len)) throw std::runtime_error("short input");
    return a;
}
}
