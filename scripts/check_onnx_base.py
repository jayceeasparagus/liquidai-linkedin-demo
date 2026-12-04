"""Measure source ONNX weight parity against the pinned HF base model."""

import argparse
from pathlib import Path

import numpy as np
import onnx
from onnx import numpy_helper
from safetensors import safe_open

from inspect_onnx_weights import checkpoint_name


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--onnx", type=Path, required=True)
    p.add_argument("--checkpoint", type=Path, required=True)
    args = p.parse_args()
    graph = onnx.load(args.onnx, load_external_data=True)
    tensors = {}
    for shard in args.checkpoint.glob("*.safetensors"):
        with safe_open(shard, framework="np") as file:
            for name in file.keys():
                tensors[name] = file.get_tensor(name)
    missing = []
    differences = []
    orientations = {}
    for init in graph.graph.initializer:
        name = checkpoint_name(init.name)
        if name not in tensors:
            if not init.name.startswith("/model/constants/") and init.name not in ("cos_cache", "sin_cache"):
                missing.append(init.name)
            continue
        source = numpy_helper.to_array(init)
        original = tensors[name]
        choices = [("direct", original)]
        if original.ndim == 2:
            choices.append(("transposed", original.T))
        candidates = [(label, arr) for label, arr in choices if arr.shape == source.shape]
        if not candidates:
            missing.append(f"shape: {init.name} {source.shape} vs {original.shape}")
            continue
        label, arr = min(candidates, key=lambda pair: float(np.max(np.abs(source - pair[1]))))
        delta = float(np.max(np.abs(source - arr)))
        orientations[init.name] = label
        if delta > 1e-5:
            differences.append((init.name, label, delta))
    print("Mapped:", len(orientations), "Missing:", len(missing), "Differences:", len(differences), flush=True)
    print("Orientation counts:", {x: list(orientations.values()).count(x) for x in set(orientations.values())})
    for item in missing[:20]:
        print("MISSING", item)
    for item in differences[:20]:
        print("DIFFERENCE", *item)


if __name__ == "__main__":
    main()
