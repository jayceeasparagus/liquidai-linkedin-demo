# LiquidAI Go2 command demo

Typed prompt → tuned LiquidAI → validated JSON plan → Go2 TCP receiver.

The command schema and semantics are in `schemas/command_plan.schema.json`. The first phase only runs inference and prints a validated plan. Physical execution is disabled by default.

## Current model

The fine-tuned artifact is a PEFT LoRA adapter for `LiquidAI/LFM2.5-350M` (v3 grouped pilot). The stock Synaptics VMFB does not contain this adapter. The adapter is merged with base revision `9921cd4d82c0e3986887aa4b376f9446729ef8a3`; `scripts/make_tuned_onnx.py` swaps all 148 verified weights into LiquidAI's public source ONNX model. Synaptics' [Liquid Torq exporter](https://github.com/synaptics-torq/torq-tools/tree/main/src/torq/models/liquid) rewrites custom ops and produces a static transformer and LM head. Both are compiled with Torq 2.3.0. `scripts/stage_torq_bundle.py` stages the BF16 embedding table that the compiled runner expects.

The source ONNX and pinned base weights matched exactly before replacement. Synaptics' exporter validated the tuned static ONNX against the tuned source ONNX for three iterations. The board's current `LiquidStatic` runner requires full-size KV-cache outputs, so export with `--no-read-only-kv-cache`. The initial read-only-cache VMFB loaded but failed on the second warm-up step with a cache shape mismatch. The corrected VMFB ran on the SL2619 NPU: `stand up`, `walk forward 2 meters then greet me`, and `turn around` all produced schema-valid command plans in dry-run mode. These are functional smoke checks, not a measurement of broad accuracy.

## Board dry run

The corrected model bundle belongs under `/home/root/projects/liquidai-linkedin-demo/models/tuned-v3-full-cache` because the board's root filesystem has little free space. Run typed prompts without sending anything to the robot:

```sh
cd /home/root/projects/liquidai-linkedin-demo
PYTHONPATH=.deps:src /home/root/sl2610-examples/.venv/bin/python -u -m liquidai_go2_demo.cli \
  --backend torq --model-dir models/tuned-v3-full-cache
```

The Torq mapper loads and warms the model once, then reuses it across prompts. It applies the same system instructions as the CPU mapper. `--execute` is required before any command can be sent to the dog.

## Go2 connection

Follow [dog_receiver/README.md](dog_receiver/README.md) to build this
project's Docker image on the Go2 and start the receiver manually. Once the
receiver is listening, run this on the SL2619 to send validated actions over
Wi-Fi:

```sh
cd /home/root/projects/liquidai-linkedin-demo
PYTHONPATH=.deps:src /home/root/sl2610-examples/.venv/bin/python -u -m liquidai_go2_demo.cli \
  --backend torq --model-dir models/tuned-v3-full-cache \
  --dog-host 192.168.50.111 --dog-port 5006 --execute
```

The board sends each action and waits for the dog receiver's completion reply.
The dog image has not been built or launched from this workspace; physical
actions remain for the operator to check.

## Intended execution flow

1. Keep the mapper process and model loaded across prompts.
2. Parse strict JSON and validate every command in the plan before dispatch.
3. Dispatch commands in order; wait for a completion response after each one.
4. On any failure, cancel remaining commands and send stop. A stop action in the plan also cancels later actions.
5. Dog receiver repeats all validation. It starts in mock mode and is launched manually.

Initial dog-side limits: walk ≤5 m at fixed 0.5 m/s; turn ≤360°. Walk minimum follows the model contract (0.5 m). Turn angle must be >0.

The model's JSON is not proof of intent correctness. Review its plan before enabling physical execution.
