"""Connected maintainer tool, run in a reviewed working SafeReport Python environment.
Downloads exact installed dependency versions from PyPI; hashes local wheels.
Do not confuse local hashes with independent provenance or redistribution approval.
"""
import argparse,hashlib,importlib.metadata,json,os,pathlib,platform,re,subprocess,sys,tempfile
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name,parse_wheel_filename
from packaging.version import Version
from packaging.markers import default_environment
ROOTS=["torch","transformers","huggingface_hub","sentencepiece","safetensors"]
def closure():
    todo=list(ROOTS); result={}
    env=default_environment();env["extra"]=""
    while todo:
        name=canonicalize_name(todo.pop())
        if name in result:continue
        d=importlib.metadata.distribution(name)
        result[name]=d.version
        for raw in d.requires or []:
            r=Requirement(raw)
            if r.marker and not r.marker.evaluate(env):continue
            if r.url:raise ValueError("Direct URL dependency requires manual review")
            if r.extras:raise ValueError("Dependency extras require manual closure review")
            todo.append(r.name)
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=pathlib.Path,required=True)
    p.add_argument("--reviewed-source",action="store_true",help="Attest that installed runtime was reviewed and download is authorized")
    a=p.parse_args()
    if not a.reviewed_source:raise SystemExit("Explicit review/connection approval required")
    if sys.platform!="darwin" or sys.version_info[:2]!=(3,12):raise SystemExit("Build on matching native macOS Python 3.12 environment")
    if a.output.exists():raise SystemExit("Choose a new folder")
    versions=closure();a.output.mkdir();wheels=a.output/"wheelhouse";wheels.mkdir()
    env={k:v for k,v in os.environ.items() if not k.startswith(("PIP_","PYTHON"))}
    env["PIP_CONFIG_FILE"]=os.devnull;env["PIP_DISABLE_PIP_VERSION_CHECK"]="1"
    reqs=[f"{k}=={v}" for k,v in sorted(versions.items())]
    subprocess.run([sys.executable,"-m","pip","--isolated","--disable-pip-version-check","download","--no-deps","--only-binary=:all:","--index-url","https://pypi.org/simple","--dest",str(wheels),*reqs],env=env,check=True)
    hashes={}
    for f in wheels.iterdir():
        name,version,_,_=parse_wheel_filename(f.name)
        if name not in versions or version!=Version(versions[name]):raise ValueError("Unexpected wheel")
        with f.open("rb") as stream:digest=hashlib.file_digest(stream,"sha256").hexdigest()
        hashes.setdefault(name,[]).append(digest)
    if set(versions)!=set(hashes):raise ValueError("Incomplete wheelhouse")
    (a.output/"requirements.lock").write_text("\n".join(f"{n}=={versions[n]} "+" ".join("--hash=sha256:"+h for h in sorted(hashes[n])) for n in sorted(versions))+"\n")
    (a.output/"pack-info.json").write_text(json.dumps({"platform":platform.platform(),"python":platform.python_version(),"source":"pypi.org","scope":"Locally calculated hashes; not independent publisher review. Review wheel licenses before distributing."},indent=2))
    print("Offline wheelhouse ready for review:",a.output)
if __name__=="__main__":main()
