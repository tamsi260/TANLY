#pragma once

#include "edof/hal/hardware_interfaces.hpp"

#include <memory>

namespace edof {

// Production camera driver wrapper for ToupTek GPM174M (IMX249, 1920x1200, 12-bit Global Shutter).
// Compiles cleanly with or without EDOF_HAS_TOUPCAM defined.
class ToupcamCamera : public ICamera {
public:
    ToupcamCamera();
    ~ToupcamCamera() override;

    bool open() override;
    void close() override;
    bool isOpen() const override;
    std::string deviceName() const override;

    bool configure(const CameraConfig& cfg) override;
    bool setExposureMs(float exposure_ms) override;
    bool flushBuffer() override;
    bool captureFrame(int channel_hint, ImageU16& out_frame, uint64_t& out_timestamp_us) override;

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};

} // namespace edof
