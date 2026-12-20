#pragma once

#include "edof/core/calibration.hpp"
#include "edof/core/types.hpp"

namespace edof {

struct ClassicalReconstructorConfig {
    int focus_window_radius = 8;             // Spatial aggregation window (~2.5 um on IMX662) for low-variance focus
    float psf_template_sigma_um = 23.0f;     // Analytic broadband PSF response width matched to step=2/4 focus operator
    bool use_albedo_invariant_focus = true;  // Use native-frame albedo-invariant focus energy (V2 fix)
    bool subtract_noise_floor = true;        // Subtract per-channel bandpass noise floor to kill flat-area snow noise
    bool apply_median_despike = true;        // 3x3 confidence-weighted median filter eliminates isolated salt-and-pepper spikes
    bool apply_confidence_smoothing = true;  // Step-preserving guided/bilateral smoothing weighted by reliability
    int smoothing_radius = 3;
    float unsharp_amount = 0.25f;            // Lightweight high-frequency restoration
    bool synthesize_cie_true_color = true;   // CIE 1931 7-channel multispectral true-color EDOF synthesis
};

class ClassicalReconstructor {
public:
    explicit ClassicalReconstructor(ClassicalReconstructorConfig cfg = {});

    bool reconstruct(
        const PreprocessedStack& input,
        const CalibrationData& cal,
        ReconstructionResult& out) const;

private:
    ClassicalReconstructorConfig cfg_;
};

} // namespace edof
