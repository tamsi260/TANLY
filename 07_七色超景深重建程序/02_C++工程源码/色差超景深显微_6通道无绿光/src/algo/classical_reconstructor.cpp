#include "edof/algo/classical_reconstructor.hpp"
#include "edof/core/parallel.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <vector>

namespace edof {
namespace {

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

ImageF32 computeRegisteredFocusEnergy(const ImageF32& img, int window_radius) {
    const int w = img.width;
    const int h = img.height;
    ImageF32 raw_focus(w, h, 0.0f);
    for (int y = 2; y < h - 2; ++y) {
        for (int x = 2; x < w - 2; ++x) {
            const float c = img.at(x, y);
            const float l = img.at(x - 2, y);
            const float r = img.at(x + 2, y);
            const float u = img.at(x, y - 2);
            const float d = img.at(x, y + 2);
            const float ml = std::abs(2.0f * c - l - r) + std::abs(2.0f * c - u - d);
            const float gx = 0.5f * (r - l);
            const float gy = 0.5f * (d - u);
            raw_focus.at(x, y) = 0.65f * ml + 0.35f * std::sqrt(gx * gx + gy * gy);
        }
    }
    return fastBoxBlur(raw_focus, window_radius);
}

float estimateChannelLowPercentile(const ImageF32& focus_img) {
    std::vector<float> samples;
    samples.reserve((focus_img.width / 4 + 1) * (focus_img.height / 4 + 1));
    for (int y = 4; y < focus_img.height - 4; y += 4) {
        for (int x = 4; x < focus_img.width - 4; x += 4) {
            samples.push_back(focus_img.at(x, y));
        }
    }
    if (samples.empty()) return 0.0f;
    size_t idx = static_cast<size_t>(samples.size() * 0.05);
    std::nth_element(samples.begin(), samples.begin() + static_cast<ptrdiff_t>(idx), samples.end());
    return samples[idx];
}

// Multi-threaded 3x3 Confidence-Weighted Median Filter
ImageF32 weightedMedian3x3(const ImageF32& depth, const ImageF32& conf) {
    const int w = depth.width;
    const int h = depth.height;
    ImageF32 out(w, h, 0.0f);

    struct Pair { float z; float w; };
    parallelFor(0, h, [&](int y) {
        std::array<Pair, 9> buf;
        for (int x = 0; x < w; ++x) {
            int k = 0;
            float w_total = 0.0f;
            for (int dy = -1; dy <= 1; ++dy) {
                for (int dx = -1; dx <= 1; ++dx) {
                    float wt = std::max(0.01f, conf.atClamped(x + dx, y + dy));
                    buf[k++] = Pair{depth.atClamped(x + dx, y + dy), wt};
                    w_total += wt;
                }
            }
            std::sort(buf.begin(), buf.end(), [](const Pair& a, const Pair& b) { return a.z < b.z; });
            float half = 0.5f * w_total;
            float acc = 0.0f;
            float med = buf[4].z;
            for (int i = 0; i < 9; ++i) {
                acc += buf[i].w;
                if (acc >= half) {
                    med = buf[i].z;
                    break;
                }
            }
            out.at(x, y) = med;
        }
    });
    return out;
}

ImageF32 diffuseLowConfidence(const ImageF32& depth, const ImageF32& conf, int passes = 3) {
    const int w = depth.width;
    const int h = depth.height;
    ImageF32 cur = depth;
    ImageF32 nxt = depth;

    for (int p = 0; p < passes; ++p) {
        parallelFor(1, h - 1, [&](int y) {
            for (int x = 1; x < w - 1; ++x) {
                if (conf.at(x, y) >= 0.18f) {
                    nxt.at(x, y) = cur.at(x, y);
                    continue;
                }
                float w_sum = 0.0f;
                float z_sum = 0.0f;
                for (int dy = -1; dy <= 1; ++dy) {
                    for (int dx = -1; dx <= 1; ++dx) {
                        float wt = std::max(0.01f, conf.at(x + dx, y + dy));
                        w_sum += wt;
                        z_sum += wt * cur.at(x + dx, y + dy);
                    }
                }
                nxt.at(x, y) = (w_sum > 1e-6f) ? (z_sum / w_sum) : cur.at(x, y);
            }
        });
        cur.data.swap(nxt.data);
    }
    return cur;
}

ImageF32 stepPreservingSmooth(
    const ImageF32& depth,
    const ImageF32& conf,
    const ImageF32& guide,
    int radius) {
    const int w = depth.width;
    const int h = depth.height;
    ImageF32 out(w, h, 0.0f);
    constexpr float sigma_guide = 0.12f;
    constexpr float sigma_depth_step = 18.0f;
    constexpr float inv_2sg2 = 1.0f / (2.0f * sigma_guide * sigma_guide);
    constexpr float inv_2sd2 = 1.0f / (2.0f * sigma_depth_step * sigma_depth_step);

    parallelFor(0, h, [&](int y) {
        for (int x = 0; x < w; ++x) {
            const float gc = guide.at(x, y);
            const float zc = depth.at(x, y);
            float w_sum = 0.0f;
            float z_sum = 0.0f;
            for (int dy = -radius; dy <= radius; ++dy) {
                for (int dx = -radius; dx <= radius; ++dx) {
                    const float g = guide.atClamped(x + dx, y + dy);
                    const float z = depth.atClamped(x + dx, y + dy);
                    const float c = std::max(0.02f, conf.atClamped(x + dx, y + dy));
                    const float dg = g - gc;
                    const float dz = z - zc;
                    const float weight = c * std::exp(-dg * dg * inv_2sg2 - dz * dz * inv_2sd2);
                    w_sum += weight;
                    z_sum += weight * z;
                }
            }
            out.at(x, y) = (w_sum > 1e-6f) ? (z_sum / w_sum) : zc;
        }
    });
    return out;
}

ImageRgb8 synthesizeCieTrueColor(const PreprocessedStack& input, const ImageF32& edof) {
    const int w = input.width;
    const int h = input.height;
    ImageRgb8 rgb(w, h, Rgb8{0, 0, 0});

    // White-balanced 6-channel sRGB weights for [459, 479, 500, 551, 583, 624] nm (CH4 524 nm omitted)
    constexpr float kW_R[kNumChannels] = {0.04f, 0.00f, 0.00f, 0.15f, 0.37f, 0.44f};
    constexpr float kW_G[kNumChannels] = {0.03f, 0.12f, 0.28f, 0.42f, 0.12f, 0.03f};
    constexpr float kW_B[kNumChannels] = {0.51f, 0.37f, 0.12f, 0.00f, 0.00f, 0.00f};

    parallelFor(0, h, [&](int y) {
        for (int x = 0; x < w; ++x) {
            const size_t i = static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x);
            float r = 0.0f, g = 0.0f, b = 0.0f;
            for (int ch = 0; ch < kNumChannels; ++ch) {
                const float v = input.registered[ch].data[i];
                r += kW_R[ch] * v;
                g += kW_G[ch] * v;
                b += kW_B[ch] * v;
            }
            const float luma_rgb = std::max(1e-4f, 0.2126f * r + 0.7152f * g + 0.0722f * b);
            const float scale = edof.data[i] / luma_rgb;
            auto toU8 = [](float lin) -> uint8_t {
                float s = std::pow(std::clamp(lin, 0.0f, 1.0f), 1.0f / 1.15f);
                return static_cast<uint8_t>(std::clamp(std::lround(s * 255.0f), 0L, 255L));
            };
            rgb.data[i] = Rgb8{toU8(r * scale), toU8(g * scale), toU8(b * scale)};
        }
    });
    return rgb;
}

} // namespace

ClassicalReconstructor::ClassicalReconstructor(ClassicalReconstructorConfig cfg) : cfg_(cfg) {}

bool ClassicalReconstructor::reconstruct(
    const PreprocessedStack& input,
    const CalibrationData& cal,
    ReconstructionResult& out) const {
    if (input.width <= 0 || input.height <= 0 || !cal.isValid()) return false;

    const auto t0 = std::chrono::steady_clock::now();
    const int w = input.width;
    const int h = input.height;
    const size_t n_pix = static_cast<size_t>(w) * static_cast<size_t>(h);

    // 1. Parallel per-channel focus volume aggregation
    std::array<ImageF32, kNumChannels> focus_vol;
    parallelFor(0, kNumChannels, [&](int ch) {
        if (cfg_.use_albedo_invariant_focus && !input.native_focus_warped[ch].empty()) {
            focus_vol[ch] = fastBoxBlur(input.native_focus_warped[ch], cfg_.focus_window_radius);
        } else {
            focus_vol[ch] = computeRegisteredFocusEnergy(input.registered[ch], cfg_.focus_window_radius);
        }
    });

    // 1b. Uniform bandpass noise floor (min over channels of p05)
    float uniform_noise_floor = 0.0f;
    if (cfg_.subtract_noise_floor) {
        float min_floor = 1e9f;
        for (int ch = 0; ch < kNumChannels; ++ch) {
            min_floor = std::min(min_floor, estimateChannelLowPercentile(focus_vol[ch]));
        }
        uniform_noise_floor = (min_floor < 1e8f) ? (min_floor * 0.65f) : 0.0f;
    }

    // 2. Build fine 1-um analytic 7-D PSF template dictionary over [-130, +70] um (201 points)
    //    Searched via Coarse-to-Fine (10 um coarse -> 1 um fine) for 2.5x fewer ops + 2x finer grid!
    constexpr int kFineSteps = 201;
    constexpr int kCoarseStride = 10; // 21 coarse points (0, 10, ..., 200)
    std::array<float, kFineSteps> z_grid{};
    std::array<std::array<float, kNumChannels>, kFineSteps> sqrt_templates{};
    const float inv_sigma2 = 1.0f / (cfg_.psf_template_sigma_um * cfg_.psf_template_sigma_um);

    for (int k = 0; k < kFineSteps; ++k) {
        const float z = -130.0f + static_cast<float>(k);
        z_grid[k] = z;
        float sum = 0.0f;
        float raw_t[kNumChannels];
        for (int ch = 0; ch < kNumChannels; ++ch) {
            const float dz = z - cal.channel_z_um[ch];
            raw_t[ch] = 1.0f / (1.0f + dz * dz * inv_sigma2);
            sum += raw_t[ch];
        }
        for (int ch = 0; ch < kNumChannels; ++ch) {
            sqrt_templates[k][ch] = std::sqrt(raw_t[ch] / std::max(sum, 1e-8f));
        }
    }

    ImageF32 edof(w, h, 0.0f);
    ImageF32 depth(w, h, 0.0f);
    ImageF32 conf(w, h, 0.0f);

    // 3. Multi-threaded Coarse-to-Fine 7-D Hellinger matching + parabolic sub-um refinement
    parallelFor(0, h, [&](int y) {
        for (int x = 0; x < w; ++x) {
            const size_t i = static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x);
            float f_vals[kNumChannels];
            float f_sum = 0.0f;
            float f_max = 0.0f;

            for (int ch = 0; ch < kNumChannels; ++ch) {
                f_vals[ch] = std::max(0.0f, focus_vol[ch].data[i] - uniform_noise_floor);
                f_sum += f_vals[ch];
                f_max = std::max(f_max, f_vals[ch]);
            }

            const float denom = std::max(f_sum, 1e-6f);
            float sqrt_f[kNumChannels];
            float w2_sum = 0.0f;
            float edof_num = 0.0f;
            for (int ch = 0; ch < kNumChannels; ++ch) {
                const float p = f_vals[ch] / denom;
                sqrt_f[ch] = std::sqrt(p);
                const float w2 = p * p;
                w2_sum += w2;
                edof_num += w2 * input.registered[ch].data[i];
            }

            auto scoreAt = [&](int k) -> float {
                float dot = 0.0f;
                const auto& tmpl = sqrt_templates[k];
                for (int ch = 0; ch < kNumChannels; ++ch) dot += sqrt_f[ch] * tmpl[ch];
                return dot;
            };

            // Stage A: Coarse search (every 10 um, 21 points) + capture far-field second-best
            int coarse_best_k = 0;
            float coarse_best = -1.0f;
            float coarse_scores[21];
            for (int ci = 0; ci <= 20; ++ci) {
                const int k = ci * kCoarseStride;
                const float s = scoreAt(k);
                coarse_scores[ci] = s;
                if (s > coarse_best) {
                    coarse_best = s;
                    coarse_best_k = k;
                }
            }

            // Stage B: Fine search (+/- 10 um around coarse_best_k, 1 um step)
            const int fine_lo = std::max(0, coarse_best_k - kCoarseStride);
            const int fine_hi = std::min(kFineSteps - 1, coarse_best_k + kCoarseStride);
            int best_k = coarse_best_k;
            float best_score = coarse_best;
            for (int k = fine_lo; k <= fine_hi; ++k) {
                const float s = scoreAt(k);
                if (s > best_score) {
                    best_score = s;
                    best_k = k;
                }
            }

            // Sub-um parabolic refinement around best_k (1 um grid)
            float z_est = z_grid[best_k];
            if (best_k > 0 && best_k < kFineSteps - 1) {
                const float sm = scoreAt(best_k - 1);
                const float sc = best_score;
                const float sp = scoreAt(best_k + 1);
                const float curv = sm - 2.0f * sc + sp;
                if (curv < -1e-7f) {
                    const float delta = std::clamp(0.5f * (sm - sp) / curv, -0.5f, 0.5f);
                    z_est += delta;
                }
            }

            // Second-best valley margin from coarse grid outside +/- 20 um
            float second_best = 0.0f;
            for (int ci = 0; ci <= 20; ++ci) {
                if (std::abs(ci * kCoarseStride - best_k) > 20) {
                    second_best = std::max(second_best, coarse_scores[ci]);
                }
            }

            const float margin_conf = std::clamp((best_score - second_best) / 0.12f, 0.0f, 1.0f);
            const float texture_conf = std::clamp(f_max / 0.05f, 0.0f, 1.0f);
            float c_val = margin_conf * texture_conf;
            if (input.saturated_mask.data[i] != 0) c_val *= 0.1f;

            depth.data[i] = std::clamp(z_est, kMinDepthUm, kMaxDepthUm);
            edof.data[i] = std::clamp(edof_num / std::max(w2_sum, 1e-6f), 0.0f, 1.0f);
            conf.data[i] = c_val;
        }
    });

    // 4. Lightweight high-frequency restoration
    if (cfg_.unsharp_amount > 0.0f) {
        ImageF32 blurred = fastBoxBlur(edof, 2);
        for (size_t i = 0; i < n_pix; ++i) {
            edof.data[i] = std::clamp(edof.data[i] + cfg_.unsharp_amount * (edof.data[i] - blurred.data[i]), 0.0f, 1.0f);
        }
    }

    // 5. Parallel anti-noise post-processing chain
    if (cfg_.apply_median_despike) {
        depth = weightedMedian3x3(depth, conf);
        depth = diffuseLowConfidence(depth, conf, 3);
    }
    if (cfg_.apply_confidence_smoothing && cfg_.smoothing_radius > 0) {
        depth = stepPreservingSmooth(depth, conf, edof, cfg_.smoothing_radius);
    }

    // 6. Parallel CIE 1931 7-channel multispectral true-color EDOF synthesis
    ImageRgb8 true_color;
    if (cfg_.synthesize_cie_true_color) {
        true_color = synthesizeCieTrueColor(input, edof);
    }

    const auto t1 = std::chrono::steady_clock::now();

    out.mode = ReconstructorMode::ClassicalDfdV2;
    out.edof_image = std::move(edof);
    out.true_color_rgb = std::move(true_color);
    out.depth_um = std::move(depth);
    out.confidence = std::move(conf);
    out.reconstruct_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
    out.backend_name = "Classical V2-MT 6CH (No-Green CH4 Bypass + CIE RGB)";
    return true;
}

} // namespace edof
