import json
import math
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "schemas" / "command_plan.schema.json").read_text())
VALIDATOR = Draft202012Validator(SCHEMA)

def validate_plan(raw: str) -> dict:
    plan = json.loads(raw)
    errors = list(VALIDATOR.iter_errors(plan))
    if errors:
        raise ValueError(errors[0].message)
    for command in plan["commands"]:
        for key in ("distance_m", "degrees"):
            if key in command and not math.isfinite(command[key]):
                raise ValueError(f"{key} must be finite")
    return plan
