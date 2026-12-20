#pragma once

#include "edof/core/types.hpp"

#include <string>
#include <vector>

namespace edof {

struct PlaneFitResult {
    // Plane equation: z(x, y) = a * x + b * y + c  (x, y in pixels; z in micrometers)
    double a = 0.0;
    double b = 0.0;
    double c = 0.0;
    double inlier_ratio = 0.0;
    double rmse_um = 0.0;
};

struct RoiRect {
    int x = 0;
    int y = 0;
    int width = 0;
    int height = 0;
};

struct StepHeightReport {
    double lower_mean_um = 0.0;
    double lower_median_um = 0.0;
    double lower_std_um = 0.0;
    double upper_mean_um = 0.0;
    double upper_median_um = 0.0;
    double upper_std_um = 0.0;
    double step_height_um = 0.0;       // Median difference (robust to outliers)
    double step_height_mean_um = 0.0;  // Mean difference
    double uncertainty_sigma_um = 0.0; // Combined repeatability sigma
    int valid_lower_pixels = 0;
    int valid_upper_pixels = 0;
};

struct ProfilePoint {
    float distance_um = 0.0f;
    float depth_um = 0.0f;
    float confidence = 0.0f;
    float intensity = 0.0f;
};

class MeasurementEngine {
public:
    // RANSAC + Least-Squares plane fitting over valid high-confidence pixels (optionally restricted to ROI)
    static PlaneFitResult fitPlaneRansac(
        const ImageF32& depth_um,
        const ImageF32& confidence,
        float min_confidence = 0.25f,
        float inlier_threshold_um = 3.0f,
        int iterations = 150,
        const RoiRect* roi = nullptr);

    // Returns leveled depth map: z_leveled = z - (a*x + b*y + c)
    static ImageF32 applyPlaneLeveling(const ImageF32& depth_um, const PlaneFitResult& plane);

    // ISO 5436-1 style step height evaluation between two user/auto plateau ROIs
    static StepHeightReport measureStepHeight(
        const ImageF32& depth_um,
        const ImageF32& confidence,
        const RoiRect& lower_roi,
        const RoiRect& upper_roi,
        float min_confidence = 0.20f);

    // Extract arbitrary line cross-section profile with physical distance in micrometers
    static std::vector<ProfilePoint> extractProfile(
        const ReconstructionResult& result,
        float um_per_pixel,
        int x0, int y0, int x1, int y1);

    // Exporters with physical scale metadata
    static bool exportDepthCsv(
        const std::string& path,
        const ImageF32& depth_um,
        const ImageF32& confidence,
        float um_per_pixel);

    static bool exportPointCloudPly(
        const std::string& path,
        const ReconstructionResult& result,
        float um_per_pixel,
        float min_confidence = 0.15f);

    // Lossless 16-bit grayscale PGM export for EDOF image
    static bool exportEdofPgm16(const std::string& path, const ImageF32& edof);
};

} // namespace edof
