#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace edof {

inline constexpr int kNumChannels = 6; // Green channel (CH4, 524 nm) temporarily disabled due to PCB VREF_4 fault

// Upgraded baseline aligned with repository TANLY (2026-12-04+ final spec):
// Camera: ToupTek G3M662M (Sony IMX662 STARVIS 2, 1920x1080, 2.9 um, 12-bit, Rolling Shutter)
// Objective: 19.6x / NA 0.44 chromatic dispersion objective, 1x coaxial tube (f=200 mm)
inline constexpr int kSensorFullWidth = 1920;
inline constexpr int kSensorFullHeight = 1080;
inline constexpr int kDefaultRoiWidth = 960;
inline constexpr int kDefaultRoiHeight = 960;
inline constexpr int kDefaultRoiOffsetX = 480; // Centered in 1920x1080
inline constexpr int kDefaultRoiOffsetY = 60;
inline constexpr int kSensorBitDepth = 12;
inline constexpr uint16_t kMaxAdcValue = (1u << kSensorBitDepth) - 1u; // 4095

inline constexpr float kNominalMagnification = 19.6f;
inline constexpr float kSensorPixelPitchUm = 2.9f; // IMX662 2.9 um pixel pitch
inline constexpr float kNominalUmPerPixel = kSensorPixelPitchUm / kNominalMagnification; // ~0.14796 um/px
inline constexpr float kMinDepthUm = -130.0f;
inline constexpr float kMaxDepthUm = 69.08f;
inline constexpr float kTotalDepthRangeUm = kMaxDepthUm - kMinDepthUm; // 199.08 um

// STM32 LED thermal safety limit (app_config.h: LED_AVG_MA_MAX = 300 mA)
inline constexpr float kLedAvgMaMax = 300.0f;
inline constexpr float kLedPeakMaMax = 1000.0f;

struct ChannelSpec {
    int index = 0;
    int hardware_channel_id = 1; // Physical STM32 LED channel ID (1..7); skips broken hardware CH4!
    const char* name = "";
    float lambda_min_nm = 0.0f;
    float lambda_center_nm = 0.0f;
    float lambda_max_nm = 0.0f;
    float z_min_um = 0.0f;
    float z_center_um = 0.0f;
    float z_max_um = 0.0f;
    float nominal_lateral_scale = 1.0f; // Relative to CH5 (551 nm reference)
};

// Six active channels (hardware CH4 / 524 nm green disabled to protect V_DAC from VREF_4 short)
inline constexpr std::array<ChannelSpec, kNumChannels> kDefaultChannelSpecs = {{
    {0, 1, "CH1", 450.0f, 459.0f, 469.0f, -129.0f, -114.5f, -100.0f, 0.9850f},
    {1, 2, "CH2", 469.0f, 479.0f, 489.0f, -100.0f,  -86.0f,  -72.0f, 0.9895f},
    {2, 3, "CH3", 489.0f, 500.0f, 511.0f,  -72.0f,  -57.5f,  -43.0f, 0.9935f},
    // Hardware CH4 (511-537 nm, 524 nm green) temporarily omitted
    {3, 5, "CH5", 537.0f, 551.0f, 566.0f,  -15.0f,   -1.0f,   13.0f, 1.0000f}, // Reference channel
    {4, 6, "CH6", 566.0f, 583.0f, 602.0f,   13.0f,   27.5f,   42.0f, 1.0065f},
    {5, 7, "CH7", 602.0f, 624.0f, 650.0f,   42.0f,   56.0f,   70.0f, 1.0145f},
}};

struct Rgb8 {
    uint8_t r = 0;
    uint8_t g = 0;
    uint8_t b = 0;
};

template <typename T>
struct Image2D {
    int width = 0;
    int height = 0;
    std::vector<T> data;

    Image2D() = default;
    Image2D(int w, int h, T init_val = T{})
        : width(w), height(h), data(static_cast<size_t>(w) * static_cast<size_t>(h), init_val) {}

    bool empty() const noexcept { return width <= 0 || height <= 0 || data.empty(); }
    size_t size() const noexcept { return data.size(); }

    T& at(int x, int y) {
        return data[static_cast<size_t>(y) * static_cast<size_t>(width) + static_cast<size_t>(x)];
    }
    const T& at(int x, int y) const {
        return data[static_cast<size_t>(y) * static_cast<size_t>(width) + static_cast<size_t>(x)];
    }

    T atClamped(int x, int y) const noexcept {
        int cx = std::clamp(x, 0, width - 1);
        int cy = std::clamp(y, 0, height - 1);
        return data[static_cast<size_t>(cy) * static_cast<size_t>(width) + static_cast<size_t>(cx)];
    }
};

using ImageU16  = Image2D<uint16_t>;
using ImageF32  = Image2D<float>;
using ImageU8   = Image2D<uint8_t>;
using ImageRgb8 = Image2D<Rgb8>;

struct RawSevenChannelStack {
    int width = 0;
    int height = 0;
    uint64_t timestamp_us = 0;
    uint64_t sequence_id = 0;
    std::array<float, kNumChannels> exposure_ms{};
    std::array<ImageU16, kNumChannels> frames;

    bool valid() const noexcept {
        if (width <= 0 || height <= 0) return false;
        for (const auto& f : frames) {
            if (f.width != width || f.height != height || f.empty()) return false;
        }
        return true;
    }
};

struct PreprocessedStack {
    int width = 0;
    int height = 0;
    // Radiometrically calibrated UNWARPED frames (for native-frame sharpness computation, V2 fix!)
    std::array<ImageF32, kNumChannels> calibrated_native;
    // Sub-pixel registered frames aligned to CH5 reference coordinate system [0, 1]
    std::array<ImageF32, kNumChannels> registered;
    // Albedo-invariant local contrast normalized channels (eliminates specimen color bias)
    std::array<ImageF32, kNumChannels> albedo_invariant;
    // Pre-computed native-frame focus energy warped into CH5 reference frame (eliminates resample bias!)
    std::array<ImageF32, kNumChannels> native_focus_warped;
    // Saturated/overexposed pixel mask across any channel (1 = saturated, 0 = valid)
    ImageU8 saturated_mask;
    std::array<float, kNumChannels> channel_mean_intensity{};
    std::array<float, kNumChannels> channel_saturation_ratio{};
};

enum class ReconstructorMode {
    ClassicalDfdV2,
    OnnxNeuralNet
};

struct ReconstructionResult {
    ReconstructorMode mode = ReconstructorMode::ClassicalDfdV2;
    ImageF32 edof_image;       // All-in-focus monochrome image [0, 1]
    ImageRgb8 true_color_rgb;  // CIE 1931 7-channel multispectral true-color EDOF
    ImageF32 depth_um;         // Continuous depth map in micrometers [-130, +69.08]
    ImageF32 confidence;       // Per-pixel reliability in [0, 1]
    double preprocess_ms = 0.0;
    double reconstruct_ms = 0.0;
    std::string backend_name;
    std::vector<std::string> warnings;
};

struct HealthCheckReport {
    bool ok = true;
    std::vector<std::string> warnings;
    std::vector<std::string> errors;
};

} // namespace edof
