"""Launch on macOS, Windows or Linux with an existing compatible Python environment."""
import argparse
import pathlib
import subprocess
import sys

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--model")
    p.add_argument("--manifest")
    p.add_argument("--standard-only",action="store_true")
    p.add_argument("--no-browser",action="store_true")
    a=p.parse_args()
    root=pathlib.Path(__file__).resolve().parent.parent
    args=[sys.executable,str(root/"advanced/server.py"),"--port",str(a.port)]
    for k in ("model","manifest"):
        if getattr(a,k):args.extend(["--"+k,getattr(a,k)])
    if a.standard_only:args.append("--standard-only")
    # Server startup itself reports the URL; do not automatically launch a possibly
    # unrelated service that already listens on the requested port.
    process=subprocess.Popen(args,cwd=root)
    try:
        if not a.no_browser:
            # Wait for a successful child startup, not an unrelated pre-existing listener.
            print(f"Open http://127.0.0.1:{a.port}/ after the service reports readiness.",flush=True)
        return process.wait()
    except KeyboardInterrupt:
        process.terminate()
        process.wait()
        return 0
if __name__=="__main__":raise SystemExit(main())
