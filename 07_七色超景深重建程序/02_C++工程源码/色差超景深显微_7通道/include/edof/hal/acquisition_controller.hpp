#pragma once

#include "edof/core/calibration.hpp"
#include "edof/core/types.hpp"
#include "edof/hal/hardware_interfaces.hpp"

#include <memory>

namespace edof {

struct AcquisitionConfig {
    TriggerMode trigger_mode = TriggerMode::SoftwareHandshake;
    int settle_delay_us = 1000;            // LED electrical stabilization time (< 1 ms per V3 Table 7-1)
    int discard_rolling_shutter_frames = 1; // IMX662 rolling-shutter protection: drop 1 transition frame after LED switch
    float led_drive_current_ma = 280.0f;   // <= 300 mA thermal limit for 12V direct-drive PCB2
    int max_retries_per_channel = 1;
    float min_valid_mean_adu = 40.0f;      // Detect dead LED / shutter failure
    bool skip_delay_for_mock = true;
};

class AcquisitionController {
public:
    AcquisitionController(
        std::shared_ptr<ICamera> camera,
        std::shared_ptr<ILedController> led,
        AcquisitionConfig cfg = {});

    // Captures a synchronized 7-channel 12-bit stack within <= 0.2 s budget.
    // Performs buffer flush, per-channel exposure recipe, LED health self-check, and LED all-off safety.
    bool acquireStack(
        const CalibrationData& cal,
        RawSevenChannelStack& out_stack,
        HealthCheckReport& health_report,
        double* elapsed_ms = nullptr);

private:
    std::shared_ptr<ICamera> camera_;
    std::shared_ptr<ILedController> led_;
    AcquisitionConfig cfg_;
    uint64_t sequence_counter_ = 0;
};

} // namespace edof
