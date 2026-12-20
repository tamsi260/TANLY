#include "edof/hal/acquisition_controller.hpp"

#include <chrono>
#include <thread>

namespace edof {

AcquisitionController::AcquisitionController(
    std::shared_ptr<ICamera> camera,
    std::shared_ptr<ILedController> led,
    AcquisitionConfig cfg)
    : camera_(std::move(camera)), led_(std::move(led)), cfg_(cfg) {}

bool AcquisitionController::acquireStack(
    const CalibrationData& cal,
    RawSevenChannelStack& out_stack,
    HealthCheckReport& health_report,
    double* elapsed_ms) {
    health_report = HealthCheckReport{};

    if (!camera_ || !camera_->isOpen()) {
        health_report.ok = false;
        health_report.errors.push_back("Camera is not opened.");
        return false;
    }
    if (!led_ || !led_->isConnected()) {
        health_report.ok = false;
        health_report.errors.push_back("LED controller is not connected.");
        return false;
    }

    const bool is_mock = camera_->deviceName().find("Mock") != std::string::npos;
    const auto t0 = std::chrono::steady_clock::now();

    camera_->flushBuffer();
    if (cfg_.trigger_mode == TriggerMode::HardwareSync) {
        led_->armHardwareSequence(cal.channel_exposure_ms);
    }

    RawSevenChannelStack stack;
    stack.width = cal.meta.roi_width;
    stack.height = cal.meta.roi_height;
    stack.sequence_id = ++sequence_counter_;
    stack.exposure_ms = cal.channel_exposure_ms;

    bool all_ok = true;
    for (int ch = 0; ch < kNumChannels; ++ch) {
        bool ch_ok = false;
        for (int attempt = 0; attempt <= cfg_.max_retries_per_channel; ++attempt) {
            if (!camera_->setExposureMs(cal.channel_exposure_ms[ch])) {
                continue;
            }
            if (!led_->setActiveChannel(ch, cfg_.led_drive_current_ma)) {
                continue;
            }
            if (!is_mock && cfg_.trigger_mode == TriggerMode::SoftwareHandshake && cfg_.settle_delay_us > 0) {
                std::this_thread::sleep_for(std::chrono::microseconds(cfg_.settle_delay_us));
            }

            // IMX662 Rolling Shutter Protection (TANLY V3 spec):
            // Discard transition frame(s) exposed during LED switching to prevent color crosstalk / tearing.
            if (!is_mock && cfg_.discard_rolling_shutter_frames > 0) {
                ImageU16 discarded;
                uint64_t dummy_ts = 0;
                for (int d = 0; d < cfg_.discard_rolling_shutter_frames; ++d) {
                    camera_->captureFrame(ch, discarded, dummy_ts);
                }
            }

            uint64_t ts_us = 0;
            if (camera_->captureFrame(ch, stack.frames[ch], ts_us)) {
                if (ch == 0) stack.timestamp_us = ts_us;
                ch_ok = true;
                break;
            }
        }

        if (!ch_ok) {
            all_ok = false;
            health_report.ok = false;
            health_report.errors.push_back("Failed to capture channel " + std::to_string(ch + 1));
            break;
        }

        // Online channel health check: detect dead LED or closed shutter
        double sum = 0.0;
        for (uint16_t v : stack.frames[ch].data) sum += static_cast<double>(v);
        double mean_adu = sum / static_cast<double>(std::max<size_t>(1, stack.frames[ch].size()));
        if (mean_adu < cfg_.min_valid_mean_adu) {
            health_report.warnings.push_back(
                "Channel " + std::to_string(ch + 1) + " mean intensity is abnormally low (" +
                std::to_string(mean_adu) + " ADU). Check LED driver / VREF4.");
        }
    }

    // Safety: always turn LEDs off after burst capture to prevent thermal drift
    led_->allOff();

    const auto t1 = std::chrono::steady_clock::now();
    const double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
    if (elapsed_ms) *elapsed_ms = ms;

    if (!is_mock && ms > 200.0) {
        health_report.warnings.push_back(
            "7-channel acquisition exceeded 200 ms target (" + std::to_string(ms) + " ms).");
    }

    if (!all_ok || !stack.valid()) {
        health_report.ok = false;
        return false;
    }

    out_stack = std::move(stack);
    return true;
}

} // namespace edof
