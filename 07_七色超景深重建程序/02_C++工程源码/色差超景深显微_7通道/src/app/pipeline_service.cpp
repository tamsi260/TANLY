#include "edof/app/pipeline_service.hpp"

namespace edof {

PipelineService::PipelineService()
    : cal_(CalibrationData::createDefault(kDefaultRoiWidth, kDefaultRoiHeight)) {}

void PipelineService::setCalibration(CalibrationData cal) {
    cal_ = std::move(cal);
}

void PipelineService::setPreprocessorConfig(const PreprocessorConfig& cfg) {
    preprocessor_ = Preprocessor(cfg);
}

void PipelineService::setClassicalConfig(const ClassicalReconstructorConfig& cfg) {
    classical_ = ClassicalReconstructor(cfg);
}

void PipelineService::setHardware(std::shared_ptr<ICamera> camera, std::shared_ptr<ILedController> led) {
    camera_ = std::move(camera);
    led_ = std::move(led);
    acq_ = std::make_unique<AcquisitionController>(camera_, led_);
}

bool PipelineService::loadOnnxModel(const OnnxReconstructorConfig& cfg, std::string* error_out) {
    return onnx_.loadModel(cfg, error_out);
}

bool PipelineService::captureAndReconstruct(
    ReconstructorMode mode,
    RawSevenChannelStack& out_raw,
    ReconstructionResult& out_result,
    HealthCheckReport& out_health,
    double* acquisition_ms) {
    if (!acq_) {
        out_health.ok = false;
        out_health.errors.push_back("Hardware not initialized in PipelineService.");
        return false;
    }

    if (!acq_->acquireStack(cal_, out_raw, out_health, acquisition_ms)) {
        return false;
    }

    std::string err;
    if (!reconstructFromRaw(out_raw, mode, out_result, &err)) {
        out_health.ok = false;
        out_health.errors.push_back(err);
        return false;
    }
    return true;
}

bool PipelineService::reconstructFromRaw(
    const RawSevenChannelStack& raw,
    ReconstructorMode mode,
    ReconstructionResult& out_result,
    std::string* error_out) {
    PreprocessedStack pre;
    double pre_ms = 0.0;
    if (!preprocessor_.process(raw, cal_, pre, &pre_ms)) {
        if (error_out) *error_out = "Preprocessing failed (dimension or calibration mismatch).";
        return false;
    }

    bool ok = false;
    if (mode == ReconstructorMode::OnnxNeuralNet && onnx_.isLoaded()) {
        std::string onnx_err;
        ok = onnx_.reconstruct(pre, cal_, out_result, &onnx_err);
        if (!ok) {
            out_result.warnings.push_back("ONNX inference failed (" + onnx_err + "); falling back to Classical DFD.");
            ok = classical_.reconstruct(pre, cal_, out_result);
        }
    } else {
        if (mode == ReconstructorMode::OnnxNeuralNet) {
            out_result.warnings.push_back("ONNX model not loaded; using Classical DFD baseline.");
        }
        ok = classical_.reconstruct(pre, cal_, out_result);
    }

    if (!ok) {
        if (error_out) *error_out = "Reconstruction failed.";
        return false;
    }

    out_result.preprocess_ms = pre_ms;
    for (int ch = 0; ch < kNumChannels; ++ch) {
        if (pre.channel_saturation_ratio[ch] > 0.02f) {
            out_result.warnings.push_back(
                "Channel " + std::to_string(ch + 1) + " has >2% saturated pixels.");
        }
    }
    return true;
}

} // namespace edof
