#include "edof/hal/toupcam_camera.hpp"

#include <chrono>
#include <condition_variable>
#include <mutex>

#ifdef EDOF_HAS_TOUPCAM
#include <toupcam.h>
#endif

namespace edof {

struct ToupcamCamera::Impl {
    bool opened = false;
    CameraConfig cfg{};
    float exposure_ms = 10.0f;
#ifdef EDOF_HAS_TOUPCAM
    HToupcam handle = nullptr;
    std::mutex mtx;
    std::condition_variable cv;
    bool frame_ready = false;
    ImageU16 latest_frame;
#endif
};

ToupcamCamera::ToupcamCamera() : impl_(std::make_unique<Impl>()) {}
ToupcamCamera::~ToupcamCamera() { close(); }

bool ToupcamCamera::open() {
#ifdef EDOF_HAS_TOUPCAM
    impl_->handle = Toupcam_Open(nullptr);
    if (!impl_->handle) return false;
    // Enable 12-bit RAW mode on GPM174M (IMX249)
    Toupcam_put_Option(impl_->handle, TOUPCAM_OPTION_RAW, 1);
    Toupcam_put_Option(impl_->handle, TOUPCAM_OPTION_BITDEPTH, 1);
    Toupcam_put_AutoExpoEnable(impl_->handle, 0);
    impl_->opened = true;
    return true;
#else
    return false;
#endif
}

void ToupcamCamera::close() {
#ifdef EDOF_HAS_TOUPCAM
    if (impl_->handle) {
        Toupcam_Close(impl_->handle);
        impl_->handle = nullptr;
    }
#endif
    impl_->opened = false;
}

bool ToupcamCamera::isOpen() const {
    return impl_->opened;
}

std::string ToupcamCamera::deviceName() const {
#ifdef EDOF_HAS_TOUPCAM
    return "ToupTek G3M662M (IMX662 STARVIS 2 12-bit)";
#else
    return "ToupTek G3M662M (SDK not linked)";
#endif
}

bool ToupcamCamera::configure(const CameraConfig& cfg) {
    impl_->cfg = cfg;
#ifdef EDOF_HAS_TOUPCAM
    if (!impl_->handle) return false;
    // Hardware ROI (704x704 centered on 1920x1200 sensor) for high frame rate
    if (FAILED(Toupcam_put_Roi(impl_->handle, cfg.roi_x, cfg.roi_y, cfg.roi_width, cfg.roi_height))) {
        return false;
    }
    // Trigger mode: 1 = software trigger, 2 = external hardware trigger
    const int trig = (cfg.trigger_mode == TriggerMode::HardwareSync) ? 2 : 1;
    Toupcam_put_Option(impl_->handle, TOUPCAM_OPTION_TRIGGER, trig);
    return true;
#else
    return false;
#endif
}

bool ToupcamCamera::setExposureMs(float exposure_ms) {
    impl_->exposure_ms = exposure_ms;
#ifdef EDOF_HAS_TOUPCAM
    if (!impl_->handle) return false;
    unsigned int expo_us = static_cast<unsigned int>(std::max(10.0f, exposure_ms * 1000.0f));
    return SUCCEEDED(Toupcam_put_ExpoTime(impl_->handle, expo_us));
#else
    return false;
#endif
}

bool ToupcamCamera::flushBuffer() {
#ifdef EDOF_HAS_TOUPCAM
    if (!impl_->handle) return false;
    return SUCCEEDED(Toupcam_Flush(impl_->handle));
#else
    return false;
#endif
}

bool ToupcamCamera::captureFrame(int /*channel_hint*/, ImageU16& out_frame, uint64_t& out_timestamp_us) {
#ifdef EDOF_HAS_TOUPCAM
    if (!impl_->handle) return false;
    if (impl_->cfg.trigger_mode == TriggerMode::SoftwareHandshake) {
        Toupcam_Trigger(impl_->handle, 1);
    }
    out_frame = ImageU16(impl_->cfg.roi_width, impl_->cfg.roi_height, 0);
    unsigned int w = 0, h = 0;
    if (FAILED(Toupcam_PullImageV3(impl_->handle, out_frame.data.data(), 0, 16, 0, nullptr))) {
        return false;
    }
    (void)w;
    (void)h;
    auto now = std::chrono::steady_clock::now().time_since_epoch();
    out_timestamp_us = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::microseconds>(now).count());
    return true;
#else
    (void)out_frame;
    (void)out_timestamp_us;
    return false;
#endif
}

} // namespace edof
