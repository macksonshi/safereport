"""Run real local inference on the diverse developer fixtures and measure peak process memory."""
import argparse
import json
import pathlib
import platform
import statistics
import sys
import time
from local_ner import LocalNER, model_args

def peak_rss():
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("cb",wintypes.DWORD),("PageFaultCount",wintypes.DWORD)] + [(name,ctypes.c_size_t) for name in
                ("PeakWorkingSetSize","WorkingSetSize","QuotaPeakPagedPoolUsage","QuotaPagedPoolUsage","QuotaPeakNonPagedPoolUsage","QuotaNonPagedPoolUsage","PagefileUsage","PeakPagefileUsage")]
        counters=Counters();counters.cb=ctypes.sizeof(counters)
        get=ctypes.windll.kernel32.GetCurrentProcess;get.restype=wintypes.HANDLE
        if not ctypes.windll.psapi.GetProcessMemoryInfo(get(),ctypes.byref(counters),counters.cb):
            return None
        return counters.PeakWorkingSetSize
    import resource
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss if sys.platform=="darwin" else rss*1024

def main():
    p=argparse.ArgumentParser()
    model_args(p)
    p.add_argument("--predictions",required=True,type=pathlib.Path)
    p.add_argument("--rounds",type=int,default=3)
    a=p.parse_args()
    if not 1<=a.rounds<=20:raise SystemExit("Rounds must be 1–20")
    root=pathlib.Path(__file__).resolve().parent.parent
    cases=[json.loads(line) for line in (root/"evaluation/diverse.jsonl").read_text(encoding="utf8").splitlines()]
    if not all(c.get("synthetic") is True for c in cases):raise SystemExit("Synthetic fixtures only")
    model=LocalNER(a.model,a.manifest)
    times=[];rows=[]
    for i in range(a.rounds):
        for c in cases:
            r=model.infer(c["text"]);times.append(r["inference_ms"])
            if i==0:rows.append({"id":c["id"],"findings":r["findings"]})
    with a.predictions.open("x",encoding="utf8") as f:
        for row in rows:f.write(json.dumps(row)+"\n")
    times.sort()
    import math
    print(json.dumps(dict(engine="local transformer CPU",cases=len(cases),rounds=a.rounds,
        integrity_ms=model.verify_ms,load_ms=model.load_ms,first_round_included=True,
        p50_ms=statistics.median(times),p95_ms=times[math.ceil(len(times)*.95)-1],
        peak_rss_bytes=peak_rss(),platform=platform.platform(),python=sys.version.split()[0])))
if __name__=="__main__":main()
