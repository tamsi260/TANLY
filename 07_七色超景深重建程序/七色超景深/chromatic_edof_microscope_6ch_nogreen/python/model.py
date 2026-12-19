"""
Dual-Branch Residual U-Net for 7-Channel Chromatic EDOF & Continuous Depth Estimation.

Architecture design choices for Mac mini M4 (CoreML ANE) & <= 2-3 um accuracy:
  1. Uses strictly CoreML-native ops (Conv2d, BatchNorm2d, ReLU, Upsample bilinear, Softmax)
     so 100% of the graph executes on Apple Neural Engine without CPU fallback.
  2. Depth head predicts K=64 discrete depth bins over [-129, +70] um and computes
     continuous depth via Soft-argmax. Normalized Shannon entropy of the bin distribution
     directly yields a physically meaningful per-pixel Confidence Map.
"""

import math
import torch
import torch.nn as nn
import torch.nn.functional as F

Z_MIN_UM = -130.0
Z_MAX_UM = 69.08


class ResBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.conv1 = nn.Conv2d(in_ch, out_ch, kernel_size=3, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_ch)
        self.conv2 = nn.Conv2d(out_ch, out_ch, kernel_size=3, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_ch)
        self.skip = nn.Conv2d(in_ch, out_ch, kernel_size=1, bias=False) if in_ch != out_ch else nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = F.relu(self.bn1(self.conv1(x)), inplace=True)
        h = self.bn2(self.conv2(h))
        return F.relu(h + self.skip(x), inplace=True)


class DualBranchEdofDepthNet(nn.Module):
    def __init__(self, in_channels: int = 6, base_ch: int = 32, num_depth_bins: int = 64):
        super().__init__()
        self.num_depth_bins = num_depth_bins

        # Shared Encoder
        self.enc1 = ResBlock(in_channels, base_ch)
        self.enc2 = ResBlock(base_ch, base_ch * 2)
        self.enc3 = ResBlock(base_ch * 2, base_ch * 4)
        self.enc4 = ResBlock(base_ch * 4, base_ch * 8)
        self.pool = nn.MaxPool2d(2, 2)

        # Bottleneck
        self.bottleneck = ResBlock(base_ch * 8, base_ch * 8)

        # Shared Decoder
        self.dec4 = ResBlock(base_ch * 8 + base_ch * 8, base_ch * 4)
        self.dec3 = ResBlock(base_ch * 4 + base_ch * 4, base_ch * 2)
        self.dec2 = ResBlock(base_ch * 2 + base_ch * 2, base_ch)
        self.dec1 = ResBlock(base_ch + base_ch, base_ch)

        # Branch A: All-in-Focus (EDOF) Restoration Head
        self.edof_head = nn.Sequential(
            nn.Conv2d(base_ch, base_ch // 2, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(base_ch // 2, 1, kernel_size=1),
            nn.Sigmoid(),
        )

        # Branch B: Probabilistic Depth Distribution Head (Soft-argmax + Entropy Confidence)
        self.depth_logits_head = nn.Sequential(
            nn.Conv2d(base_ch, base_ch, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(base_ch, num_depth_bins, kernel_size=1),
        )

        z_centers = torch.linspace(Z_MIN_UM, Z_MAX_UM, num_depth_bins).view(1, num_depth_bins, 1, 1)
        self.register_buffer("z_centers", z_centers)
        self.register_buffer("inv_log_k", torch.tensor(1.0 / math.log(num_depth_bins), dtype=torch.float32))

    @staticmethod
    def _upsample(x: torch.Tensor, ref: torch.Tensor) -> torch.Tensor:
        return F.interpolate(x, size=(ref.shape[2], ref.shape[3]), mode="bilinear", align_corners=False)

    def forward(self, x: torch.Tensor):
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool(e1))
        e3 = self.enc3(self.pool(e2))
        e4 = self.enc4(self.pool(e3))

        b = self.bottleneck(self.pool(e4))

        d4 = self.dec4(torch.cat([self._upsample(b, e4), e4], dim=1))
        d3 = self.dec3(torch.cat([self._upsample(d4, e3), e3], dim=1))
        d2 = self.dec2(torch.cat([self._upsample(d3, e2), e2], dim=1))
        d1 = self.dec1(torch.cat([self._upsample(d2, e1), e1], dim=1))

        edof = self.edof_head(d1)
        logits = self.depth_logits_head(d1)
        probs = F.softmax(logits, dim=1)

        depth_um = torch.sum(probs * self.z_centers, dim=1, keepdim=True)
        entropy = -torch.sum(probs * torch.log(probs.clamp_min(1e-6)), dim=1, keepdim=True)
        confidence = torch.clamp(1.0 - entropy * self.inv_log_k, 0.0, 1.0)

        return edof, depth_um, confidence
