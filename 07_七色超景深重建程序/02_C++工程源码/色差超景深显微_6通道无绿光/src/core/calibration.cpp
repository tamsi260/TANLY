#include "edof/core/calibration.hpp"

#include <cmath>
#include <cstring>
#include <fstream>

namespace edof {
namespace {

constexpr char kCcalMagic[8] = {'C', 'C', 'A', 'L', 'V', '3', '0', '1'};

uint64_t fnv1a64(const uint8_t* data, size_t len) {
    uint64_t h = 14695981039346656037ULL;
    for (size_t i = 0; i < len; ++i) {
        h ^= static_cast<uint64_t>(data[i]);
        h *= 1099511628211ULL;
    }
    return h;
}

template <typename T>
void writePod(std::vector<uint8_t>& buf, const T& val) {
    const auto* p = reinterpret_cast<const uint8_t*>(&val);
    buf.insert(buf.end(), p, p + sizeof(T));
}

void writeString(std::vector<uint8_t>& buf, const std::string& s) {
    uint32_t len = static_cast<uint32_t>(s.size());
    writePod(buf, len);
    buf.insert(buf.end(), s.begin(), s.end());
}

void writeFloatVec(std::vector<uint8_t>& buf, const std::vector<float>& v) {
    uint32_t len = static_cast<uint32_t>(v.size());
    writePod(buf, len);
    if (len > 0) {
        const auto* p = reinterpret_cast<const uint8_t*>(v.data());
        buf.insert(buf.end(), p, p + sizeof(float) * len);
    }
}

class ByteReader {
public:
    ByteReader(const uint8_t* data, size_t size) : data_(data), size_(size) {}

    template <typename T>
    bool readPod(T& out) {
        if (pos_ + sizeof(T) > size_) return false;
        std::memcpy(&out, data_ + pos_, sizeof(T));
        pos_ += sizeof(T);
        return true;
    }

    bool readString(std::string& out) {
        uint32_t len = 0;
        if (!readPod(len) || pos_ + len > size_) return false;
        out.assign(reinterpret_cast<const char*>(data_ + pos_), len);
        pos_ += len;
        return true;
    }

    bool readFloatVec(std::vector<float>& out) {
        uint32_t len = 0;
        if (!readPod(len)) return false;
        size_t bytes = static_cast<size_t>(len) * sizeof(float);
        if (pos_ + bytes > size_) return false;
        out.resize(len);
        if (len > 0) {
            std::memcpy(out.data(), data_ + pos_, bytes);
            pos_ += bytes;
        }
        return true;
    }

private:
    const uint8_t* data_;
    size_t size_;
    size_t pos_ = 0;
};

} // namespace

CalibrationData CalibrationData::createDefault(int width, int height) {
    CalibrationData cal;
    cal.meta.roi_width = width;
    cal.meta.roi_height = height;
    cal.meta.um_per_pixel = kNominalUmPerPixel;

    // Typical exposure recipe for 6 active channels (CH1, CH2, CH3, CH5, CH6, CH7; green CH4 disabled)
    const std::array<float, kNumChannels> default_exp = {
        11.0f, 10.0f, 9.5f, 8.0f, 9.5f, 12.0f
    };

    for (int ch = 0; ch < kNumChannels; ++ch) {
        cal.channel_z_um[ch] = kDefaultChannelSpecs[ch].z_center_um;
        cal.channel_exposure_ms[ch] = default_exp[ch];
        cal.warp_params[ch].scale = kDefaultChannelSpecs[ch].nominal_lateral_scale;
        cal.warp_params[ch].shift_x = 0.0f;
        cal.warp_params[ch].shift_y = 0.0f;
        // Small realistic differential radial distortion across wavelengths (ref = CH5 at index 3)
        cal.warp_params[ch].k1 = (ch - 3) * 1.2e-8f;
        cal.warp_params[ch].k2 = 0.0f;
    }

    cal.dark_frame = ImageF32(width, height, 32.0f); // ~32 ADU dark pedestal in 12-bit

    const float cx = 0.5f * static_cast<float>(width - 1);
    const float cy = 0.5f * static_cast<float>(height - 1);
    const float max_r2 = cx * cx + cy * cy + 1e-6f;

    for (int ch = 0; ch < kNumChannels; ++ch) {
        cal.flat_gain[ch] = ImageF32(width, height, 1.0f);
        // Model slight optical vignetting (~8% at corners) compensated by flat_gain
        for (int y = 0; y < height; ++y) {
            float dy = static_cast<float>(y) - cy;
            for (int x = 0; x < width; ++x) {
                float dx = static_cast<float>(x) - cx;
                float r2_norm = (dx * dx + dy * dy) / max_r2;
                float vignetting = 1.0f - 0.08f * r2_norm;
                cal.flat_gain[ch].at(x, y) = 1.0f / vignetting;
            }
        }
    }

    // Build synthetic 1D focus response curves S_i(z) sampled every 1 um over [-140, +80]
    cal.z_grid_um.clear();
    for (int z = -140; z <= 80; ++z) {
        cal.z_grid_um.push_back(static_cast<float>(z));
    }
    for (int ch = 0; ch < kNumChannels; ++ch) {
        cal.focus_response_curves[ch].resize(cal.z_grid_um.size());
        float zc = cal.channel_z_um[ch];
        constexpr float sigma_um = 15.5f; // Matches ~28 um broadband focal span
        for (size_t i = 0; i < cal.z_grid_um.size(); ++i) {
            float dz = cal.z_grid_um[i] - zc;
            cal.focus_response_curves[ch][i] = std::exp(-0.5f * (dz * dz) / (sigma_um * sigma_um));
        }
    }

    cal.buildWarpLuts();
    return cal;
}

void CalibrationData::buildWarpLuts() {
    const int w = meta.roi_width;
    const int h = meta.roi_height;
    const float cx = 0.5f * static_cast<float>(w - 1);
    const float cy = 0.5f * static_cast<float>(h - 1);

    for (int ch = 0; ch < kNumChannels; ++ch) {
        warp_lut_x[ch] = ImageF32(w, h, 0.0f);
        warp_lut_y[ch] = ImageF32(w, h, 0.0f);
        const auto& p = warp_params[ch];

        for (int y = 0; y < h; ++y) {
            const float dy = static_cast<float>(y) - cy;
            for (int x = 0; x < w; ++x) {
                const float dx = static_cast<float>(x) - cx;
                const float r2 = dx * dx + dy * dy;
                const float radial = p.scale * (1.0f + p.k1 * r2 + p.k2 * r2 * r2);
                warp_lut_x[ch].at(x, y) = cx + dx * radial + p.shift_x;
                warp_lut_y[ch].at(x, y) = cy + dy * radial + p.shift_y;
            }
        }
    }
}

bool CalibrationData::isValid() const noexcept {
    if (meta.roi_width <= 0 || meta.roi_height <= 0 || meta.um_per_pixel <= 0.0f) return false;
    if (dark_frame.width != meta.roi_width || dark_frame.height != meta.roi_height) return false;
    for (int ch = 0; ch < kNumChannels; ++ch) {
        if (flat_gain[ch].width != meta.roi_width || flat_gain[ch].height != meta.roi_height) return false;
        if (warp_lut_x[ch].width != meta.roi_width || warp_lut_y[ch].height != meta.roi_height) return false;
    }
    return true;
}

bool CalibrationData::saveToFile(const std::string& path, std::string* error_out) const {
    if (!isValid()) {
        if (error_out) *error_out = "CalibrationData is incomplete or invalid.";
        return false;
    }

    std::vector<uint8_t> payload;
    payload.reserve(static_cast<size_t>(meta.roi_width) * static_cast<size_t>(meta.roi_height) * 4 * (kNumChannels + 2));

    writePod(payload, meta.format_version);
    writeString(payload, meta.calibration_date);
    writeString(payload, meta.objective_serial);
    writeString(payload, meta.camera_serial);
    writePod(payload, meta.um_per_pixel);
    writePod(payload, meta.temperature_c);
    writePod(payload, meta.roi_width);
    writePod(payload, meta.roi_height);
    writePod(payload, meta.roi_offset_x);
    writePod(payload, meta.roi_offset_y);

    for (int ch = 0; ch < kNumChannels; ++ch) {
        writePod(payload, channel_z_um[ch]);
        writePod(payload, channel_exposure_ms[ch]);
        writePod(payload, warp_params[ch]);
    }

    writeFloatVec(payload, dark_frame.data);
    for (int ch = 0; ch < kNumChannels; ++ch) {
        writeFloatVec(payload, flat_gain[ch].data);
    }

    writeFloatVec(payload, z_grid_um);
    for (int ch = 0; ch < kNumChannels; ++ch) {
        writeFloatVec(payload, focus_response_curves[ch]);
    }

    const uint64_t checksum = fnv1a64(payload.data(), payload.size());
    const uint64_t payload_size = payload.size();

    std::ofstream ofs(path, std::ios::binary);
    if (!ofs) {
        if (error_out) *error_out = "Failed to open .ccal file for writing: " + path;
        return false;
    }

    ofs.write(kCcalMagic, sizeof(kCcalMagic));
    ofs.write(reinterpret_cast<const char*>(&payload_size), sizeof(payload_size));
    ofs.write(reinterpret_cast<const char*>(&checksum), sizeof(checksum));
    ofs.write(reinterpret_cast<const char*>(payload.data()), static_cast<std::streamsize>(payload.size()));

    if (!ofs.good()) {
        if (error_out) *error_out = "I/O error while writing .ccal file: " + path;
        return false;
    }
    return true;
}

bool CalibrationData::loadFromFile(const std::string& path, CalibrationData& out, std::string* error_out) {
    std::ifstream ifs(path, std::ios::binary);
    if (!ifs) {
        if (error_out) *error_out = "Failed to open .ccal file: " + path;
        return false;
    }

    char magic[8]{};
    uint64_t payload_size = 0;
    uint64_t expected_checksum = 0;
    ifs.read(magic, sizeof(magic));
    ifs.read(reinterpret_cast<char*>(&payload_size), sizeof(payload_size));
    ifs.read(reinterpret_cast<char*>(&expected_checksum), sizeof(expected_checksum));

    if (!ifs.good() || std::memcmp(magic, kCcalMagic, sizeof(kCcalMagic)) != 0) {
        if (error_out) *error_out = "Invalid .ccal file header or unsupported version.";
        return false;
    }

    std::vector<uint8_t> payload(static_cast<size_t>(payload_size));
    ifs.read(reinterpret_cast<char*>(payload.data()), static_cast<std::streamsize>(payload_size));
    if (!ifs.good()) {
        if (error_out) *error_out = "Truncated .ccal file payload.";
        return false;
    }

    const uint64_t actual_checksum = fnv1a64(payload.data(), payload.size());
    if (actual_checksum != expected_checksum) {
        if (error_out) *error_out = "Calibration file checksum mismatch (file corrupted).";
        return false;
    }

    CalibrationData cal;
    ByteReader reader(payload.data(), payload.size());
    bool ok = true;
    ok &= reader.readPod(cal.meta.format_version);
    ok &= reader.readString(cal.meta.calibration_date);
    ok &= reader.readString(cal.meta.objective_serial);
    ok &= reader.readString(cal.meta.camera_serial);
    ok &= reader.readPod(cal.meta.um_per_pixel);
    ok &= reader.readPod(cal.meta.temperature_c);
    ok &= reader.readPod(cal.meta.roi_width);
    ok &= reader.readPod(cal.meta.roi_height);
    ok &= reader.readPod(cal.meta.roi_offset_x);
    ok &= reader.readPod(cal.meta.roi_offset_y);

    for (int ch = 0; ch < kNumChannels; ++ch) {
        ok &= reader.readPod(cal.channel_z_um[ch]);
        ok &= reader.readPod(cal.channel_exposure_ms[ch]);
        ok &= reader.readPod(cal.warp_params[ch]);
    }

    cal.dark_frame.width = cal.meta.roi_width;
    cal.dark_frame.height = cal.meta.roi_height;
    ok &= reader.readFloatVec(cal.dark_frame.data);

    for (int ch = 0; ch < kNumChannels; ++ch) {
        cal.flat_gain[ch].width = cal.meta.roi_width;
        cal.flat_gain[ch].height = cal.meta.roi_height;
        ok &= reader.readFloatVec(cal.flat_gain[ch].data);
    }

    ok &= reader.readFloatVec(cal.z_grid_um);
    for (int ch = 0; ch < kNumChannels; ++ch) {
        ok &= reader.readFloatVec(cal.focus_response_curves[ch]);
    }

    if (!ok) {
        if (error_out) *error_out = "Failed to deserialize .ccal payload.";
        return false;
    }

    cal.buildWarpLuts();
    if (!cal.isValid()) {
        if (error_out) *error_out = "Loaded .ccal failed structural validation.";
        return false;
    }

    out = std::move(cal);
    return true;
}

} // namespace edof
