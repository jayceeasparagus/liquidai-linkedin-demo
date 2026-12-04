"""TCP/JSON v1 client for the manually started Go2 receiver."""
import json
import os
import socket
import uuid

SPEED_MPS = 0.5

def command_payload(action: dict) -> dict:
    name = action["action"]
    if name == "walk":
        return {"command":"move", "params":{"direction":action["direction"], "distance_m":float(action["distance_m"]), "speed_mps":SPEED_MPS}}
    if name == "turn":
        return {"command":"turn", "params":{"direction":action["direction"], "angle_deg":float(action["degrees"])}}
    if name == "sit": return {"command":"sit", "params":{}}
    if name == "stand_up": return {"command":"stand", "params":{}}
    if name == "stand_down": return {"command":"stand_down", "params":{}}
    if name == "greet": return {"command":"emote", "params":{"name":"greet"}}
    if name == "stop": return {"command":"stop", "params":{}}
    raise ValueError(f"unsupported action: {name}")

class ReceiverClient:
    def __init__(self, host: str, port: int = 5006, timeout: float = 30.0):
        self.host, self.port, self.timeout = host, port, timeout
        self.token = os.environ.get("GO2_RECEIVER_TOKEN")

    def send(self, action: dict) -> dict:
        payload = command_payload(action)
        request_id = str(uuid.uuid4())
        request = {"version":1, "request_id":request_id, **payload}
        if self.token: request["token"] = self.token
        wire = (json.dumps(request, separators=(",", ":")) + "\n").encode()
        with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
            sock.settimeout(self.timeout)
            sock.sendall(wire)
            chunks = bytearray()
            while b"\n" not in chunks:
                part = sock.recv(4096)
                if not part: break
                chunks.extend(part)
                if len(chunks) > 65536: raise ValueError("receiver response too large")
        if not chunks: raise ConnectionError("receiver closed without response")
        reply = json.loads(bytes(chunks).split(b"\n",1)[0])
        if reply.get("request_id") != request_id or reply.get("version") != 1:
            raise RuntimeError("receiver response did not match request")
        if not reply.get("ok"): raise RuntimeError(f"receiver rejected action: {reply}")
        return reply

    def stop(self) -> dict:
        return self.send({"action":"stop"})

def dispatch_plan(client: ReceiverClient, plan: dict, on_action=lambda *_: None) -> list:
    """Run in order. Stop or failure cancels the remainder; failure sends stop."""
    replies = []
    for i, action in enumerate(plan["commands"]):
        on_action(i, action)
        try:
            reply = client.send(action)
            replies.append(reply)
        except Exception:
            try: client.stop()
            except Exception: pass
            raise
        if action["action"] == "stop": break
    return replies
