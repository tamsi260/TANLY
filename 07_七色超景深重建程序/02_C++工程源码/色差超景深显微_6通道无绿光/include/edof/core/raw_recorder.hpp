#pragma once

#include "edof/core/types.hpp"

#include <string>

namespace edof {

// Lossless 16-bit 7-channel raw stack recorder/replayer (.raw7 format)
// Enables deterministic offline debugging, algorithm A/B comparison, and golden regression tests.
class RawRecorder {
public:
    static bool save(const std::string& path, const RawSevenChannelStack& stack, std::string* error_out = nullptr);
    static bool load(const std::string& path, RawSevenChannelStack& out, std::string* error_out = nullptr);
};

} // namespace edof
