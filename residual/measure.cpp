// Isolate metrics from the Python driver's address space. Measure fork to wait4.
#include <chrono>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <sched.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc < 6) {
        std::fprintf(stderr, "measure receipt cpu as_limit_bytes binary [arguments ...]\n");
        return 2;
    }
    const int cpu = std::stoi(argv[2]);
    const unsigned long long limit = std::stoull(argv[3]);
    const auto before = std::chrono::steady_clock::now();
    const auto child = fork();
    if (child < 0) { std::perror("fork"); return 2; }
    if (child == 0) {
        if (cpu < 0 || cpu >= CPU_SETSIZE) _exit(120);
        cpu_set_t cpus;
        CPU_ZERO(&cpus);
        CPU_SET(cpu, &cpus);
        rlimit memory{limit, limit};
        if (sched_setaffinity(0, sizeof(cpus), &cpus) != 0 || setrlimit(RLIMIT_AS, &memory) != 0) {
            std::perror("affinity/rlimit");
            _exit(121);
        }
        execv(argv[4], argv+4);
        std::perror("execv");
        _exit(122);
    }
    int status;
    rusage usage{};
    while (wait4(child, &status, 0, &usage) < 0) {
        if (errno == EINTR) continue;
        std::perror("wait4");
        return 3;
    }
    const double wall = std::chrono::duration<double>(
        std::chrono::steady_clock::now() - before).count();
    std::ofstream receipt(argv[1]);
    receipt << std::setprecision(12) << "{\"wall_s\":" << wall
            << ",\"peak_rss_kib\":" << usage.ru_maxrss
            << ",\"user_cpu_s\":" << usage.ru_utime.tv_sec + usage.ru_utime.tv_usec/1e6
            << ",\"system_cpu_s\":" << usage.ru_stime.tv_sec + usage.ru_stime.tv_usec/1e6
            << ",\"raw_wait_status\":" << status << "}\n";
    if (!receipt.good()) return 4;
    return WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
}
