# LiquidAI Go2 command demo

Typed prompt → tuned LiquidAI → validated JSON plan → Go2 TCP receiver.

The command schema and semantics are in `schemas/command_plan.schema.json`. The first phase only runs inference and prints a validated plan. Physical execution is disabled by default.

## Current model

The fine-tuned artifact is a PEFT LoRA adapter for `LiquidAI/LFM2.5-350M`. It must be merged with its exact base model and exported through Synaptics' Liquid Torq exporter before it can run on the SL2619 NPU. The stock Synaptics VMFB does not contain this adapter.

## Intended execution flow

1. Keep the mapper process and model loaded across prompts.
2. Parse strict JSON and validate every command in the plan before dispatch.
3. Dispatch commands in order; wait for a completion response after each one.
4. On any failure, cancel remaining commands and send stop. A stop action in the plan also cancels later actions.
5. Dog receiver repeats all validation. It starts in mock mode and is launched manually.

Initial dog-side limits: walk ≤5 m at fixed 0.5 m/s; turn ≤360°. Walk minimum follows the model contract (0.5 m). Turn angle must be >0.

The model's JSON is not proof of intent correctness. Review its plan before enabling physical execution.
