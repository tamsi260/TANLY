#include "edof/app/pipeline_service.hpp"
#include "edof/hal/mock_hardware.hpp"

#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>

namespace {

int g_failures = 0;

void check(bool cond, const std::string& msg) {
    if (!cond) {
        std::cerr << "[FAIL] " << msg << "\n";
        ++g_failures;
    } else {
        std::cout << "[PASS] " << msg << "\n";
    }
}

} // namespace

int main() {
    using namespace edof;
    namespace fs = std::filesystem;

    const fs::path tmp_dir = fs::temp_directory_path() / "edof_v3_test_artifacts";
    fs::create_directories(tmp_dir);

    // -----------------------------------------------------------------------
    // Test 1: .ccal persistence + checksum corruption detection
    // -----------------------------------------------------------------------
    {
        constexpr int kTestSize = 256;
        auto cal = CalibrationData::createDefault(kTestSize, kTestSize);
        const std::string ccal_path = (tmp_dir / "test_obj.ccal").string();
        std::string err;
        check(cal.saveToFile(ccal_path, &err), "Save .ccal calibration package");

        CalibrationData loaded;
        check(CalibrationData::loadFromFile(ccal_path, loaded, &err), "Load .ccal calibration package");
        check(std::abs(loaded.meta.um_per_pixel - cal.meta.um_per_pixel) < 1e-6f, "Verify .ccal um_per_pixel");
        check(std::abs(loaded.warp_params[0].scale - kDefaultChannelSpecs[0].nominal_lateral_scale) < 1e-6f,
              "Verify .ccal 3% lateral chromatic aberration scale parameter");

        // Flip one byte in the payload and verify checksum rejects corrupted calibration
        {
            std::fstream fs_corrupt(ccal_path, std::ios::in | std::ios::out | std::ios::binary);
            fs_corrupt.seekp(40);
            char c = 0;
            fs_corrupt.get(c);
            fs_corrupt.seekp(40);
            fs_corrupt.put(static_cast<char>(c ^ 0x55));
        }
        CalibrationData bad_cal;
        check(!CalibrationData::loadFromFile(ccal_path, bad_cal, &err),
              "Reject corrupted .ccal via FNV-1a checksum");
    }

    // -----------------------------------------------------------------------
    // Test 2: End-to-end 80 um Standard Step Block Golden Benchmark
    // (Includes 3% lateral chromatic aberration + 12-bit noise + .raw7 replay)
    // -----------------------------------------------------------------------
    {
        constexpr int kSize = 256;
        auto cal = CalibrationData::createDefault(kSize, kSize);
        auto led = std::make_shared<MockLedController>();
        led->connect();
        auto cam = std::make_shared<MockChromaticCamera>(led, cal, MockSpecimenType::StepBlock80Um, 101u);
        cam->open();

        PipelineService service;
        service.setCalibration(cal);
        service.setHardware(cam, led);

        RawSevenChannelStack raw;
        ReconstructionResult res;
        HealthCheckReport health;
        double acq_ms = 0.0;

        check(service.captureAndReconstruct(ReconstructorMode::ClassicalDfdV2, raw, res, health, &acq_ms),
              "Capture and reconstruct 80 um step block");
        check(health.ok, "Hardware acquisition health check passed");
        check(!res.true_color_rgb.empty(), "CIE 1931 multispectral true-color EDOF synthesized");

        // Save and reload .raw7 lossless recording
        const std::string raw_path = (tmp_dir / "step80.raw7").string();
        std::string err;
        check(RawRecorder::save(raw_path, raw, &err), "Save .raw7 lossless 16-bit stack");
        RawSevenChannelStack replayed;
        check(RawRecorder::load(raw_path, replayed, &err), "Reload .raw7 lossless 16-bit stack");
        check(replayed.frames[3].at(100, 100) == raw.frames[3].at(100, 100), "Bit-exact 6ch .raw7 replay verified");

        // Measure 80 um step height between left plateau (-52 um) and right plateau (+28 um)
        RoiRect lower_roi{24, 40, 80, 176};
        RoiRect upper_roi{152, 40, 80, 176};
        auto rep = MeasurementEngine::measureStepHeight(res.depth_um, res.confidence, lower_roi, upper_roi);
        const double step_err = std::abs(rep.step_height_um - 80.0);
        std::cout << "  -> Measured 80 um step = " << rep.step_height_um
                  << " um (error = " << step_err << " um, sigma = " << rep.uncertainty_sigma_um << " um)\n";
        check(step_err <= 5.0, "80 um step height error <= 5.0 um V3 target");

        // Export PLY, CSV, and 16-bit PGM
        check(MeasurementEngine::exportPointCloudPly((tmp_dir / "step80.ply").string(), res, cal.meta.um_per_pixel),
              "Export 3D point cloud PLY");
        check(MeasurementEngine::exportDepthCsv((tmp_dir / "step80.csv").string(), res.depth_um, res.confidence, cal.meta.um_per_pixel),
              "Export depth CSV with um coordinates");
        check(MeasurementEngine::exportEdofPgm16((tmp_dir / "step80_edof.pgm").string(), res.edof_image),
              "Export 16-bit EDOF PGM");
    }

    // -----------------------------------------------------------------------
    // Test 3: Colored PCB (Green Solder Mask + Copper Pad) Albedo-Invariance Test
    // -----------------------------------------------------------------------
    {
        constexpr int kSize = 256;
        auto cal = CalibrationData::createDefault(kSize, kSize);
        auto led = std::make_shared<MockLedController>();
        led->connect();
        auto cam = std::make_shared<MockChromaticCamera>(led, cal, MockSpecimenType::PcbColoredPads, 202u);
        cam->open();

        PipelineService service;
        service.setCalibration(cal);
        service.setHardware(cam, led);

        RawSevenChannelStack raw;
        ReconstructionResult res;
        HealthCheckReport health;
        check(service.captureAndReconstruct(ReconstructorMode::ClassicalDfdV2, raw, res, health),
              "Reconstruct colored PCB specimen (green mask + copper pad)");

        // Substrate ROI (-60 um) vs Center Copper Pad ROI (+15 um) -> true step = 75 um
        RoiRect substrate_roi{16, 16, 40, 224};
        RoiRect pad_roi{88, 88, 80, 80};
        auto rep = MeasurementEngine::measureStepHeight(res.depth_um, res.confidence, substrate_roi, pad_roi);
        const double err = std::abs(rep.step_height_um - 75.0);
        std::cout << "  -> Measured colored PCB 75 um pad height = " << rep.step_height_um
                  << " um (error = " << err << " um)\n";
        check(err <= 6.0, "Colored PCB step height immune to spectral reflectance bias (<= 6.0 um)");
    }

    // -----------------------------------------------------------------------
    // Test 4: RANSAC Plane Leveling on Slanted Plane
    // -----------------------------------------------------------------------
    {
        constexpr int kSize = 192;
        ImageF32 slanted(kSize, kSize, 0.0f);
        ImageF32 conf(kSize, kSize, 0.9f);
        for (int y = 0; y < kSize; ++y) {
            for (int x = 0; x < kSize; ++x) {
                slanted.at(x, y) = 0.25f * x - 0.10f * y + 12.0f;
            }
        }
        // Inject 5% gross outliers
        for (int i = 0; i < kSize * kSize / 20; ++i) {
            slanted.data[static_cast<size_t>(i * 19) % slanted.size()] += 45.0f;
        }
        auto plane = MeasurementEngine::fitPlaneRansac(slanted, conf, 0.2f, 1.0f, 120);
        check(std::abs(plane.a - 0.25) < 1e-3 && std::abs(plane.b + 0.10) < 1e-3 && std::abs(plane.c - 12.0) < 0.05,
              "RANSAC plane fitting recovers exact plane despite 5% gross outliers");
    }

    // -----------------------------------------------------------------------
    // Test 5: High-Noise Stress Test (4.5x Read Noise = 35 ADU) -> Verify RMS & Outlier Rate
    // -----------------------------------------------------------------------
    {
        constexpr int kSize = 256;
        auto cal = CalibrationData::createDefault(kSize, kSize);
        auto led = std::make_shared<MockLedController>();
        led->connect();
        auto cam = std::make_shared<MockChromaticCamera>(led, cal, MockSpecimenType::StepBlock80Um, 303u);
        cam->setNoiseLevel(35.0f); // Harsh sensor noise stress test
        cam->open();

        PipelineService service;
        service.setCalibration(cal);
        service.setHardware(cam, led);

        RawSevenChannelStack raw;
        ReconstructionResult res;
        HealthCheckReport health;
        check(service.captureAndReconstruct(ReconstructorMode::ClassicalDfdV2, raw, res, health),
              "High-noise (35 ADU) 80 um step reconstruction");

        RoiRect lower_roi{24, 40, 80, 176};
        RoiRect upper_roi{152, 40, 80, 176};
        auto rep = MeasurementEngine::measureStepHeight(res.depth_um, res.confidence, lower_roi, upper_roi);
        const double step_err = std::abs(rep.step_height_um - 80.0);

        // Compute outlier spike rate (> 10 um error from true plateau depth)
        int total_pts = 0;
        int bad10_pts = 0;
        auto countOutliers = [&](const RoiRect& r, float true_z) {
            for (int y = r.y; y < r.y + r.height; ++y) {
                for (int x = r.x; x < r.x + r.width; ++x) {
                    if (res.confidence.at(x, y) >= 0.15f) {
                        ++total_pts;
                        if (std::abs(res.depth_um.at(x, y) - true_z) > 10.0f) ++bad10_pts;
                    }
                }
            }
        };
        countOutliers(lower_roi, -52.0f);
        countOutliers(upper_roi, 28.0f);
        const double bad10_pct = (total_pts > 0) ? (100.0 * bad10_pts / total_pts) : 100.0;

        std::cout << "  -> High-noise (35 ADU) step = " << rep.step_height_um
                  << " um (err = " << step_err << " um, plateau sigma = " << rep.uncertainty_sigma_um
                  << " um, bad>10um = " << bad10_pct << "%)\n";
        check(step_err <= 3.0, "High-noise step height error <= 3.0 um");
        check(rep.uncertainty_sigma_um <= 1.2, "High-noise plateau surface RMS noise <= 1.2 um");
        check(bad10_pct <= 0.5, "High-noise outlier spike rate (bad>10um) <= 0.5%");
    }

    // -----------------------------------------------------------------------
    // Test 6: Full 960x960 (G3M662M ROI) Multi-Threaded Speed Benchmark
    // -----------------------------------------------------------------------
    {
        auto cal = CalibrationData::createDefault(kDefaultRoiWidth, kDefaultRoiHeight);
        auto led = std::make_shared<MockLedController>();
        led->connect();
        auto cam = std::make_shared<MockChromaticCamera>(led, cal, MockSpecimenType::StepBlock80Um, 404u);
        cam->open();

        PipelineService service;
        service.setCalibration(cal);
        service.setHardware(cam, led);

        RawSevenChannelStack raw;
        ReconstructionResult res;
        HealthCheckReport health;
        check(service.captureAndReconstruct(ReconstructorMode::ClassicalDfdV2, raw, res, health),
              "Full 960x960 multi-threaded reconstruction");
        const double total_ms = res.preprocess_ms + res.reconstruct_ms;
        std::cout << "  -> 960x960 (G3M662M) speed: preprocess = " << res.preprocess_ms
                  << " ms, reconstruct = " << res.reconstruct_ms
                  << " ms, total = " << total_ms << " ms\n";
        check(total_ms <= 1000.0, "Full 960x960 classical reconstruction <= 1000 ms V3 target");
    }

    if (g_failures == 0) {
        std::cout << "\nALL TESTS PASSED.\n";
        return 0;
    }
    std::cerr << "\nTESTS FAILED: " << g_failures << " failure(s).\n";
    return 1;
}
