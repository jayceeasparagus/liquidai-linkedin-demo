import argparse, json, os, socketserver, threading, time
from .protocol import VERSION, ProtocolError, decode, encode, MAX_BYTES

class MockBackend:
    def execute(self, command, params):
        print("MOCK:",json.dumps({"command":command,"params":params}),flush=True)
        return {"backend":"mock","completed":True}

class UnitreeBackend:
    HZ=20.0
    TURN_RAD_S=0.4
    def __init__(self, interface):
        from unitree_sdk2py.core.channel import ChannelFactoryInitialize
        from unitree_sdk2py.go2.obstacles_avoid.obstacles_avoid_client import ObstaclesAvoidClient
        from unitree_sdk2py.go2.sport.sport_client import SportClient
        ChannelFactoryInitialize(0,interface)
        self.sport=SportClient(); self.sport.SetTimeout(3.0); self.sport.Init()
        self.obs=ObstaclesAvoidClient(); self.obs.SetTimeout(3.0); self.obs.Init()
        self.cancel=threading.Event(); self.lock=threading.Lock()
    def _stop(self):
        errors=[]
        for f in (lambda:self.obs.Move(0,0,0),self.sport.StopMove,lambda:self.sport.Move(0,0,0)):
            try:f()
            except Exception as e: errors.append(str(e))
        if errors: raise RuntimeError("stop failed: "+"; ".join(errors))
    def execute(self,cmd,p):
        if cmd=="stop":
            self.cancel.set(); self._stop(); return {"backend":"unitree","stopped":True}
        with self.lock:
            self.cancel.clear()
            if cmd=="sit": return {"backend":"unitree","sdk_result":self.sport.Sit()}
            if cmd=="stand": return {"backend":"unitree","sdk_result":self.sport.StandUp()}
            if cmd=="stand_down": return {"backend":"unitree","sdk_result":self.sport.StandDown()}
            if cmd=="emote": return {"backend":"unitree","sdk_result":self.sport.Hello()}
            if cmd not in {"move","turn"}: raise ValueError("unsupported")
            if cmd=="move":
                v=p["speed_mps"]; d=p["direction"]
                vx,vy={"forward":(v,0),"backward":(-v,0),"left":(0,v),"right":(0,-v)}[d]
                duration=p["distance_m"]/v; yaw=0
            else:
                vx=vy=0; yaw=self.TURN_RAD_S*(1 if p["direction"]=="left" else -1)
                duration=abs(p["angle_deg"])*3.141592653589793/180/self.TURN_RAD_S*1.2
            self.sport.ClassicWalk(True)
            deadline=time.monotonic()+duration
            try:
                self.obs.UseRemoteCommandFromApi(True)
                while time.monotonic()<deadline and not self.cancel.is_set():
                    self.obs.Move(vx,vy,yaw); time.sleep(1/self.HZ)
            finally:
                try:self.obs.Move(0,0,0); self.obs.UseRemoteCommandFromApi(False)
                finally:self._stop()
            return {"backend":"unitree","completed":not self.cancel.is_set()}

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True; daemon_threads=True
    def __init__(self,addr,backend,token): self.backend=backend; self.token=token; super().__init__(addr,Handler)
class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        started=time.monotonic(); rid=None
        try:
            req=decode(self.rfile.readline(MAX_BYTES+1).rstrip(b"\r\n"),self.server.token); rid=req["request_id"]
            result=self.server.backend.execute(req["command"],req["params"])
            reply={"version":VERSION,"request_id":rid,"ok":True,"result":result,"elapsed_ms":round((time.monotonic()-started)*1000,1)}
        except (ProtocolError,Exception) as e:
            reply={"version":VERSION,"request_id":rid,"ok":False,"error":{"message":str(e)}}
        self.wfile.write(encode(reply)); print(json.dumps(reply),flush=True)

def main():
    p=argparse.ArgumentParser(); p.add_argument("--host",default="0.0.0.0"); p.add_argument("--port",type=int,default=5006); p.add_argument("--interface",default="ethrobot"); a=p.parse_args()
    physical=os.environ.get("GO2_RECEIVER_BACKEND")=="unitree"
    backend=UnitreeBackend(a.interface) if physical else MockBackend()
    token=os.environ.get("GO2_RECEIVER_TOKEN") or None
    with Server((a.host,a.port),backend,token) as server:
        print(f"Listening {a.host}:{a.port}; backend={'unitree' if physical else 'mock'}",flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: print("Receiver stopped",flush=True)
if __name__=="__main__":main()
