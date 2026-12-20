#pragma once

#include "edof/core/calibration.hpp"
#include "edof/core/types.hpp"

namespace edof {

struct PreprocessorConfig {
    uint16_t saturation_threshold_adu = 4060; // Flag near-saturated 12-bit pixels
    int local_norm_radius = 12;               // Window radius for albedo-invariant local contrast normalization
    float local_norm_eps = 0.08f;             // Damping floor: prevents dark-region read-noise amplification
    bool use_bicubic_warp = true;             // Preserves high-frequency focus cues better than bilinear
    bool enable_pre_denoise = true;           // 3x3 Gaussian pre-filter removes 1-px white noise (below 5.1-px diffraction limit)
};

class Preprocessor {
public:
    explicit Preprocessor(PreprocessorConfig cfg = {});

    // Executes full 12-bit float radiometric calibration + sub-pixel 2D LUT registration
    // + albedo-invariant local contrast normalization.
    bool process(
        const RawSevenChannelStack& raw,
        const CalibrationData& cal,
        PreprocessedStack& out,
        double* elapsed_ms = nullptr) const;

private:
    PreprocessorConfig cfg_;
};

} // namespace edof
