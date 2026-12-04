"""Assemble a SL2619 bundle from a validated split LiquidAI Torq export."""

import argparse
import shutil
from pathlib import Path

import ml_dtypes
import numpy as np


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--export-dir", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        p.error("output directory must be empty")
    a.output.mkdir(parents=True, exist_ok=True)
    for name in ("transformer.vmfb", "lm_head.vmfb"):
        shutil.copy2(a.export_dir / "compiled" / name, a.output / name)
    for name in ("config.json", "tokenizer.json"):
        shutil.copy2(a.export_dir / name, a.output / name)
    embeddings = np.load(a.export_dir / "token_embeddings.npy")
    if embeddings.dtype != np.float32:
        p.error(f"unexpected embedding source dtype: {embeddings.dtype}")
    np.save(a.output / "token_embeddings.npy", embeddings.astype(ml_dtypes.bfloat16))
    print("Staged bundle:", a.output)
    print("Embeddings:", embeddings.shape, "float32 -> bfloat16")


if __name__ == "__main__":
    main()
