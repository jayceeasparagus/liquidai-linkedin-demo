"""Merge the v3 Go2 LoRA adapter into its pinned LiquidAI base checkpoint."""

import argparse
import json
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = "LiquidAI/LFM2.5-350M"
REVISION = "9921cd4d82c0e3986887aa4b376f9446729ef8a3"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("output directory must be empty")
    config = json.loads((args.adapter / "adapter_config.json").read_text())
    if config.get("base_model_name_or_path") != BASE:
        parser.error("adapter was trained against another base model")
    base = AutoModelForCausalLM.from_pretrained(
        BASE, revision=REVISION, dtype=torch.float32, trust_remote_code=False
    )
    tuned = PeftModel.from_pretrained(base, str(args.adapter), is_trainable=False)
    merged = tuned.merge_and_unload().eval()
    args.output.mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(args.output, safe_serialization=True)
    tokenizer = AutoTokenizer.from_pretrained(BASE, revision=REVISION, trust_remote_code=False)
    tokenizer.save_pretrained(args.output)
    (args.output / "build_manifest.json").write_text(
        json.dumps({"base": BASE, "base_revision": REVISION, "adapter": str(args.adapter)}, indent=2)
    )
    print("Merged checkpoint:", args.output, flush=True)


if __name__ == "__main__":
    main()
