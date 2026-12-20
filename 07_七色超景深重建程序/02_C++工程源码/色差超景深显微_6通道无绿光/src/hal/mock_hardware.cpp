#include "edof/hal/mock_hardware.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <random>

namespace edof {
namespace {

ImageF32 separableGaussianBlur(const ImageF32& src, float sigma) {
    if (sigma < 0.25f) return src;
    const int radius = std::min(16, static_cast<int>(std::ceil(2.5f * sigma)));
    std::vector<float> kernel(static_cast<size_t>(2 * radius + 1));
    float sum = 0.0f;
    for (int k = -radius; k <= radius; ++k) {
        float v = std::exp(-0.5f * static_cast<float>(k * k) / (sigma * sigma));
        kernel[static_cast<size_t>(k + radius)] = v;
        sum += v;
    }
    for (float& v : kernel) v /= sum;

    const int w = src.width;
    const int h = src.height;
    ImageF32 temp(w, h, 0.0f);
    ImageF32 dst(w, h, 0.0f);

    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            float acc = 0.0f;
            for (int k = -radius; k <= radius; ++k) {
                acc += kernel[static_cast<size_t>(k + radius)] * src.atClamped(x + k, y);
            }
            temp.at(x, y) = acc;
        }
    }
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            float acc = 0.0f;
            for (int k = -radius; k <= radius; ++k) {
                acc += kernel[static_cast<size_t>(k + radius)] * temp.atClamped(x, y + k);
            }
            dst.at(x, y) = acc;
        }
    }
    return dst;
}

float sampleBilinear(const ImageF32& img, float fx, float fy) {
    int x0 = static_cast<int>(std::floor(fx));
    int y0 = static_cast<int>(std::floor(fy));
    float tx = fx - static_cast<float>(x0);
    float ty = fy - static_cast<float>(y0);

    float v00 = img.atClamped(x0, y0);
    float v10 = img.atClamped(x0 + 1, y0);
    float v01 = img.atClamped(x0, y0 + 1);
    float v11 = img.atClamped(x0 + 1, y0 + 1);

    float top = v00 + tx * (v10 - v00);
    float bot = v01 + tx * (v11 - v01);
    return top + ty * (bot - top);
}

} // namespace

bool MockLedController::connect() {
    connected_ = true;
    active_channel_ = -1;
    return true;
}

void MockLedController::disconnect() {
    active_channel_ = -1;
    connected_ = false;
}

bool MockLedController::setActiveChannel(int channel_index, float /*current_ma*/) {
    if (!connected_) return false;
    if (channel_index < -1 || channel_index >= kNumChannels) return false;
    active_channel_ = channel_index;
    return true;
}

bool MockLedController::allOff() {
    active_channel_ = -1;
    return connected_;
}

bool MockLedController::armHardwareSequence(const std::array<float, kNumChannels>& /*exposure_ms*/) {
    return connected_;
}

MockChromaticCamera::MockChromaticCamera(
    std::shared_ptr<MockLedController> led_controller,
    const CalibrationData& cal,
    MockSpecimenType specimen,
    uint32_t seed)
    : led_(std::move(led_controller)), cal_(cal), specimen_(specimen), seed_(seed) {
    cfg_.roi_width = cal.meta.roi_width;
    cfg_.roi_height = cal.meta.roi_height;
    buildScene();
}

bool MockChromaticCamera::open() {
    opened_ = true;
    return true;
}

void MockChromaticCamera::close() {
    opened_ = false;
}

bool MockChromaticCamera::configure(const CameraConfig& cfg) {
    cfg_ = cfg;
    if (cfg_.roi_width != gt_.true_depth_um.width || cfg_.roi_height != gt_.true_depth_um.height) {
        cal_ = CalibrationData::createDefault(cfg_.roi_width, cfg_.roi_height);
        buildScene();
    }
    return true;
}

bool MockChromaticCamera::setExposureMs(float exposure_ms) {
    exposure_ms_ = std::max(0.1f, exposure_ms);
    return true;
}

bool MockChromaticCamera::flushBuffer() {
    return opened_;
}

void MockChromaticCamera::setSpecimen(MockSpecimenType specimen, uint32_t seed) {
    specimen_ = specimen;
    seed_ = seed;
    buildScene();
}

void MockChromaticCamera::buildScene() {
    const int w = cfg_.roi_width;
    const int h = cfg_.roi_height;
    gt_.true_depth_um = ImageF32(w, h, 0.0f);
    gt_.true_albedo_gray = ImageF32(w, h, 0.5f);

    std::mt19937 rng(seed_);
    std::uniform_real_distribution<float> uni(-1.0f, 1.0f);

    // Generate rich multi-frequency micro-texture (simulating lapped metal / matte PCB)
    ImageF32 fine_noise(w, h, 0.0f);
    for (float& v : fine_noise.data) v = uni(rng);
    ImageF32 mid_tex = separableGaussianBlur(fine_noise, 1.2f);

    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            float micro_pattern =
                0.28f * mid_tex.at(x, y) +
                0.14f * std::sin(0.55f * x + 0.12f * y) * std::cos(0.47f * y - 0.15f * x) +
                0.08f * fine_noise.at(x, y);
            float base_tex = std::clamp(0.58f + micro_pattern, 0.12f, 0.92f);
            gt_.true_albedo_gray.at(x, y) = base_tex;

            if (specimen_ == MockSpecimenType::StepBlock80Um) {
                // Left half at -52 um, right half at +28 um -> exact 80.0 um gauge block step
                gt_.true_depth_um.at(x, y) = (x < w / 2) ? -52.0f : 28.0f;
                gt_.expected_step_height_um = 80.0f;
            } else if (specimen_ == MockSpecimenType::SlantedPlane) {
                float t = static_cast<float>(x) / static_cast<float>(std::max(1, w - 1));
                gt_.true_depth_um.at(x, y) = -95.0f + 140.0f * t;
                gt_.expected_step_height_um = 0.0f;
            } else {
                // PcbColoredPads: substrate at -60 um, raised copper pad in center at +15 um (75 um step)
                bool in_pad = (x > w / 4 && x < 3 * w / 4 && y > h / 4 && y < 3 * h / 4);
                gt_.true_depth_um.at(x, y) = in_pad ? 15.0f : -60.0f;
                gt_.expected_step_height_um = 75.0f;
            }
        }
    }

    // Build per-channel spectral reflectance to realistically test albedo invariance
    for (int ch = 0; ch < kNumChannels; ++ch) {
        spectral_albedo_[ch] = ImageF32(w, h, 0.5f);
        for (int y = 0; y < h; ++y) {
            for (int x = 0; x < w; ++x) {
                float a = gt_.true_albedo_gray.at(x, y);
                if (specimen_ == MockSpecimenType::PcbColoredPads) {
                    bool in_pad = (x > w / 4 && x < 3 * w / 4 && y > h / 4 && y < 3 * h / 4);
                    if (in_pad) {
                        // Copper/gold reflects red/amber strongly, absorbs blue (6 active channels: CH1,2,3,5,6,7)
                        const float copper_curve[kNumChannels] = {0.42f, 0.50f, 0.62f, 0.92f, 1.00f, 1.05f};
                        a *= copper_curve[ch];
                    } else {
                        // Green solder mask peaks around 500-551 nm
                        const float green_curve[kNumChannels] = {0.35f, 0.55f, 0.85f, 0.95f, 0.50f, 0.30f};
                        a *= green_curve[ch];
                    }
                }
                spectral_albedo_[ch].at(x, y) = std::clamp(a, 0.05f, 0.98f);
            }
        }
    }
}

bool MockChromaticCamera::captureFrame(int channel_hint, ImageU16& out_frame, uint64_t& out_timestamp_us) {
    if (!opened_) return false;
    int ch = (led_ && led_->activeChannel() >= 0) ? led_->activeChannel() : channel_hint;
    if (ch < 0 || ch >= kNumChannels) return false;

    const int w = cfg_.roi_width;
    const int h = cfg_.roi_height;

    // 1. Precompute discrete defocus blur stack for this channel's spectral albedo
    constexpr int kBlurLevels = 8;
    const float sigmas[kBlurLevels] = {0.0f, 0.7f, 1.4f, 2.2f, 3.2f, 4.4f, 5.8f, 7.5f};
    std::array<ImageF32, kBlurLevels> blur_stack;
    blur_stack[0] = spectral_albedo_[ch];
    for (int l = 1; l < kBlurLevels; ++l) {
        blur_stack[l] = separableGaussianBlur(spectral_albedo_[ch], sigmas[l]);
    }

    // 2. Render spatially varying defocus in reference coordinates
    ImageF32 ref_blurred(w, h, 0.0f);
    const float z_ch = cal_.channel_z_um[ch];
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            float dz = std::abs(gt_.true_depth_um.at(x, y) - z_ch);
            // Physical defocus blur sigma scales roughly linearly with |dz| (~0.065 px/um for NA 0.44)
            float sigma = 0.065f * dz;
            // Interpolate across precomputed blur stack
            int idx = 0;
            while (idx + 1 < kBlurLevels - 1 && sigmas[idx + 1] < sigma) {
                ++idx;
            }
            float s0 = sigmas[idx];
            float s1 = sigmas[idx + 1];
            float t = std::clamp((sigma - s0) / std::max(1e-4f, s1 - s0), 0.0f, 1.0f);
            ref_blurred.at(x, y) = (1.0f - t) * blur_stack[idx].at(x, y) + t * blur_stack[idx + 1].at(x, y);
        }
    }

    // 3. Apply inverse lateral chromatic aberration (so raw sensor image exhibits ~3% LCA),
    //    vignetting, dark offset, and 12-bit read noise.
    out_frame = ImageU16(w, h, 0);
    const float cx = 0.5f * static_cast<float>(w - 1);
    const float cy = 0.5f * static_cast<float>(h - 1);
    const auto& wp = cal_.warp_params[ch];
    const float inv_scale = 1.0f / std::max(1e-4f, wp.scale);

    std::mt19937 noise_rng(seed_ + static_cast<uint32_t>(ch * 997));
    std::normal_distribution<float> gauss(0.0f, read_noise_adu_);

    const float exp_ratio = exposure_ms_ / std::max(0.1f, cal_.channel_exposure_ms[ch]);

    for (int y = 0; y < h; ++y) {
        float dy = static_cast<float>(y) - cy - wp.shift_y;
        for (int x = 0; x < w; ++x) {
            float dx = static_cast<float>(x) - cx - wp.shift_x;
            float r2 = dx * dx + dy * dy;
            // Approximate inverse of radial distortion
            float inv_rad = inv_scale / (1.0f + wp.k1 * r2 * inv_scale * inv_scale);
            float rx = cx + dx * inv_rad;
            float ry = cy + dy * inv_rad;

            float intensity = sampleBilinear(ref_blurred, rx, ry);
            float vignetting = 1.0f / std::max(0.1f, cal_.flat_gain[ch].at(x, y));
            float dark = cal_.dark_frame.at(x, y);
            float adu = dark + intensity * vignetting * exp_ratio * 3200.0f + gauss(noise_rng);
            out_frame.at(x, y) = static_cast<uint16_t>(std::clamp(std::lround(adu), 0L, static_cast<long>(kMaxAdcValue)));
        }
    }

    auto now = std::chrono::steady_clock::now().time_since_epoch();
    out_timestamp_us = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::microseconds>(now).count());
    return true;
}

} // namespace edof
