import argparse
import os
from pathlib import Path

from .mapper import Mapper
from .protocol import ReceiverClient, dispatch_plan
from .validate import validate_plan

def main():
    p=argparse.ArgumentParser(description="Typed LiquidAI Go2 demo")
    p.add_argument("--adapter", type=Path, default=Path("artifacts/adapter"))
    p.add_argument("--device", default="cpu", help="cpu or cuda:0")
    p.add_argument("--dog-host")
    p.add_argument("--dog-port", type=int, default=5006)
    p.add_argument("--execute", action="store_true", help="send validated actions to receiver")
    a=p.parse_args()
    if a.execute and not a.dog_host: p.error("--execute requires --dog-host")
    mapper=Mapper(a.adapter, a.device)
    client=ReceiverClient(a.dog_host, a.dog_port) if a.execute else None
    print("Mapper ready. Dry run." if client is None else "Mapper ready. EXECUTION ENABLED.")
    while True:
        try: text=input("Command> ").strip()
        except (EOFError, KeyboardInterrupt): print(); break
        if text.casefold() in {"quit","exit","/q"}: break
        if not text: continue
        try:
            raw=mapper.map(text)
            print("MODEL:",raw)
            plan=validate_plan(raw)
            if not plan["commands"]:
                print("VALID JSON; no executable actions")
                continue
            print("JSON VALID; plan:",plan)
            if client:
                dispatch_plan(client,plan,lambda i,cmd: print(f"Executing {i+1}/{len(plan['commands'])}: {cmd}"))
                print("Plan completed")
            else: print("DRY RUN: nothing sent to Go2")
        except Exception as exc:
            print("REJECTED:",exc)
            if client:
                try: client.stop()
                except Exception as stop_exc: print("STOP request failed:",stop_exc)

if __name__ == "__main__": main()
