from pathlib import Path

MODEL_ID = "LiquidAI/LFM2.5-350M"
REVISION = "9921cd4d82c0e3986887aa4b376f9446729ef8a3"
SYSTEM = ('Map the user request to JSON only: {"commands":[...]}. Actions: walk(direction,distance_m), turn(direction,degrees), sit, stand_up, stand_down, greet, stop. Walk directions forward/backward/left/right (left/right=strafe), default 1 m, range 0.5–5 m; convert clear units to meters. Turn left/right, default 90 degrees, around=left 180 degrees, range >0–360. Preserve order and clear corrections. Reject the whole request as {"commands":[]} for ambiguity, vague amounts, unsupported or out-of-range actions, or speed changes.')

class Mapper:
    def __init__(self, adapter: Path, device: str = "cpu"):
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self._torch = torch
        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=REVISION, trust_remote_code=False)
        dtype = torch.bfloat16 if device.startswith("cuda") else torch.float32
        base = AutoModelForCausalLM.from_pretrained(MODEL_ID, revision=REVISION, dtype=dtype, trust_remote_code=False)
        if device.startswith("cuda"):
            base = base.to(device)
        self.model = PeftModel.from_pretrained(base, str(adapter)).eval()

    def map(self, text: str) -> str:
        prompt = self.tokenizer.apply_chat_template([{"role":"system","content":SYSTEM},{"role":"user","content":text}], tokenize=True, add_generation_prompt=True, return_tensors="pt")
        prompt = prompt.to(self.model.device)
        with self._torch.inference_mode():
            output = self.model.generate(prompt, max_new_tokens=80, do_sample=False, pad_token_id=self.tokenizer.eos_token_id)
        return self.tokenizer.decode(output[0, prompt.shape[-1]:], skip_special_tokens=True).strip()
