#include "edof/algo/measurement.hpp"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <numeric>
#include <random>

namespace edof {
namespace {

struct SamplePt {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;
};

bool solve3x3(double A[3][3], double b[3], double x[3]) {
    // Gaussian elimination with partial pivoting
    for (int col = 0; col < 3; ++col) {
        int pivot = col;
        double max_val = std::abs(A[col][col]);
        for (int row = col + 1; row < 3; ++row) {
            if (std::abs(A[row][col]) > max_val) {
                max_val = std::abs(A[row][col]);
                pivot = row;
            }
        }
        if (max_val < 1e-12) return false;
        if (pivot != col) {
            for (int k = col; k < 3; ++k) std::swap(A[col][k], A[pivot][k]);
            std::swap(b[col], b[pivot]);
        }
        for (int row = col + 1; row < 3; ++row) {
            double factor = A[row][col] / A[col][col];
            for (int k = col; k < 3; ++k) A[row][k] -= factor * A[col][k];
            b[row] -= factor * b[col];
        }
    }
    for (int row = 2; row >= 0; --row) {
        double sum = b[row];
        for (int k = row + 1; k < 3; ++k) sum -= A[row][k] * x[k];
        x[row] = sum / A[row][row];
    }
    return true;
}

bool fitPlaneFrom3Pts(const SamplePt& p0, const SamplePt& p1, const SamplePt& p2, double& a, double& b, double& c) {
    double A[3][3] = {
        {p0.x, p0.y, 1.0},
        {p1.x, p1.y, 1.0},
        {p2.x, p2.y, 1.0}
    };
    double rhs[3] = {p0.z, p1.z, p2.z};
    double sol[3] = {0.0, 0.0, 0.0};
    if (!solve3x3(A, rhs, sol)) return false;
    a = sol[0];
    b = sol[1];
    c = sol[2];
    return true;
}

bool fitPlaneLeastSquares(const std::vector<SamplePt>& pts, double& a, double& b, double& c) {
    if (pts.size() < 3) return false;
    double sxx = 0, sxy = 0, sx = 0, syy = 0, sy = 0, sn = static_cast<double>(pts.size());
    double sxz = 0, syz = 0, sz = 0;
    for (const auto& p : pts) {
        sxx += p.x * p.x;
        sxy += p.x * p.y;
        sx += p.x;
        syy += p.y * p.y;
        sy += p.y;
        sxz += p.x * p.z;
        syz += p.y * p.z;
        sz += p.z;
    }
    double A[3][3] = {
        {sxx, sxy, sx},
        {sxy, syy, sy},
        {sx,  sy,  sn}
    };
    double rhs[3] = {sxz, syz, sz};
    double sol[3] = {0.0, 0.0, 0.0};
    if (!solve3x3(A, rhs, sol)) return false;
    a = sol[0];
    b = sol[1];
    c = sol[2];
    return true;
}

void computeStats(std::vector<float>& vals, double& mean, double& median, double& stddev) {
    if (vals.empty()) {
        mean = median = stddev = 0.0;
        return;
    }
    std::sort(vals.begin(), vals.end());
    const size_t n = vals.size();
    median = (n % 2 == 1) ? vals[n / 2] : 0.5 * (vals[n / 2 - 1] + vals[n / 2]);
    double sum = std::accumulate(vals.begin(), vals.end(), 0.0);
    mean = sum / static_cast<double>(n);
    double sq = 0.0;
    for (float v : vals) {
        double d = static_cast<double>(v) - mean;
        sq += d * d;
    }
    stddev = std::sqrt(sq / static_cast<double>(n));
}

} // namespace

PlaneFitResult MeasurementEngine::fitPlaneRansac(
    const ImageF32& depth_um,
    const ImageF32& confidence,
    float min_confidence,
    float inlier_threshold_um,
    int iterations,
    const RoiRect* roi) {
    PlaneFitResult res;
    if (depth_um.empty() || confidence.empty()) return res;

    const int x0 = roi ? std::clamp(roi->x, 0, depth_um.width) : 0;
    const int y0 = roi ? std::clamp(roi->y, 0, depth_um.height) : 0;
    const int x1 = roi ? std::clamp(roi->x + roi->width, 0, depth_um.width) : depth_um.width;
    const int y1 = roi ? std::clamp(roi->y + roi->height, 0, depth_um.height) : depth_um.height;

    std::vector<SamplePt> pts;
    // Subsample every 2 px for fast deterministic RANSAC
    for (int y = y0; y < y1; y += 2) {
        for (int x = x0; x < x1; x += 2) {
            if (confidence.at(x, y) >= min_confidence) {
                pts.push_back({static_cast<double>(x), static_cast<double>(y), static_cast<double>(depth_um.at(x, y))});
            }
        }
    }
    if (pts.size() < 3) return res;

    std::mt19937 rng(12345u);
    std::uniform_int_distribution<size_t> dist(0, pts.size() - 1);

    size_t best_inliers = 0;
    double best_a = 0.0, best_b = 0.0, best_c = 0.0;

    for (int iter = 0; iter < iterations; ++iter) {
        size_t i0 = dist(rng);
        size_t i1 = dist(rng);
        size_t i2 = dist(rng);
        if (i0 == i1 || i1 == i2 || i0 == i2) continue;

        double a = 0, b = 0, c = 0;
        if (!fitPlaneFrom3Pts(pts[i0], pts[i1], pts[i2], a, b, c)) continue;

        size_t inliers = 0;
        for (const auto& p : pts) {
            double err = std::abs(p.z - (a * p.x + b * p.y + c));
            if (err <= inlier_threshold_um) ++inliers;
        }
        if (inliers > best_inliers) {
            best_inliers = inliers;
            best_a = a;
            best_b = b;
            best_c = c;
        }
    }

    // Refine plane with least-squares over all RANSAC inliers
    std::vector<SamplePt> inlier_pts;
    inlier_pts.reserve(best_inliers);
    for (const auto& p : pts) {
        if (std::abs(p.z - (best_a * p.x + best_b * p.y + best_c)) <= inlier_threshold_um) {
            inlier_pts.push_back(p);
        }
    }

    if (inlier_pts.size() >= 3) {
        fitPlaneLeastSquares(inlier_pts, best_a, best_b, best_c);
    }

    double sq_err = 0.0;
    for (const auto& p : inlier_pts) {
        double e = p.z - (best_a * p.x + best_b * p.y + best_c);
        sq_err += e * e;
    }

    res.a = best_a;
    res.b = best_b;
    res.c = best_c;
    res.inlier_ratio = static_cast<double>(inlier_pts.size()) / static_cast<double>(pts.size());
    res.rmse_um = inlier_pts.empty() ? 0.0 : std::sqrt(sq_err / static_cast<double>(inlier_pts.size()));
    return res;
}

ImageF32 MeasurementEngine::applyPlaneLeveling(const ImageF32& depth_um, const PlaneFitResult& plane) {
    ImageF32 out(depth_um.width, depth_um.height, 0.0f);
    for (int y = 0; y < depth_um.height; ++y) {
        for (int x = 0; x < depth_um.width; ++x) {
            double z_plane = plane.a * x + plane.b * y + plane.c;
            out.at(x, y) = static_cast<float>(static_cast<double>(depth_um.at(x, y)) - z_plane);
        }
    }
    return out;
}

StepHeightReport MeasurementEngine::measureStepHeight(
    const ImageF32& depth_um,
    const ImageF32& confidence,
    const RoiRect& lower_roi,
    const RoiRect& upper_roi,
    float min_confidence) {
    StepHeightReport rep;
    auto collect = [&](const RoiRect& r) {
        std::vector<float> vals;
        const int x0 = std::clamp(r.x, 0, depth_um.width);
        const int y0 = std::clamp(r.y, 0, depth_um.height);
        const int x1 = std::clamp(r.x + r.width, 0, depth_um.width);
        const int y1 = std::clamp(r.y + r.height, 0, depth_um.height);
        for (int y = y0; y < y1; ++y) {
            for (int x = x0; x < x1; ++x) {
                if (confidence.at(x, y) >= min_confidence) {
                    vals.push_back(depth_um.at(x, y));
                }
            }
        }
        return vals;
    };

    auto low_vals = collect(lower_roi);
    auto high_vals = collect(upper_roi);
    rep.valid_lower_pixels = static_cast<int>(low_vals.size());
    rep.valid_upper_pixels = static_cast<int>(high_vals.size());

    computeStats(low_vals, rep.lower_mean_um, rep.lower_median_um, rep.lower_std_um);
    computeStats(high_vals, rep.upper_mean_um, rep.upper_median_um, rep.upper_std_um);

    rep.step_height_um = rep.upper_median_um - rep.lower_median_um;
    rep.step_height_mean_um = rep.upper_mean_um - rep.lower_mean_um;
    rep.uncertainty_sigma_um = std::sqrt(rep.lower_std_um * rep.lower_std_um + rep.upper_std_um * rep.upper_std_um);
    return rep;
}

std::vector<ProfilePoint> MeasurementEngine::extractProfile(
    const ReconstructionResult& result,
    float um_per_pixel,
    int x0, int y0, int x1, int y1) {
    std::vector<ProfilePoint> profile;
    if (result.depth_um.empty()) return profile;

    const float dx = static_cast<float>(x1 - x0);
    const float dy = static_cast<float>(y1 - y0);
    const float len_px = std::sqrt(dx * dx + dy * dy);
    const int steps = std::max(1, static_cast<int>(std::ceil(len_px)));

    profile.reserve(static_cast<size_t>(steps + 1));
    for (int i = 0; i <= steps; ++i) {
        const float t = static_cast<float>(i) / static_cast<float>(steps);
        const int px = static_cast<int>(std::lround(x0 + t * dx));
        const int py = static_cast<int>(std::lround(y0 + t * dy));
        ProfilePoint pt;
        pt.distance_um = t * len_px * um_per_pixel;
        pt.depth_um = result.depth_um.atClamped(px, py);
        pt.confidence = result.confidence.atClamped(px, py);
        pt.intensity = result.edof_image.atClamped(px, py);
        profile.push_back(pt);
    }
    return profile;
}

bool MeasurementEngine::exportDepthCsv(
    const std::string& path,
    const ImageF32& depth_um,
    const ImageF32& confidence,
    float um_per_pixel) {
    std::ofstream ofs(path);
    if (!ofs) return false;
    ofs << "# Chromatic EDOF Depth Map (unit: um), um_per_pixel=" << um_per_pixel << "\n";
    ofs << "x_um,y_um,z_um,confidence\n";
    ofs << std::fixed << std::setprecision(4);
    for (int y = 0; y < depth_um.height; ++y) {
        for (int x = 0; x < depth_um.width; ++x) {
            ofs << (x * um_per_pixel) << "," << (y * um_per_pixel) << ","
                << depth_um.at(x, y) << "," << confidence.at(x, y) << "\n";
        }
    }
    return ofs.good();
}

bool MeasurementEngine::exportPointCloudPly(
    const std::string& path,
    const ReconstructionResult& result,
    float um_per_pixel,
    float min_confidence) {
    if (result.depth_um.empty()) return false;

    size_t valid_count = 0;
    for (float c : result.confidence.data) {
        if (c >= min_confidence) ++valid_count;
    }

    std::ofstream ofs(path);
    if (!ofs) return false;

    ofs << "ply\n"
        << "format ascii 1.0\n"
        << "comment Chromatic EDOF Microscope 3D Surface (coordinates in micrometers)\n"
        << "element vertex " << valid_count << "\n"
        << "property float x\n"
        << "property float y\n"
        << "property float z\n"
        << "property uchar red\n"
        << "property uchar green\n"
        << "property uchar blue\n"
        << "end_header\n";

    const bool has_rgb = !result.true_color_rgb.empty() &&
                         result.true_color_rgb.width == result.depth_um.width &&
                         result.true_color_rgb.height == result.depth_um.height;

    ofs << std::fixed << std::setprecision(3);
    for (int y = 0; y < result.depth_um.height; ++y) {
        for (int x = 0; x < result.depth_um.width; ++x) {
            if (result.confidence.at(x, y) < min_confidence) continue;
            int r = 0, g = 0, b = 0;
            if (has_rgb) {
                const auto c = result.true_color_rgb.at(x, y);
                r = c.r;
                g = c.g;
                b = c.b;
            } else {
                const int gray = std::clamp(static_cast<int>(std::lround(result.edof_image.at(x, y) * 255.0f)), 0, 255);
                r = g = b = gray;
            }
            ofs << (x * um_per_pixel) << " " << (y * um_per_pixel) << " "
                << result.depth_um.at(x, y) << " "
                << r << " " << g << " " << b << "\n";
        }
    }
    return ofs.good();
}

bool MeasurementEngine::exportEdofPgm16(const std::string& path, const ImageF32& edof) {
    if (edof.empty()) return false;
    std::ofstream ofs(path, std::ios::binary);
    if (!ofs) return false;
    ofs << "P5\n" << edof.width << " " << edof.height << "\n65535\n";
    for (float v : edof.data) {
        uint16_t u = static_cast<uint16_t>(std::clamp(std::lround(v * 65535.0f), 0L, 65535L));
        // PGM P5 16-bit uses big-endian byte order
        uint8_t hi = static_cast<uint8_t>((u >> 8) & 0xFF);
        uint8_t lo = static_cast<uint8_t>(u & 0xFF);
        ofs.put(static_cast<char>(hi));
        ofs.put(static_cast<char>(lo));
    }
    return ofs.good();
}

} // namespace edof
