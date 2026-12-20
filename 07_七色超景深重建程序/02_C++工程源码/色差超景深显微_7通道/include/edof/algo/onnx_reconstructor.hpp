#pragma once

#include "edof/core/calibration.hpp"
#include "edof/core/types.hpp"

#include <memory>
#include <string>

namespace edof {

struct OnnxReconstructorConfig {
    std::string model_path;
    bool prefer_coreml_on_macos = true;
    bool use_albedo_invariant_input = true;
    int num_intra_threads = 4;
    bool run_warmup_on_load = true;
};

// Cross-platform ONNX Runtime inference engine:
// - Apple Silicon (Mac mini M4): CoreML Execution Provider (ANE/GPU, 15-25 ms target)
// - Windows: CPU / DirectML Execution Provider
// - Enforces fixed input shape [1, 7, 704, 704] to prevent CoreML dynamic-shape CPU fallback.
class OnnxReconstructor {
public:
    OnnxReconstructor();
    ~OnnxReconstructor();

    bool loadModel(const OnnxReconstructorConfig& cfg, std::string* error_out = nullptr);
    bool isLoaded() const noexcept;
    std::string activeExecutionProvider() const;

    bool reconstruct(
        const PreprocessedStack& input,
        const CalibrationData& cal,
        ReconstructionResult& out,
        std::string* error_out = nullptr) const;

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};

} // namespace edof
