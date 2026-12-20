#include "edof/core/raw_recorder.hpp"

#include <cstring>
#include <fstream>

namespace edof {
namespace {
constexpr char kRaw7Magic[8] = {'R', 'A', 'W', '7', 'U', '1', '6', '1'};
} // namespace

bool RawRecorder::save(const std::string& path, const RawSevenChannelStack& stack, std::string* error_out) {
    if (!stack.valid()) {
        if (error_out) *error_out = "Cannot save invalid RawSevenChannelStack.";
        return false;
    }

    std::ofstream ofs(path, std::ios::binary);
    if (!ofs) {
        if (error_out) *error_out = "Failed to open .raw7 file for writing: " + path;
        return false;
    }

    ofs.write(kRaw7Magic, sizeof(kRaw7Magic));
    ofs.write(reinterpret_cast<const char*>(&stack.width), sizeof(stack.width));
    ofs.write(reinterpret_cast<const char*>(&stack.height), sizeof(stack.height));
    ofs.write(reinterpret_cast<const char*>(&stack.timestamp_us), sizeof(stack.timestamp_us));
    ofs.write(reinterpret_cast<const char*>(&stack.sequence_id), sizeof(stack.sequence_id));
    ofs.write(reinterpret_cast<const char*>(stack.exposure_ms.data()),
              static_cast<std::streamsize>(sizeof(float) * kNumChannels));

    const size_t frame_bytes = static_cast<size_t>(stack.width) * static_cast<size_t>(stack.height) * sizeof(uint16_t);
    for (int ch = 0; ch < kNumChannels; ++ch) {
        ofs.write(reinterpret_cast<const char*>(stack.frames[ch].data.data()),
                  static_cast<std::streamsize>(frame_bytes));
    }

    if (!ofs.good()) {
        if (error_out) *error_out = "I/O error writing .raw7 file: " + path;
        return false;
    }
    return true;
}

bool RawRecorder::load(const std::string& path, RawSevenChannelStack& out, std::string* error_out) {
    std::ifstream ifs(path, std::ios::binary);
    if (!ifs) {
        if (error_out) *error_out = "Failed to open .raw7 file: " + path;
        return false;
    }

    char magic[8]{};
    ifs.read(magic, sizeof(magic));
    if (!ifs.good() || std::memcmp(magic, kRaw7Magic, sizeof(kRaw7Magic)) != 0) {
        if (error_out) *error_out = "Invalid .raw7 header.";
        return false;
    }

    RawSevenChannelStack stack;
    ifs.read(reinterpret_cast<char*>(&stack.width), sizeof(stack.width));
    ifs.read(reinterpret_cast<char*>(&stack.height), sizeof(stack.height));
    ifs.read(reinterpret_cast<char*>(&stack.timestamp_us), sizeof(stack.timestamp_us));
    ifs.read(reinterpret_cast<char*>(&stack.sequence_id), sizeof(stack.sequence_id));
    ifs.read(reinterpret_cast<char*>(stack.exposure_ms.data()),
             static_cast<std::streamsize>(sizeof(float) * kNumChannels));

    if (!ifs.good() || stack.width <= 0 || stack.height <= 0 || stack.width > 8192 || stack.height > 8192) {
        if (error_out) *error_out = "Corrupted .raw7 dimensions.";
        return false;
    }

    const size_t frame_bytes = static_cast<size_t>(stack.width) * static_cast<size_t>(stack.height) * sizeof(uint16_t);
    for (int ch = 0; ch < kNumChannels; ++ch) {
        stack.frames[ch] = ImageU16(stack.width, stack.height, 0);
        ifs.read(reinterpret_cast<char*>(stack.frames[ch].data.data()),
                 static_cast<std::streamsize>(frame_bytes));
    }

    if (!ifs.good()) {
        if (error_out) *error_out = "Truncated .raw7 frame data.";
        return false;
    }

    out = std::move(stack);
    return true;
}

} // namespace edof
