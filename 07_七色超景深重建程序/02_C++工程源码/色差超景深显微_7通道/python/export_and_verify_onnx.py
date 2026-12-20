"""
Exports DualBranchEdofDepthNet to a fixed-shape [1, 7, 704, 704] ONNX model
optimized for Apple Silicon Mac mini M4 (CoreML EP) and verifies numerical parity
between PyTorch FP32 and ONNX Runtime (< 0.2 um depth drift).
"""

import argparse
import numpy as np
import onnx
import onnxruntime as ort
import torch

from model import DualBranchEdofDepthNet


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ckpt", type=str, default="", help="Optional trained .pt weights")
    parser.add_argument("--out_onnx", type=str, default="./edof_depth_net.onnx")
    parser.add_argument("--roi_size", type=int, default=960)
    args = parser.parse_args()

    model = DualBranchEdofDepthNet(in_channels=7, base_ch=32, num_depth_bins=64)
    if args.ckpt:
        model.load_state_dict(torch.load(args.ckpt, map_location="cpu"))
    model.eval()

    # Fixed static shape [1, 7, 704, 704] avoids CoreML dynamic-shape CPU fallback
    dummy = torch.randn(1, 7, args.roi_size, args.roi_size, dtype=torch.float32)

    torch.onnx.export(
        model,
        dummy,
        args.out_onnx,
        export_params=True,
        opset_version=17,
        do_constant_folding=True,
        input_names=["input_7ch"],
        output_names=["edof_image", "depth_um", "confidence"],
    )

    onnx_model = onnx.load(args.out_onnx)
    onnx.checker.check_model(onnx_model)
    print(f"ONNX graph check passed: {args.out_onnx}")

    # Numerical parity verification: PyTorch FP32 vs ONNX Runtime
    with torch.no_grad():
        pt_edof, pt_depth, pt_conf = [t.numpy() for t in model(dummy)]

    providers = ["CoreMLExecutionProvider", "CPUExecutionProvider"]
    avail = [p for p in providers if p in ort.get_available_providers()]
    sess = ort.InferenceSession(args.out_onnx, providers=avail)
    ort_edof, ort_depth, ort_conf = sess.run(None, {"input_7ch": dummy.numpy()})

    max_depth_diff = float(np.max(np.abs(pt_depth - ort_depth)))
    max_edof_diff = float(np.max(np.abs(pt_edof - ort_edof)))
    max_conf_diff = float(np.max(np.abs(pt_conf - ort_conf)))

    print(f"Active ORT providers: {sess.get_providers()}")
    print(f"Max diff -> depth: {max_depth_diff:.5f} um | edof: {max_edof_diff:.6f} | conf: {max_conf_diff:.6f}")

    assert max_depth_diff < 0.2, f"Depth numerical drift too large: {max_depth_diff} um!"
    print("Numerical parity verification PASSED (< 0.2 um).")


if __name__ == "__main__":
    main()
