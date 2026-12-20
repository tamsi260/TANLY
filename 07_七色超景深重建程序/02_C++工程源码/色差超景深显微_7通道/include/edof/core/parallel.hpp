#pragma once

#include <algorithm>
#include <thread>
#include <vector>

namespace edof {

// Zero-dependency cross-platform C++20 parallel-for (Windows MSVC & macOS ARM64)
template <typename Func>
inline void parallelFor(int begin, int end, Func&& fn) {
    const int total = end - begin;
    if (total <= 0) return;

    const int hw = static_cast<int>(std::thread::hardware_concurrency());
    const int num_threads = std::min(total, std::max(1, hw));
    if (num_threads <= 1 || total < 4) {
        for (int i = begin; i < end; ++i) fn(i);
        return;
    }

    std::vector<std::thread> workers;
    workers.reserve(static_cast<size_t>(num_threads - 1));

    const int chunk = (total + num_threads - 1) / num_threads;
    for (int t = 1; t < num_threads; ++t) {
        const int s = begin + t * chunk;
        const int e = std::min(end, s + chunk);
        if (s >= e) break;
        workers.emplace_back([s, e, &fn]() {
            for (int i = s; i < e; ++i) fn(i);
        });
    }

    const int first_end = std::min(end, begin + chunk);
    for (int i = begin; i < first_end; ++i) fn(i);

    for (auto& w : workers) {
        if (w.joinable()) w.join();
    }
}

} // namespace edof
