"""Replace a verified LiquidAI source ONNX graph's weights with merged LoRA weights."""

import argparse
from pathlib import Path

import numpy as np
import onnx
from onnx import numpy_helper
from safetensors import safe_open

from inspect_onnx_weights import checkpoint_name


def load_weights(directory):
    weights = {}
    for shard in directory.glob("*.safetensors"):
        with safe_open(shard, framework="np") as file:
            for name in file.keys():
                weights[name] = file.get_tensor(name)
    return weights


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--onnx", type=Path, required=True)
    p.add_argument("--base", type=Path, required=True)
    p.add_argument("--merged", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error("output model already exists")
    model = onnx.load(args.onnx, load_external_data=True)
    base = load_weights(args.base)
    tuned = load_weights(args.merged)
    if set(base) != set(tuned):
        p.error("base and tuned checkpoints have different weight names")
    updated = set()
    for index, init in enumerate(model.graph.initializer):
        name = checkpoint_name(init.name)
        if name not in base:
            if not init.name.startswith("/model/constants/") and init.name not in ("cos_cache", "sin_cache"):
                p.error(f"unmapped ONNX initializer: {init.name}")
            continue
        old = numpy_helper.to_array(init)
        choices = [(base[name], tuned[name])]
        if old.ndim == 2:
            choices.append((base[name].T, tuned[name].T))
        matches = [(b, t) for b, t in choices if b.shape == old.shape and np.array_equal(b, old)]
        if len(matches) != 1:
            p.error(f"ONNX base parity or orientation failed: {init.name}; matches={len(matches)}")
        new = numpy_helper.from_array(np.ascontiguousarray(matches[0][1]), name=init.name)
        model.graph.initializer[index].CopyFrom(new)
        updated.add(name)
    if updated != set(tuned):
        p.error(f"some tuned weights were unused: {sorted(set(tuned) - updated)}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    onnx.save_model(
        model,
        args.output,
        save_as_external_data=True,
        all_tensors_to_one_file=True,
        location=args.output.name + "_data",
        size_threshold=1024,
    )
    # The upstream source graph contains custom ONNX ops. Synaptics' exporter
    # replaces them; ONNX's standard checker cannot register those source ops.
    saved = onnx.load(args.output, load_external_data=False)
    if len(saved.graph.initializer) != len(model.graph.initializer):
        p.error("saved graph lost initializers")
    print(f"Saved {len(updated)} tuned weights to {args.output}", flush=True)


if __name__ == "__main__":
    main()
