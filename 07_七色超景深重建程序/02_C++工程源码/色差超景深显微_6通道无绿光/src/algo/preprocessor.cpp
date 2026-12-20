#include "edof/algo/preprocessor.hpp"
#include "edof/core/parallel.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <vector>

namespace edof {
namespace {

inline float cubicWeight(float x) {
    x = std::abs(x);
    if (x <= 1.0f) return (1.5f * x - 2.5f) * x * x + 1.0f;
    if (x < 2.0f) return ((-0.5f * x + 2.5f) * x - 4.0f) * x + 2.0f;
    return 0.0f;
}

float sampleBicubic(const ImageF32& img, float fx, float fy) {
    const int ix = static_cast<int>(std::floor(fx));
    const int iy = static_cast<int>(std::floor(fy));
    const float dx = fx - static_cast<float>(ix);
    const float dy = fy - static_cast<float>(iy);

    float wx[4], wy[4];
    for (int k = 0; k < 4; ++k) {
        wx[k] = cubicWeight(static_cast<float>(k - 1) - dx);
        wy[k] = cubicWeight(static_cast<float>(k - 1) - dy);
    }

    float sum = 0.0f;
    for (int j = 0; j < 4; ++j) {
        float row = 0.0f;
        const int y = iy + j - 1;
        for (int i = 0; i < 4; ++i) {
            row += wx[i] * img.atClamped(ix + i - 1, y);
        }
        sum += wy[j] * row;
    }
    return sum;
}

float sampleBilinear(const ImageF32& img, float fx, float fy) {
    const int x0 = static_cast<int>(std::floor(fx));
    const int y0 = static_cast<int>(std::floor(fy));
    const float tx = fx - static_cast<float>(x0);
    const float ty = fy - static_cast<float>(y0);
    const float v00 = img.atClamped(x0, y0);
    const float v10 = img.atClamped(x0 + 1, y0);
    const float v01 = img.atClamped(x0, y0 + 1);
    const float v11 = img.atClamped(x0 + 1, y0 + 1);
    return (v00 + tx * (v10 - v00)) * (1.0f - ty) + (v01 + tx * (v11 - v01)) * ty;
}

ImageF32 fastBoxBlur(const ImageF32& src, int radius) {
    const int w = src.width;
    const int h = src.height;
    if (radius <= 0) return src;

    ImageF32 tmp(w, h, 0.0f);
    ImageF32 dst(w, h, 0.0f);
    const float inv_k = 1.0f / static_cast<float>(2 * radius + 1);

    for (int y = 0; y < h; ++y) {
        float acc = 0.0f;
        for (int k = -radius; k <= radius; ++k) acc += src.atClamped(k, y);
        tmp.at(0, y) = acc * inv_k;
        for (int x = 1; x < w; ++x) {
            acc += src.atClamped(x + radius, y) - src.atClamped(x - radius - 1, y);
            tmp.at(x, y) = acc * inv_k;
        }
    }
    for (int x = 0; x < w; ++x) {
        float acc = 0.0f;
        for (int k = -radius; k <= radius; ++k) acc += tmp.atClamped(x, k);
        dst.at(x, 0) = acc * inv_k;
        for (int y = 1; y < h; ++y) {
            acc += tmp.atClamped(x, y + radius) - tmp.atClamped(x, y - radius - 1);
            dst.at(x, y) = acc * inv_k;
        }
    }
    return dst;
}

// Fast 3x3 separable Gaussian [0.25, 0.5, 0.25] removes 1-px sensor white noise
// while preserving optical detail (diffraction limit ~0.76 um spans ~5.1 px on IMX662).
ImageF32 gaussian3x3(const ImageF32& src) {
    const int w = src.width;
    const int h = src.height;
    ImageF32 tmp(w, h, 0.0f);
    ImageF32 dst(w, h, 0.0f);

    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            tmp.at(x, y) = 0.25f * src.atClamped(x - 1, y)
                         + 0.50f * src.at(x, y)
                         + 0.25f * src.atClamped(x + 1, y);
        }
    }
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            dst.at(x, y) = 0.25f * tmp.atClamped(x, y - 1)
                         + 0.50f * tmp.at(x, y)
                         + 0.25f * tmp.atClamped(x, y + 1);
        }
    }
    return dst;
}

// Compute multi-scale Modified Laplacian + Tenengrad focus energy on UNWARPED native frame
// Uses step=2 and step=4 after 3x3 Gaussian pre-denoise so 1-px sensor noise is rejected.
ImageF32 computeNativeFocusEnergy(const ImageF32& native_norm, bool pre_denoise) {
    const ImageF32 smooth = pre_denoise ? gaussian3x3(native_norm) : native_norm;
    const int w = smooth.width;
    const int h = smooth.height;
    ImageF32 energy(w, h, 0.0f);

    for (int y = 4; y < h - 4; ++y) {
        for (int x = 4; x < w - 4; ++x) {
            const float c = smooth.at(x, y);
            // Scale 1 (step = 2 px, ~0.30 um): matched to optical diffraction cutoff, rejects 1-px white noise
            const float l2 = smooth.at(x - 2, y);
            const float r2 = smooth.at(x + 2, y);
            const float u2 = smooth.at(x, y - 2);
            const float d2 = smooth.at(x, y + 2);
            const float ml2 = std::abs(2.0f * c - l2 - r2) + std::abs(2.0f * c - u2 - d2);

            // Scale 2 (step = 4 px, ~0.60 um): high SNR mid-frequency focus cue
            const float l4 = smooth.at(x - 4, y);
            const float r4 = smooth.at(x + 4, y);
            const float u4 = smooth.at(x, y - 4);
            const float d4 = smooth.at(x, y + 4);
            const float ml4 = std::abs(2.0f * c - l4 - r4) + std::abs(2.0f * c - u4 - d4);

            const float gx = 0.5f * (r2 - l2);
            const float gy = 0.5f * (d2 - u2);
            const float ten = std::sqrt(gx * gx + gy * gy);

            energy.at(x, y) = 0.45f * ml2 + 0.30f * ml4 + 0.25f * ten;
        }
    }
    return energy;
}

} // namespace

Preprocessor::Preprocessor(PreprocessorConfig cfg) : cfg_(cfg) {}

bool Preprocessor::process(
    const RawSevenChannelStack& raw,
    const CalibrationData& cal,
    PreprocessedStack& out,
    double* elapsed_ms) const {
    if (!raw.valid() || !cal.isValid()) return false;
    if (raw.width != cal.meta.roi_width || raw.height != cal.meta.roi_height) return false;

    const auto t0 = std::chrono::steady_clock::now();
    const int w = raw.width;
    const int h = raw.height;
    const size_t n_pix = static_cast<size_t>(w) * static_cast<size_t>(h);

    PreprocessedStack res;
    res.width = w;
    res.height = h;
    res.saturated_mask = ImageU8(w, h, 0);

    const float inv_norm = 1.0f / static_cast<float>(kMaxAdcValue);

    // Parallelize all 7 channels simultaneously across CPU cores
    std::array<ImageU8, kNumChannels> per_ch_sat;
    parallelFor(0, kNumChannels, [&](int ch) {
        ImageF32 calibrated(w, h, 0.0f);
        ImageU8 sat_mask(w, h, 0);
        size_t sat_count = 0;
        double mean_sum = 0.0;

        for (size_t i = 0; i < n_pix; ++i) {
            const uint16_t raw_val = raw.frames[ch].data[i];
            if (raw_val >= cfg_.saturation_threshold_adu) {
                sat_mask.data[i] = 1;
                ++sat_count;
            }
            float corrected = (static_cast<float>(raw_val) - cal.dark_frame.data[i]) * cal.flat_gain[ch].data[i];
            corrected = std::clamp(corrected * inv_norm, 0.0f, 1.0f);
            calibrated.data[i] = corrected;
            mean_sum += corrected;
        }

        res.channel_mean_intensity[ch] = static_cast<float>(mean_sum / static_cast<double>(n_pix));
        res.channel_saturation_ratio[ch] = static_cast<float>(sat_count) / static_cast<float>(n_pix);

        // TANLY V2 Fix: Compute albedo-invariant local contrast & multi-scale focus energy
        // on the UNWARPED native frame BEFORE resampling so CH5 has zero resampling advantage.
        ImageF32 native_local_mean = fastBoxBlur(calibrated, cfg_.local_norm_radius);
        ImageF32 native_albedo_inv(w, h, 0.0f);
        for (size_t i = 0; i < n_pix; ++i) {
            native_albedo_inv.data[i] = calibrated.data[i] / (native_local_mean.data[i] + cfg_.local_norm_eps);
        }
        ImageF32 native_focus = computeNativeFocusEnergy(native_albedo_inv, cfg_.enable_pre_denoise);

        // Sub-pixel lateral chromatic aberration registration (CH_i -> CH5 reference frame)
        ImageF32 warped(w, h, 0.0f);
        ImageF32 warped_albedo(w, h, 0.0f);
        ImageF32 warped_focus(w, h, 0.0f);
        const auto& lut_x = cal.warp_lut_x[ch];
        const auto& lut_y = cal.warp_lut_y[ch];
        for (int y = 0; y < h; ++y) {
            for (int x = 0; x < w; ++x) {
                const float sx = lut_x.at(x, y);
                const float sy = lut_y.at(x, y);
                float val = cfg_.use_bicubic_warp ? sampleBicubic(calibrated, sx, sy)
                                                  : sampleBilinear(calibrated, sx, sy);
                warped.at(x, y) = std::clamp(val, 0.0f, 1.0f);
                warped_albedo.at(x, y) = std::max(0.0f, sampleBilinear(native_albedo_inv, sx, sy));
                warped_focus.at(x, y) = std::max(0.0f, sampleBilinear(native_focus, sx, sy));
            }
        }

        per_ch_sat[ch] = std::move(sat_mask);
        res.calibrated_native[ch] = std::move(calibrated);
        res.registered[ch] = std::move(warped);
        res.albedo_invariant[ch] = std::move(warped_albedo);
        res.native_focus_warped[ch] = std::move(warped_focus);
    });

    for (int ch = 0; ch < kNumChannels; ++ch) {
        for (size_t i = 0; i < n_pix; ++i) {
            if (per_ch_sat[ch].data[i]) res.saturated_mask.data[i] = 1;
        }
    }

    const auto t1 = std::chrono::steady_clock::now();
    if (elapsed_ms) {
        *elapsed_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
    }

    out = std::move(res);
    return true;
}

} // namespace edof
