#pragma once
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <random>
#include <stdexcept>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

// A private sibling directory reserves a name even for concurrent exports.
class AtomicCsv {
    std::filesystem::path target_, folder_, staged_;
    std::ofstream stream_;
public:
    explicit AtomicCsv(const std::filesystem::path& target) : target_(target) {
        std::random_device random;
        for (;;) {
            const auto nonce = (std::uint64_t(random()) << 32) | random();
            folder_ = target.parent_path() / (".corepair-csv-" + std::to_string(nonce));
            if (std::filesystem::create_directory(folder_)) break;
        }
        staged_ = folder_ / "rows";
        try {
            stream_.exceptions(std::ios::failbit | std::ios::badbit);
            stream_.open(staged_, std::ios::binary);
        } catch (...) {
            std::error_code ignored;
            std::filesystem::remove_all(folder_, ignored);
            throw;
        }
    }
    AtomicCsv(const AtomicCsv&) = delete;
    ~AtomicCsv() noexcept {
        stream_.exceptions(std::ios::goodbit);
        if (stream_.is_open()) stream_.close();
        std::error_code ignored;
        std::filesystem::remove_all(folder_, ignored);
    }
    std::ostream& stream() { return stream_; }
    void commit() {
        stream_.flush();
        stream_.close();
#ifdef _WIN32
        if (!MoveFileExW(staged_.c_str(), target_.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH))
            throw std::system_error(GetLastError(), std::system_category(), "commit CSV");
#else
        std::filesystem::rename(staged_, target_);
#endif
    }
};
