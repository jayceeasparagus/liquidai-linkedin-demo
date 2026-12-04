"""Persistent SL2619 NPU mapper using Synaptics' LiquidStatic runner."""

import sys
from pathlib import Path

from .mapper import SYSTEM


class TorqMapper:
    def __init__(self, model_dir: Path, torq_examples: Path):
        model_dir = model_dir.resolve()
        for filename in ("transformer.vmfb", "lm_head.vmfb", "config.json", "tokenizer.json", "token_embeddings.npy"):
            if not (model_dir / filename).is_file():
                raise FileNotFoundError(model_dir / filename)
        liquid_src = torq_examples / "LiquidAI" / "LiquidAI-LFM2.5" / "src"
        for directory in (liquid_src, torq_examples):
            if str(directory) not in sys.path:
                sys.path.insert(0, str(directory))
        from runner import LiquidStatic
        from utils.runtime import cleanup_npu_after_inference, setup_npu_for_inference

        self._cleanup = cleanup_npu_after_inference
        self._closed = False
        setup_npu_for_inference()
        try:
            self._model = LiquidStatic(
                str(model_dir / "transformer.vmfb"),
                instruct_model=True,
                sys_prompt=SYSTEM,
                max_gen_tokens=80,
                device_io=True,
                lm_head_path=str(model_dir / "lm_head.vmfb"),
                disable_prefill=True,
            )
        except BaseException:
            self.close()
            raise

    def map(self, text: str) -> str:
        return self._model.run(text).strip()

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            self._cleanup()
