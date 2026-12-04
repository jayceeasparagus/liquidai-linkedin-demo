import json, math

VERSION=1
MAX_BYTES=65536
MAX_DISTANCE_M=5.0
MIN_DISTANCE_M=0.5
FIXED_SPEED_MPS=0.5
MAX_ANGLE_DEG=360.0

class ProtocolError(ValueError): pass

def decode(raw, expected_token=None):
    if len(raw)>MAX_BYTES: raise ProtocolError("request too large")
    try: req=json.loads(raw.decode("utf-8"))
    except Exception as e: raise ProtocolError("request must be UTF-8 JSON") from e
    if not isinstance(req,dict) or set(req)-{"version","request_id","command","params","token"}: raise ProtocolError("invalid request fields")
    if req.get("version")!=VERSION: raise ProtocolError("unsupported version")
    rid=req.get("request_id")
    if not isinstance(rid,str) or not rid.strip() or len(rid)>128: raise ProtocolError("invalid request_id")
    if expected_token is not None and req.get("token")!=expected_token: raise ProtocolError("authentication failed")
    cmd=req.get("command"); p=req.get("params",{})
    if not isinstance(p,dict): raise ProtocolError("params must be an object")
    if cmd in {"stop","sit","stand","stand_down"}:
        if p: raise ProtocolError("command takes no parameters")
    elif cmd=="move":
        if set(p)!={"direction","distance_m","speed_mps"}: raise ProtocolError("invalid move parameters")
        if p["direction"] not in {"forward","backward","left","right"}: raise ProtocolError("invalid direction")
        d,s=p["distance_m"],p["speed_mps"]
        if isinstance(d,bool) or not isinstance(d,(int,float)) or not math.isfinite(d) or not MIN_DISTANCE_M<=d<=MAX_DISTANCE_M: raise ProtocolError("distance must be 0.5–5 m")
        if isinstance(s,bool) or not isinstance(s,(int,float)) or not math.isfinite(s) or s!=FIXED_SPEED_MPS: raise ProtocolError("speed must be fixed at 0.5 m/s")
    elif cmd=="turn":
        if set(p)!={"direction","angle_deg"} or p["direction"] not in {"left","right"}: raise ProtocolError("invalid turn parameters")
        a=p["angle_deg"]
        if isinstance(a,bool) or not isinstance(a,(int,float)) or not math.isfinite(a) or not 0<a<=MAX_ANGLE_DEG: raise ProtocolError("angle must be >0–360 degrees")
    elif cmd=="emote":
        if p!={"name":"greet"}: raise ProtocolError("only greet emote is enabled")
    else: raise ProtocolError("unsupported command")
    return req

def encode(obj): return (json.dumps(obj,separators=(",",":"),allow_nan=False)+"\n").encode()
