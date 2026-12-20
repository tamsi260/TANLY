#pragma once

#include "edof/core/types.hpp"

#include <cstdint>
#include <string>

namespace edof {

enum class TriggerMode {
    HardwareSync,   // Preferred: MCU <-> Camera hardware trigger/strobe loop
    SoftwareHandshake // Fallback: strict software state machine with settle delay
};

struct CameraConfig {
    int roi_x = kDefaultRoiOffsetX; // 480 (centered in 1920x1080 IMX662)
    int roi_y = kDefaultRoiOffsetY; // 60
    int roi_width = kDefaultRoiWidth;   // 960
    int roi_height = kDefaultRoiHeight; // 960
    int bit_depth = kSensorBitDepth;
    float analog_gain = 1.0f;
    // TANLY V3 final spec: G3M662M uses USB 3.0 software sequential switching + rolling-shutter first-frame discard
    TriggerMode trigger_mode = TriggerMode::SoftwareHandshake;
};

class ICamera {
public:
    virtual ~ICamera() = default;

    virtual bool open() = 0;
    virtual void close() = 0;
    virtual bool isOpen() const = 0;
    virtual std::string deviceName() const = 0;

    virtual bool configure(const CameraConfig& cfg) = 0;
    virtual bool setExposureMs(float exposure_ms) = 0;
    virtual bool flushBuffer() = 0;

    // Captures one 12-bit frame (stored in uint16_t [0, 4095])
    virtual bool captureFrame(int channel_hint, ImageU16& out_frame, uint64_t& out_timestamp_us) = 0;
};

class ILedController {
public:
    virtual ~ILedController() = default;

    virtual bool connect() = 0;
    virtual void disconnect() = 0;
    virtual bool isConnected() const = 0;

    // Select active LED channel [0..6], or -1 for all OFF
    virtual bool setActiveChannel(int channel_index, float current_ma = 350.0f) = 0;
    virtual bool allOff() = 0;

    // Configure MCU hardware trigger sequence for 7 channels
    virtual bool armHardwareSequence(const std::array<float, kNumChannels>& exposure_ms) = 0;
};

// Optional lab-only nano Z-stage (used ONLY during calibration & ground-truth capture)
class IZStage {
public:
    virtual ~IZStage() = default;
    virtual bool connect() = 0;
    virtual bool moveToUm(double z_um) = 0;
    virtual double currentPositionUm() const = 0;
};

} // namespace edof
