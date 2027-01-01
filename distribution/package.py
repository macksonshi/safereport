"""Create a source package, optionally with native-platform dependency wheels.
No model weights, user reports, runtime installer, or browser are included."""
import argparse
import hashlib
import pathlib
import platform
import subprocess
import sys
import tempfile
import zipfile

ROOT=pathlib.Path(__file__).resolve().parent.parent
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=pathlib.Path,required=True)
    p.add_argument("--lock",type=pathlib.Path,help="Optional reviewed, fully pinned and hashed requirements file for current OS/architecture/Python")
    a=p.parse_args()
    if a.output.exists():raise SystemExit("Output exists; choose a new filename")
    # Only committed code and documentation, never untracked local data.
    paths=subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0")
    with tempfile.TemporaryDirectory() as tmp:
        temp=pathlib.Path(tmp)
        if a.lock:
            wheelhouse=temp/"wheelhouse";wheelhouse.mkdir()
            subprocess.run([sys.executable,"-m","pip","download","--only-binary=:all:","--require-hashes","-r",str(a.lock.resolve()),"--dest",str(wheelhouse)],check=True)
            (temp/"requirements.lock").write_bytes(a.lock.read_bytes())
            (temp/"platform.txt").write_text(f"{platform.system()} {platform.machine()} Python {platform.python_version()}\n")
        with zipfile.ZipFile(a.output,"x",compression=zipfile.ZIP_DEFLATED) as z:
            for name in sorted(paths):
                if not name:continue
                path=ROOT/name
                if path.is_symlink() or not path.is_file():raise SystemExit("Unexpected tracked path")
                z.write(path,name)
            if a.lock:
                for path in sorted(temp.rglob("*")):
                    if path.is_file():z.write(path,path.relative_to(temp).as_posix())
    with a.output.open("rb") as f:print(hashlib.file_digest(f,"sha256").hexdigest(),a.output)
if __name__=="__main__":main()
