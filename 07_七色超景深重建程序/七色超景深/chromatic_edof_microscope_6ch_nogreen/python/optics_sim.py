"""
Physics-based 7-channel chromatic aberration EDOF forward simulator.
Follows V3 optical design:
  - 19.6x / NA 0.44 dispersion objective, 450-650 nm, 199 um axial focal shift
  - 7 broadband channels (~28 um focal span per channel)
  - Strong random spectral reflectance (Albedo Augmentation) to prevent color->depth leakage
  - Realistic 12-bit Poisson shot noise + Gaussian read noise + sub-pixel registration jitter
"""

import argparse
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, shift


# 6 active channels (hardware CH4 / 524 nm green disabled)
CHANNEL_Z_UM = np.array([-114.5, -86.0, -57.5, -1.0, 27.5, 56.0], dtype=np.float32)
Z_MIN_UM = -130.0
Z_MAX_UM = 69.08


def generate_synthetic_surface(size: int, rng: np.random.Generator):
    """Generates diverse 3D micro-topographies: steps, domes, tilted planes, PCB pads."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    mode = int(rng.integers(0, 4))

    if mode == 0:
        # Step block with random orientation and height (20-120 um)
        angle = rng.uniform(0, np.pi)
        proj = (xx - 0.5) * np.cos(angle) + (yy - 0.5) * np.sin(angle)
        z_low = rng.uniform(-110.0, -10.0)
        z_high = np.clip(z_low + rng.uniform(20.0, 110.0), Z_MIN_UM + 5.0, Z_MAX_UM - 5.0)
        depth = np.where(proj < rng.uniform(-0.15, 0.15), z_low, z_high)
    elif mode == 1:
        # Tilted plane
        z0 = rng.uniform(-90.0, 20.0)
        gx = rng.uniform(-100.0, 100.0)
        gy = rng.uniform(-100.0, 100.0)
        depth = np.clip(z0 + gx * (xx - 0.5) + gy * (yy - 0.5), Z_MIN_UM + 5.0, Z_MAX_UM - 5.0)
    elif mode == 2:
        # PCB-like rectangular pads on substrate
        z_sub = rng.uniform(-100.0, -20.0)
        depth = np.full((size, size), z_sub, dtype=np.float32)
        for _ in range(rng.integers(1, 4)):
            x0, y0 = rng.uniform(0.1, 0.6, size=2)
            w, h = rng.uniform(0.15, 0.35, size=2)
            z_pad = np.clip(z_sub + rng.uniform(25.0, 95.0), Z_MIN_UM + 5.0, Z_MAX_UM - 5.0)
            mask = (xx >= x0) & (xx <= x0 + w) & (yy >= y0) & (yy <= y0 + h)
            depth[mask] = z_pad
    else:
        # Smooth multi-frequency wavy surface
        raw = rng.normal(0.0, 1.0, size=(size, size)).astype(np.float32)
        smooth = gaussian_filter(raw, sigma=size * 0.12)
        smooth = (smooth - smooth.min()) / (smooth.max() - smooth.min() + 1e-6)
        depth = Z_MIN_UM + 10.0 + smooth * (Z_MAX_UM - Z_MIN_UM - 20.0)

    # Rich multi-scale surface texture (simulating metal grain, silicon, matte PCB)
    tex = (
        0.55
        + 0.22 * gaussian_filter(rng.normal(0.0, 1.0, (size, size)).astype(np.float32), sigma=1.1)
        + 0.15 * gaussian_filter(rng.normal(0.0, 1.0, (size, size)).astype(np.float32), sigma=3.0)
        + 0.08 * rng.normal(0.0, 1.0, (size, size)).astype(np.float32)
    )
    albedo_gray = np.clip(tex, 0.08, 0.95).astype(np.float32)
    return depth.astype(np.float32), albedo_gray


def simulate_seven_channel_stack(depth_um: np.ndarray, albedo_gray: np.ndarray, rng: np.random.Generator):
    """
    Forward optical model with broadband defocus blur, channel-wise random spectral albedo,
    sub-pixel registration jitter (+/- 0.2 px), and 12-bit sensor noise.
    """
    h, w = depth_um.shape
    sigmas = np.array([0.0, 0.7, 1.4, 2.2, 3.2, 4.4, 5.8, 7.5], dtype=np.float32)
    num_ch = len(CHANNEL_Z_UM)
    stack = np.zeros((num_ch, h, w), dtype=np.float32)

    # Random smooth spectral reflectance curve per sample (simulates colored specimens)
    spectral_gain = rng.uniform(0.35, 1.15, size=num_ch).astype(np.float32)

    for ch in range(num_ch):
        ch_albedo = np.clip(albedo_gray * spectral_gain[ch], 0.02, 1.0)
        blur_levels = [ch_albedo if s == 0.0 else gaussian_filter(ch_albedo, sigma=float(s)) for s in sigmas]
        blur_levels = np.stack(blur_levels, axis=0)

        dz = np.abs(depth_um - CHANNEL_Z_UM[ch])
        sigma_map = np.clip(0.065 * dz, 0.0, sigmas[-1] - 1e-4)

        idx0 = np.searchsorted(sigmas, sigma_map, side="right") - 1
        idx0 = np.clip(idx0, 0, len(sigmas) - 2)
        idx1 = idx0 + 1
        t = (sigma_map - sigmas[idx0]) / np.maximum(1e-4, sigmas[idx1] - sigmas[idx0])

        yy, xx = np.indices((h, w))
        img = (1.0 - t) * blur_levels[idx0, yy, xx] + t * blur_levels[idx1, yy, xx]

        # Simulate residual sub-pixel chromatic registration error (+/- 0.2 px)
        jx, jy = rng.uniform(-0.2, 0.2, size=2)
        img = shift(img, shift=(jy, jx), order=1, mode="nearest")

        # 12-bit shot + read noise
        photons = np.clip(img * 3200.0, 1.0, 4095.0)
        noisy = rng.poisson(photons).astype(np.float32) + rng.normal(0.0, 6.0, size=(h, w)).astype(np.float32)
        img_norm = np.clip(noisy / 4095.0, 0.0, 1.0)

        # Albedo-invariant local contrast normalization (matches C++ Preprocessor)
        local_mean = gaussian_filter(img_norm, sigma=8.0)
        stack[ch] = img_norm / (local_mean + 0.02)

    return stack


def main():
    parser = argparse.ArgumentParser(description="Generate physics-simulated 7-channel EDOF dataset.")
    parser.add_argument("--out_dir", type=str, default="./sim_data")
    parser.add_argument("--num_samples", type=int, default=100)
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    for i in range(args.num_samples):
        depth, edof = generate_synthetic_surface(args.size, rng)
        stack = simulate_seven_channel_stack(depth, edof, rng)
        np.savez_compressed(out_dir / f"sample_{i:05d}.npz", stack=stack, edof=edof, depth_um=depth)

    print(f"Generated {args.num_samples} simulated 7-channel samples in {out_dir}")


if __name__ == "__main__":
    main()
