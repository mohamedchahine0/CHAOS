"""Local demo supervisor: production Next.js, FastAPI, bounded restarts and log files."""
import os
import socket
import subprocess
import sys
import time
import shutil
import json
from pathlib import Path
from urllib.request import build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "demo-logs"
HTTP = build_opener(ProxyHandler({}))
SERVICES = {
    "backend": (8000, "/health"),
    "frontend": (3000, "/"),
}
def occupied(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=.5):
            return True
    except OSError:
        return False

def healthy(name):
    port,path=SERVICES[name]
    try:
        with HTTP.open(f"http://127.0.0.1:{port}{path}", timeout=2) as r:
            data=r.read(131072)
            if name=="backend":
                v=json.loads(data)
                return v.get("status")=="ok" and v.get("scope")=="synthetic-only"
            return r.status==200 and b"mediflow" in data.lower()
    except Exception:
        return False

def stop_owned(proc):
    if proc is None or proc.poll() is not None:
        return
    if os.name=="nt":
        subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
    else:
        proc.terminate()
    try: proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()

def main():
    node=shutil.which("node")
    frontend=ROOT/"frontend"
    next_bin=frontend/"node_modules"/"next"/"dist"/"bin"/"next"
    if not node or not next_bin.exists() or not (frontend/".next"/"BUILD_ID").exists():
        raise SystemExit("Missing production build. Run scripts/start-demo.ps1 -Build first.")
    LOG.mkdir(exist_ok=True)
    env=os.environ.copy()
    env.update(MEDIFLOW_LANGGRAPH="1",MEDIFLOW_QWEN_MODEL=env.get("MEDIFLOW_QWEN_MODEL","qwen2.5:3b"),PYTHONUNBUFFERED="1",NEXT_TELEMETRY_DISABLED="1",MEDIFLOW_API_URL="http://127.0.0.1:8000")
    commands={
        "backend":([sys.executable,"-m","uvicorn","api.main:app","--host","127.0.0.1","--port","8000"],ROOT),
        "frontend":([node,str(next_bin),"start","-H","127.0.0.1","-p","3000"],frontend),
    }
    processes={n:None for n in SERVICES}
    next_attempt={n:0.0 for n in SERVICES}
    failures={n:0 for n in SERVICES}
    started={n:0.0 for n in SERVICES}
    states={}
    def say(name,status):
        if states.get(name)!=status:
            states[name]=status
            line=f"{time.strftime('%H:%M:%S')} {name}: {status}"
            print(line,flush=True)
            with (LOG/"supervisor.log").open("a",encoding="utf-8") as f: f.write(line+"\n")
    print("MediFlow AI | http://127.0.0.1:3000 | logs: "+str(LOG),flush=True)
    print("Keep this window open. Ctrl+C stops services started by this supervisor.",flush=True)
    try:
        while True:
            for name,(port,_) in SERVICES.items():
                now=time.monotonic()
                proc=processes[name]
                if proc is not None and proc.poll() is not None:
                    code=proc.returncode
                    failures[name]=1 if now-started[name]>60 else failures[name]+1
                    delay=min(30,2**min(failures[name],5))
                    next_attempt[name]=now+delay
                    processes[name]=None
                    say(name,f"stopped (exit {code}); retry in {delay}s; see {name}.log")
                    continue
                if healthy(name):
                    say(name,"ready (supervised)" if proc is not None else "ready (existing service reused)")
                    continue
                if proc is not None:
                    if now-started[name]<30:
                        say(name,"starting")
                    else:
                        # Do not kill a live server based on a single slow request.
                        say(name,"running but health check failed; inspect log")
                    continue
                if occupied(port):
                    say(name,f"port {port} busy or service starting; will not kill another process")
                    continue
                if now<next_attempt[name]:
                    continue
                if name=="frontend" and not healthy("backend"):
                    say(name,"waiting for backend")
                    continue
                cmd,cwd=commands[name]
                try:
                    with (LOG/(name+".log")).open("ab") as f:
                        f.write(("\n--- "+time.strftime("%Y-%m-%d %H:%M:%S")+" ---\n").encode())
                        f.flush()
                        processes[name]=subprocess.Popen(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name=="nt" else 0)
                    started[name]=time.monotonic()
                    say(name,"starting")
                except OSError as exc:
                    next_attempt[name]=now+15
                    say(name,"launch failed: "+str(exc))
            time.sleep(3)
    except KeyboardInterrupt:
        print("\nStopping supervised processes...",flush=True)
    finally:
        for name in reversed(list(SERVICES)):
            stop_owned(processes[name])

if __name__=="__main__":
    main()
