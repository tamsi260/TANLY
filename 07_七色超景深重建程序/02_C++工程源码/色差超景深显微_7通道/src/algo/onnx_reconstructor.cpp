#include "edof/algo/onnx_reconstructor.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <vector>

#ifdef EDOF_HAS_ONNXRUNTIME
#include <onnxruntime_cxx_api.h>
#ifdef EDOF_HAS_COREML_EP
#include <coreml_provider_factory.h>
#endif
#endif

namespace edof {

struct OnnxReconstructor::Impl {
    bool loaded = false;
    OnnxReconstructorConfig cfg{};
    std::string ep_name = "Unavailable (Build with -DEDOF_ENABLE_ONNXRUNTIME=ON)";
#ifdef EDOF_HAS_ONNXRUNTIME
    Ort::Env env{ORT_LOGGING_LEVEL_WARNING, "ChromaticEdof"};
    std::unique_ptr<Ort::Session> session;
    std::vector<std::string> input_names;
    std::vector<std::string> output_names;
#endif
};

OnnxReconstructor::OnnxReconstructor() : impl_(std::make_unique<Impl>()) {}
OnnxReconstructor::~OnnxReconstructor() = default;

bool OnnxReconstructor::isLoaded() const noexcept {
    return impl_->loaded;
}

std::string OnnxReconstructor::activeExecutionProvider() const {
    return impl_->ep_name;
}

bool OnnxReconstructor::loadModel(const OnnxReconstructorConfig& cfg, std::string* error_out) {
    impl_->cfg = cfg;
    impl_->loaded = false;

#ifdef EDOF_HAS_ONNXRUNTIME
    try {
        Ort::SessionOptions opts;
        opts.SetIntraOpNumThreads(cfg.num_intra_threads);
        opts.SetGraphOptimizationLevel(GraphOptimizationLevel::ORT_ENABLE_ALL);

        impl_->ep_name = "ONNX Runtime (CPU)";
#ifdef EDOF_HAS_COREML_EP
        if (cfg.prefer_coreml_on_macos) {
            uint32_t coreml_flags = 0; // Use ANE + GPU on Apple Silicon M4
            Ort::ThrowOnError(OrtSessionOptionsAppendExecutionProvider_CoreML(opts, coreml_flags));
            impl_->ep_name = "ONNX Runtime (CoreML ANE/GPU)";
        }
#endif

#ifdef _WIN32
        std::wstring wpath(cfg.model_path.begin(), cfg.model_path.end());
        impl_->session = std::make_unique<Ort::Session>(impl_->env, wpath.c_str(), opts);
#else
        impl_->session = std::make_unique<Ort::Session>(impl_->env, cfg.model_path.c_str(), opts);
#endif

        Ort::AllocatorWithDefaultOptions allocator;
        impl_->input_names.clear();
        impl_->output_names.clear();
        for (size_t i = 0; i < impl_->session->GetInputCount(); ++i) {
            auto name = impl_->session->GetInputNameAllocated(i, allocator);
            impl_->input_names.emplace_back(name.get());
        }
        for (size_t i = 0; i < impl_->session->GetOutputCount(); ++i) {
            auto name = impl_->session->GetOutputNameAllocated(i, allocator);
            impl_->output_names.emplace_back(name.get());
        }

        // Warm-up run with fixed [1, 7, 704, 704] tensor so CoreML compiles ANE graph upfront
        if (cfg.run_warmup_on_load && !impl_->input_names.empty() && !impl_->output_names.empty()) {
            std::array<int64_t, 4> shape = {1, kNumChannels, kDefaultRoiHeight, kDefaultRoiWidth};
            std::vector<float> dummy(static_cast<size_t>(kNumChannels * kDefaultRoiHeight * kDefaultRoiWidth), 0.0f);
            Ort::MemoryInfo mem_info = Ort::MemoryInfo::CreateCpu(OrtArenaAllocator, OrtMemTypeDefault);
            Ort::Value input_tensor = Ort::Value::CreateTensor<float>(
                mem_info, dummy.data(), dummy.size(), shape.data(), shape.size());

            std::vector<const char*> in_ptrs;
            for (const auto& s : impl_->input_names) in_ptrs.push_back(s.c_str());
            std::vector<const char*> out_ptrs;
            for (const auto& s : impl_->output_names) out_ptrs.push_back(s.c_str());

            impl_->session->Run(
                Ort::RunOptions{nullptr},
                in_ptrs.data(), &input_tensor, 1,
                out_ptrs.data(), out_ptrs.size());
        }

        impl_->loaded = true;
        return true;
    } catch (const std::exception& ex) {
        if (error_out) *error_out = std::string("ONNX Runtime load failed: ") + ex.what();
        impl_->loaded = false;
        return false;
    }
#else
    if (error_out) {
        *error_out = "ONNX Runtime support is disabled in this build. Rebuild with -DEDOF_ENABLE_ONNXRUNTIME=ON.";
    }
    return false;
#endif
}

bool OnnxReconstructor::reconstruct(
    const PreprocessedStack& input,
    const CalibrationData& /*cal*/,
    ReconstructionResult& out,
    std::string* error_out) const {
    if (!impl_->loaded) {
        if (error_out) *error_out = "ONNX model is not loaded.";
        return false;
    }

#ifdef EDOF_HAS_ONNXRUNTIME
    const auto t0 = std::chrono::steady_clock::now();
    const int w = input.width;
    const int h = input.height;
    const size_t plane_size = static_cast<size_t>(w) * static_cast<size_t>(h);

    // Pack NCHW [1, 7, H, W] float32 input tensor
    std::vector<float> tensor_data(static_cast<size_t>(kNumChannels) * plane_size);
    for (int ch = 0; ch < kNumChannels; ++ch) {
        const auto& src = impl_->cfg.use_albedo_invariant_input ? input.albedo_invariant[ch]
                                                                : input.registered[ch];
        std::copy(src.data.begin(), src.data.end(), tensor_data.begin() + static_cast<ptrdiff_t>(ch * plane_size));
    }

    try {
        std::array<int64_t, 4> shape = {1, kNumChannels, h, w};
        Ort::MemoryInfo mem_info = Ort::MemoryInfo::CreateCpu(OrtArenaAllocator, OrtMemTypeDefault);
        Ort::Value input_tensor = Ort::Value::CreateTensor<float>(
            mem_info, tensor_data.data(), tensor_data.size(), shape.data(), shape.size());

        std::vector<const char*> in_ptrs;
        for (const auto& s : impl_->input_names) in_ptrs.push_back(s.c_str());
        std::vector<const char*> out_ptrs;
        for (const auto& s : impl_->output_names) out_ptrs.push_back(s.c_str());

        auto outputs = impl_->session->Run(
            Ort::RunOptions{nullptr},
            in_ptrs.data(), &input_tensor, 1,
            out_ptrs.data(), out_ptrs.size());

        if (outputs.size() < 3) {
            if (error_out) *error_out = "Expected 3 ONNX outputs: (edof, depth_um, confidence).";
            return false;
        }

        const float* edof_ptr = outputs[0].GetTensorData<float>();
        const float* depth_ptr = outputs[1].GetTensorData<float>();
        const float* conf_ptr = outputs[2].GetTensorData<float>();

        out.mode = ReconstructorMode::OnnxNeuralNet;
        out.edof_image = ImageF32(w, h, 0.0f);
        out.depth_um = ImageF32(w, h, 0.0f);
        out.confidence = ImageF32(w, h, 0.0f);

        for (size_t i = 0; i < plane_size; ++i) {
            out.edof_image.data[i] = std::clamp(edof_ptr[i], 0.0f, 1.0f);
            out.depth_um.data[i] = std::clamp(depth_ptr[i], kMinDepthUm, kMaxDepthUm);
            out.confidence.data[i] = std::clamp(conf_ptr[i], 0.0f, 1.0f);
        }

        const auto t1 = std::chrono::steady_clock::now();
        out.reconstruct_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
        out.backend_name = impl_->ep_name;
        return true;
    } catch (const std::exception& ex) {
        if (error_out) *error_out = std::string("ONNX inference error: ") + ex.what();
        return false;
    }
#else
    (void)input;
    (void)out;
    if (error_out) *error_out = "ONNX Runtime not linked.";
    return false;
#endif
}

} // namespace edof
