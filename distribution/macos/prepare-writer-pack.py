"""Prepare a private offline transfer pack from an already reviewed, locally available causal instruction model."""
import argparse
import hashlib
import json
import pathlib
import shutil
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from setup_runtime import verify_model
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/"advanced"))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",type=pathlib.Path,required=True)
    p.add_argument("--output",type=pathlib.Path,required=True)
    p.add_argument("--license-reviewed",required=True,action="store_true")
    a=p.parse_args()
    if not a.model.is_dir() or a.model.is_symlink() or a.output.exists():raise SystemExit("Choose a verified local directory and new output folder")
    # Refuse unexpected source links or executable/pickle material before making a copy.
    for f in a.model.rglob("*"):
        if f.is_symlink() or (f.is_file() and f.suffix.lower() in {".bin",".pkl",".pickle",".pt",".py",".so",".dylib",".exe"}):raise SystemExit("Unsafe package file")
    a.output.mkdir(mode=0o700)
    target=a.output/"report-writer";manifest=a.output/"report-writer.manifest.json"
    shutil.copytree(a.model,target)
    result={}
    for f in target.rglob("*"):
        if f.is_file():
            with f.open("rb") as stream:result[f.relative_to(target).as_posix()]=hashlib.file_digest(stream,"sha256").hexdigest()
    manifest.write_text(json.dumps(result,indent=2))
    verify_model(target,manifest)
    print("Prepared private writer pack. Local hashes are not publisher authentication.")
if __name__=="__main__":main()
