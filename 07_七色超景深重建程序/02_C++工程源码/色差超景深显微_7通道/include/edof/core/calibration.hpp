#pragma once

#include "edof/core/types.hpp"

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace edof {

// 2D polynomial / radial warp model from channel i -> reference channel (CH5, 551 nm)
// Given destination coordinate (x, y) in reference frame, computes source coordinate (sx, sy)
// in channel i:
//   dx = x - cx, dy = y - cy, r2 = dx*dx + dy*dy
//   radial = scale * (1 + k1 * r2 + k2 * r2 * r2)
//   sx = cx + dx * radial + shift_x
//   sy = cy + dy * radial + shift_y
struct ChannelWarpParams {
    float scale = 1.0f;
    float shift_x = 0.0f;
    float shift_y = 0.0f;
    float k1 = 0.0f; // 1st radial distortion differential
    float k2 = 0.0f; // 2nd radial distortion differential
};

struct CalibrationMetadata {
    uint32_t format_version = 2;
    std::string calibration_date = "2026-12-19";
    std::string objective_serial = "OBJ-19.6X-NA0.44-TANLY";
    std::string camera_serial = "G3M662M-IMX662-001";
    float um_per_pixel = kNominalUmPerPixel; // 0.14796 um/px
    float temperature_c = 23.0f;
    int roi_width = kDefaultRoiWidth;        // 960
    int roi_height = kDefaultRoiHeight;      // 960
    int roi_offset_x = kDefaultRoiOffsetX;   // 480 (centered in 1920x1080)
    int roi_offset_y = kDefaultRoiOffsetY;   // 60
};

struct CalibrationData {
    CalibrationMetadata meta;
    std::array<float, kNumChannels> channel_z_um{};
    std::array<float, kNumChannels> channel_exposure_ms{};
    std::array<ChannelWarpParams, kNumChannels> warp_params{};

    // Radiometric calibration frames (same size as roi_width x roi_height)
    ImageF32 dark_frame;
    std::array<ImageF32, kNumChannels> flat_gain; // Multiplicative flat-field gain (mean ~ 1.0)

    // Precomputed dense sub-pixel Warp LUTs (generated on load or buildWarpLuts())
    std::array<ImageF32, kNumChannels> warp_lut_x;
    std::array<ImageF32, kNumChannels> warp_lut_y;

    // 1D focus response curves S_i(z) sampled along Z calibration scan
    std::vector<float> z_grid_um;
    std::array<std::vector<float>, kNumChannels> focus_response_curves;

    // Create a physically realistic default calibration from V3 design specs
    static CalibrationData createDefault(int width = kDefaultRoiWidth, int height = kDefaultRoiHeight);

    // Build dense sub-pixel LUTs from warp_params
    void buildWarpLuts();

    bool isValid() const noexcept;

    // Binary .ccal persistence with magic header + FNV-1a 64-bit checksum
    bool saveToFile(const std::string& path, std::string* error_out = nullptr) const;
    static bool loadFromFile(const std::string& path, CalibrationData& out, std::string* error_out = nullptr);
};

} // namespace edof
