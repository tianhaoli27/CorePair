#include "index.hpp"
#include <iostream>
#include <numeric>
#include <random>
#include <string>

int main(int argc, char** argv) {
    if (argc == 4 && std::string(argv[1]) == "--bank") {
        std::vector<unsigned> bank(std::stoul(argv[2]));
        const auto size = std::stoul(argv[3]);
        if (size > bank.size()) return 2;
        std::iota(bank.begin(), bank.end(), 0U);
        std::mt19937 engine(71);
        std::shuffle(bank.begin(), bank.end(), engine);
        bank.resize(size);
        std::sort(bank.begin(), bank.end());
        for (auto edge : bank) std::cout << edge << '\n';
        return 0;
    }
    if (argc != 2) return 2;
    factors::Index index(argv[1]);
    std::vector<factors::Id> answer, scratch;
    const auto m = static_cast<factors::Id>(index.edges.size());
    for (factors::Id e = 0; e < m; ++e) {
        for (factors::Id f = e + 1; f < m; ++f) {
            index.decode(e, f, answer, scratch);
            std::cout << e << ',' << f;
            for (auto v : answer) std::cout << ',' << v;
            std::cout << '\n';
        }
    }
    for (const auto pair : {std::pair{0U, 0U}, std::pair{0U, m}}) {
        try {
            index.decode(pair.first, pair.second, answer, scratch);
            return 3;
        } catch (const std::invalid_argument&) {}
    }
}
