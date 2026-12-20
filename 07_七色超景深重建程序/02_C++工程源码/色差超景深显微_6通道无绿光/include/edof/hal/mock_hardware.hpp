#pragma once

#include "edof/core/calibration.hpp"
#include "edof/hal/hardware_interfaces.hpp"

#include <memory>
#include <string>

namespace edof {

enum class MockSpecimenType {
    StepBlock80Um,    // Standard 80 um gauge block step with fine surface texture (-40 um vs +40 um)
    SlantedPlane,     // Linearly tilted textured surface spanning -100 um to +50 um
    PcbColoredPads    // Multi-height PCB with green solder mask & copper pads (tests albedo invariance!)
};

struct MockSceneGroundTruth {
    ImageF32 true_depth_um;
    ImageF32 true_albedo_gray;
    float expected_step_height_um = 80.0f;
};

class MockLedController : public ILedController {
public:
    bool connect() override;
    void disconnect() override;
    bool isConnected() const override { return connected_; }

    bool setActiveChannel(int channel_index, float current_ma = 350.0f) override;
    bool allOff() override;
    bool armHardwareSequence(const std::array<float, kNumChannels>& exposure_ms) override;

    int activeChannel() const noexcept { return active_channel_; }

private:
    bool connected_ = false;
    int active_channel_ = -1;
};

// High-fidelity physics simulator of the 19.6x chromatic dispersion objective + GPM174M sensor:
// - Generates textured 3D specimens with spatially varying spectral reflectance (albedo)
// - Applies per-channel defocus PSF blur based on |z_true - z_channel|
// - Applies 3% lateral chromatic aberration warp (inverse of calibration warp)
// - Adds 12-bit dark offset, flat-field vignetting, and Poisson-like shot/read noise
class MockChromaticCamera : public ICamera {
public:
    explicit MockChromaticCamera(
        std::shared_ptr<MockLedController> led_controller,
        const CalibrationData& cal,
        MockSpecimenType specimen = MockSpecimenType::StepBlock80Um,
        uint32_t seed = 42u);

    bool open() override;
    void close() override;
    bool isOpen() const override { return opened_; }
    std::string deviceName() const override { return "Mock-G3M662M (IMX662 Physics Sim)"; }

    bool configure(const CameraConfig& cfg) override;
    bool setExposureMs(float exposure_ms) override;
    bool flushBuffer() override;
    bool captureFrame(int channel_hint, ImageU16& out_frame, uint64_t& out_timestamp_us) override;

    void setSpecimen(MockSpecimenType specimen, uint32_t seed = 42u);
    void setNoiseLevel(float read_noise_adu) { read_noise_adu_ = read_noise_adu; }
    const MockSceneGroundTruth& groundTruth() const noexcept { return gt_; }

private:
    void buildScene();

    std::shared_ptr<MockLedController> led_;
    CalibrationData cal_;
    CameraConfig cfg_{};
    MockSpecimenType specimen_;
    uint32_t seed_ = 42u;
    bool opened_ = false;
    float exposure_ms_ = 10.0f;
    float read_noise_adu_ = 8.0f;

    MockSceneGroundTruth gt_;
    // Spectral reflectance per channel (models colored specimens like green PCB / copper)
    std::array<ImageF32, kNumChannels> spectral_albedo_;
};

} // namespace edof
