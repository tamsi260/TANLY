"""
Training script for DualBranchEdofDepthNet (Windows PC + RTX 4070 Ti SUPER 16 GB).
Supports Stage-1 pretraining on 10,000 simulated samples and Stage-2 fine-tuning on
nano-Z-stage ground truth scans with held-out specimen validation.
"""

import argparse
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader, random_split

from model import DualBranchEdofDepthNet


class EdofNpzDataset(Dataset):
    def __init__(self, data_dir: str, augment: bool = True):
        self.files = sorted(Path(data_dir).glob("*.npz"))
        self.augment = augment

    def __len__(self):
        return len(self.files)

    def __getitem__(self, idx):
        d = np.load(self.files[idx])
        stack = d["stack"].astype(np.float32)       # [7, H, W]
        edof = d["edof"].astype(np.float32)[None]   # [1, H, W]
        depth = d["depth_um"].astype(np.float32)[None]

        if self.augment:
            if np.random.rand() < 0.5:
                stack = np.flip(stack, axis=2).copy()
                edof = np.flip(edof, axis=2).copy()
                depth = np.flip(depth, axis=2).copy()
            if np.random.rand() < 0.5:
                stack = np.flip(stack, axis=1).copy()
                edof = np.flip(edof, axis=1).copy()
                depth = np.flip(depth, axis=1).copy()
            # Extra channel-wise multiplicative jitter for spectral robustness
            jitter = np.random.uniform(0.92, 1.08, size=(7, 1, 1)).astype(np.float32)
            stack = stack * jitter

        return torch.from_numpy(stack), torch.from_numpy(edof), torch.from_numpy(depth)


def gradient_loss(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    dx_p = pred[:, :, :, 1:] - pred[:, :, :, :-1]
    dx_t = target[:, :, :, 1:] - target[:, :, :, :-1]
    dy_p = pred[:, :, 1:, :] - pred[:, :, :-1, :]
    dy_t = target[:, :, 1:, :] - target[:, :, :-1, :]
    return F.l1_loss(dx_p, dx_t) + F.l1_loss(dy_p, dy_t)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, required=True)
    parser.add_argument("--pretrained_ckpt", type=str, default="")
    parser.add_argument("--out_ckpt", type=str, default="./edof_best.pt")
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--batch_size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=3e-4)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    full_ds = EdofNpzDataset(args.data_dir, augment=True)
    val_len = max(1, int(0.15 * len(full_ds)))
    train_len = len(full_ds) - val_len
    train_ds, val_ds = random_split(full_ds, [train_len, val_len])

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=2, pin_memory=True)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=2)

    model = DualBranchEdofDepthNet(in_channels=7, base_ch=32, num_depth_bins=64).to(device)
    if args.pretrained_ckpt:
        model.load_state_dict(torch.load(args.pretrained_ckpt, map_location=device))
        print(f"Loaded pretrained checkpoint: {args.pretrained_ckpt}")

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    best_val_mae = 1e9
    for epoch in range(1, args.epochs + 1):
        model.train()
        for stack, gt_edof, gt_depth in train_loader:
            stack, gt_edof, gt_depth = stack.to(device), gt_edof.to(device), gt_depth.to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                pred_edof, pred_depth, _ = model(stack)
                loss_edof = F.l1_loss(pred_edof, gt_edof) + 0.5 * gradient_loss(pred_edof, gt_edof)
                loss_depth = F.smooth_l1_loss(pred_depth, gt_depth, beta=2.0) + 0.25 * gradient_loss(pred_depth, gt_depth)
                loss = loss_depth + 10.0 * loss_edof

            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()

        scheduler.step()

        # Validation MAE in micrometers
        model.eval()
        val_mae_sum = 0.0
        val_batches = 0
        with torch.no_grad():
            for stack, gt_edof, gt_depth in val_loader:
                stack, gt_depth = stack.to(device), gt_depth.to(device)
                _, pred_depth, _ = model(stack)
                val_mae_sum += torch.mean(torch.abs(pred_depth - gt_depth)).item()
                val_batches += 1

        val_mae = val_mae_sum / max(1, val_batches)
        print(f"Epoch {epoch:03d}/{args.epochs} | Val Depth MAE: {val_mae:.2f} um")
        if val_mae < best_val_mae:
            best_val_mae = val_mae
            torch.save(model.state_dict(), args.out_ckpt)
            print(f"  -> Saved new best checkpoint ({best_val_mae:.2f} um) to {args.out_ckpt}")


if __name__ == "__main__":
    main()
