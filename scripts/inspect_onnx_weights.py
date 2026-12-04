"""Inspect correspondence between a merged HF checkpoint and source ONNX graph."""

import argparse
from pathlib import Path

import onnx
from safetensors import safe_open


def checkpoint_name(onnx_name):
    name = onnx_name.replace(".MatMul.weight", ".weight")
    for source, target in (
        ("operator_layernorm", "operator_norm"),
        ("ffn_layernorm", "ffn_norm"),
        ("model.layers.16.final_norm_layernorm", "model.embedding_norm"),
        (".mlp.gate_proj.", ".feed_forward.w1."),
        (".mlp.down_proj.", ".feed_forward.w2."),
        (".mlp.up_proj.", ".feed_forward.w3."),
        (".attn.q_norm.layernorm.", ".self_attn.q_layernorm."),
        (".attn.k_norm.layernorm.", ".self_attn.k_layernorm."),
        (".attn.q_proj.", ".self_attn.q_proj."),
        (".attn.k_proj.", ".self_attn.k_proj."),
        (".attn.v_proj.", ".self_attn.v_proj."),
        (".attn.o_proj.", ".self_attn.out_proj."),
    ):
        name = name.replace(source, target)
    return name


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--onnx", type=Path, required=True)
    p.add_argument("--checkpoint", type=Path, required=True)
    a = p.parse_args()
    graph = onnx.load(a.onnx, load_external_data=False)
    tensors = {}
    for shard in a.checkpoint.glob("*.safetensors"):
        with safe_open(shard, framework="pt") as f:
            for name in f.keys():
                tensors[name] = tuple(f.get_slice(name).get_shape())
    print("HF tensors:", len(tensors), "ONNX initializers:", len(graph.graph.initializer))
    matched = set()
    unmatched = []
    for init in graph.graph.initializer:
        name = init.name
        shape = tuple(init.dims)
        candidate = checkpoint_name(name)
        match = tensors.get(candidate)
        if match is None:
            unmatched.append((name, shape, candidate))
        elif match == shape or match == tuple(reversed(shape)):
            matched.add(candidate)
        else:
            unmatched.append((name, shape, candidate, match))
    print("Matched HF tensors:", len(matched), "Unmatched ONNX initializers:", len(unmatched))
    for item in unmatched[:30]:
        print("UNMATCHED", *item)
    for name in sorted(set(tensors) - matched)[:30]:
        print("UNUSED HF", name, tensors[name])


if __name__ == "__main__":
    main()
