#pragma once

#include "edof/algo/classical_reconstructor.hpp"
#include "edof/algo/measurement.hpp"
#include "edof/algo/onnx_reconstructor.hpp"
#include "edof/algo/preprocessor.hpp"
#include "edof/core/calibration.hpp"
#include "edof/core/raw_recorder.hpp"
#include "edof/hal/acquisition_controller.hpp"

#include <memory>
#include <string>

namespace edof {

// High-level end-to-end application service decoupled from Qt UI.
class PipelineService {
public:
    PipelineService();

    void setCalibration(CalibrationData cal);
    const CalibrationData& calibration() const noexcept { return cal_; }

    void setPreprocessorConfig(const PreprocessorConfig& cfg);
    void setClassicalConfig(const ClassicalReconstructorConfig& cfg);

    void setHardware(std::shared_ptr<ICamera> camera, std::shared_ptr<ILedController> led);
    bool loadOnnxModel(const OnnxReconstructorConfig& cfg, std::string* error_out = nullptr);
    bool hasOnnxModel() const noexcept { return onnx_.isLoaded(); }

    // Capture a fresh 7-channel stack from active hardware (or Mock) and reconstruct
    bool captureAndReconstruct(
        ReconstructorMode mode,
        RawSevenChannelStack& out_raw,
        ReconstructionResult& out_result,
        HealthCheckReport& out_health,
        double* acquisition_ms = nullptr);

    // Reconstruct directly from an existing or replayed 7-channel raw stack
    bool reconstructFromRaw(
        const RawSevenChannelStack& raw,
        ReconstructorMode mode,
        ReconstructionResult& out_result,
        std::string* error_out = nullptr);

private:
    CalibrationData cal_;
    std::shared_ptr<ICamera> camera_;
    std::shared_ptr<ILedController> led_;
    std::unique_ptr<AcquisitionController> acq_;
    Preprocessor preprocessor_;
    ClassicalReconstructor classical_;
    OnnxReconstructor onnx_;
};

} // namespace edof
