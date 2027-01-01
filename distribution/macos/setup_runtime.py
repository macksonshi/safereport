"""Offline-first setup helper. Invoked only by native setup UI, never with a report."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

# Runtime is external to the signed app. This is integrity checking, not attestation.
HOME = Path.home()
RUNTIME = HOME / ".safereport-ai"
MODEL_ROOT = HOME / ".safereport-models"
MODEL = MODEL_ROOT / "afroxlmr-large"
MANIFEST = MODEL_ROOT / "afroxlmr-large.manifest.json"
PROVENANCE = MODEL_ROOT / "afroxlmr-large.provenance.json"
PINNED_REPO = "masakhane/afroxlmr-large-ner-masakhaner-1.0_2.0"
PINNED_REVISION = "d15d8ba541b2ddf439dc116b50c8a5fa8ace2c48"
PACKAGES = ("torch", "transformers", "huggingface_hub", "sentencepiece", "safetensors")
LOCK_LINE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*==[A-Za-z0-9][A-Za-z0-9.+!_-]*(?:[ \t]+--hash=sha256:[0-9a-f]{64})+")

def validate_lock(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size>262144:
        raise ValueError("Invalid lock file")
    lines = path.read_text(encoding="utf-8").splitlines()
    requirements = [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]
    if not requirements or any(not LOCK_LINE.fullmatch(line) for line in requirements):
        raise ValueError("Only exact pinned, SHA-256-hashed wheel requirements are accepted")
    names = [re.sub(r"[-_.]+","-",line.split("==",1)[0]).lower() for line in requirements]
    if len(names)!=len(set(names)) or not {"torch","transformers","huggingface-hub","sentencepiece","safetensors"} <= set(names):
        raise ValueError("Incomplete or duplicate dependency lock")
    return requirements

def check_pack(pack):
    lock=pack/"requirements.lock"
    validate_lock(lock)
    wheels=pack/"wheelhouse"
    if not wheels.is_dir() or wheels.is_symlink():
        raise ValueError("Missing wheelhouse")
    contents=list(wheels.iterdir())
    if not contents or any(not w.is_file() or w.is_symlink() or w.suffix!=".whl" for w in contents):
        raise ValueError("Wheelhouse must contain only regular wheel files")
    return lock,wheels

def isolated_env():
    env={k:v for k,v in os.environ.items() if not(k.startswith(("PYTHON","PIP","HF_","HUGGINGFACE_")) or k.lower() in {"http_proxy","https_proxy","all_proxy","no_proxy"})}
    env.update(PYTHONNOUSERSITE="1",PYTHONDONTWRITEBYTECODE="1",PIP_CONFIG_FILE=os.devnull,
               PIP_NO_INDEX="1",PIP_DISABLE_PIP_VERSION_CHECK="1",HF_HUB_OFFLINE="1",
               TRANSFORMERS_OFFLINE="1",HF_HUB_DISABLE_TELEMETRY="1",DO_NOT_TRACK="1")
    return env

def local_runtime():
    # Never overwrite or repair an unknown environment automatically.
    if RUNTIME.exists() or RUNTIME.is_symlink():
        raise ValueError("Runtime already exists; use existing or move it manually")
    if sys.version_info[:2] != (3,12):
        raise ValueError("Python 3.12 is required")
    RUNTIME.mkdir(mode=0o700)  # atomic no-overwrite reservation
    try:
        subprocess.run([sys.executable,"-I","-m","venv",str(RUNTIME)],check=True,env=isolated_env(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    except Exception:
        # A newly created incomplete runtime is not usable; delete only this helper-created tree.
        if RUNTIME.is_dir() and not RUNTIME.is_symlink():
            shutil.rmtree(RUNTIME)
        raise

def install_pack(pack):
    lock,wheels=check_pack(pack)
    # No network, source distributions, direct URLs or unpinned dependencies.
    subprocess.run([sys.executable,"-I","-m","pip","--isolated","--disable-pip-version-check","install",
                    "--no-index","--only-binary=:all:","--require-hashes","--find-links",str(wheels),"-r",str(lock)],
                   env=isolated_env(),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    subprocess.run([sys.executable,"-I","-m","pip","--isolated","--disable-pip-version-check","check"],
                   env=isolated_env(),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def verify_model(root, manifest):
    # The runtime verifier also validates byte-for-byte equality and rejects symlinks.
    from local_ner import verify
    if not manifest.is_file() or manifest.is_symlink() or manifest.stat().st_size>262144:
        raise ValueError("Invalid manifest")
    verify(root,manifest)
    if not (root/"config.json").is_file() or not list(root.glob("*.safetensors")):
        raise ValueError("Missing model configuration or safetensors")
    if any(p.suffix in {".bin",".pkl",".pickle",".pt",".py",".so",".dylib",".exe"} for p in root.rglob("*") if p.is_file()):
        raise ValueError("Unsafe model package file type")

def import_model(pack, writer=False):
    name="report-writer" if writer else "afroxlmr-large"
    target=MODEL_ROOT/name if writer else MODEL
    target_manifest=MODEL_ROOT/(name+".manifest.json") if writer else MANIFEST
    provenance=MODEL_ROOT/(name+".provenance.json") if writer else PROVENANCE
    source=pack/name
    manifest=pack/(name+".manifest.json")
    verify_model(source,manifest)
    if any(x.exists() or x.is_symlink() for x in (target,target_manifest,provenance)):
        raise ValueError("Model already exists; existing files are not overwritten")
    MODEL_ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".model-stage-",dir=MODEL_ROOT) as tmp:
        stage=Path(tmp)
        shutil.copytree(source,stage/"model",symlinks=True)
        shutil.copyfile(manifest,stage/"manifest")
        verify_model(stage/"model",stage/"manifest")
        # Re-check after copying and move only confirmed exact bytes.
        if any(x.exists() or x.is_symlink() for x in (target,target_manifest,provenance)):
            raise ValueError("Model destination occupied")
        installed=[]
        try:
            (stage/"model").rename(target);installed.append(target)
            (stage/"manifest").rename(target_manifest);installed.append(target_manifest)
            provenance.write_text(json.dumps({"source":"user-selected offline pack","manifest":"local SHA-256 verification, not publisher authentication","license_review_attested":True},indent=2));installed.append(provenance)
        except Exception:
            for p in reversed(installed):
                if p.is_dir():shutil.rmtree(p)
                else:p.unlink(missing_ok=True)
            raise

def diagnostics():
    model="missing"
    if MODEL.exists() or MANIFEST.exists():
        try:
            verify_model(MODEL,MANIFEST)
            model="integrity_verified"
        except Exception:
            model="integrity_failed"
    writer="missing"
    if (MODEL_ROOT/"report-writer").exists() or (MODEL_ROOT/"report-writer.manifest.json").exists():
        try:
            verify_model(MODEL_ROOT/"report-writer",MODEL_ROOT/"report-writer.manifest.json");writer="integrity_verified"
        except Exception:writer="integrity_failed"
    return {"writer":writer,"python":f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            "runtime_supported":sys.version_info[:2]==(3,12),
            "packages_present":all(importlib.util.find_spec(x) is not None for x in PACKAGES),
            "model":model, "provenance_record_present":PROVENANCE.is_file(),
            "integrity_scope":"Local manifest equality only; no independent publisher authentication"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_subparsers(dest="action",required=True)
    modes.add_parser("diagnostics")
    modes.add_parser("create-runtime")
    ip=modes.add_parser("install-wheels");ip.add_argument("folder",type=Path)
    mp=modes.add_parser("import-model");mp.add_argument("folder",type=Path);mp.add_argument("--license-reviewed",action="store_true",required=True)
    wp=modes.add_parser("import-writer");wp.add_argument("folder",type=Path);wp.add_argument("--license-reviewed",action="store_true",required=True)
    dp=modes.add_parser("download-writer");dp.add_argument("--license-reviewed",action="store_true",required=True)
    a=p.parse_args()
    try:
        if a.action=="diagnostics":print(json.dumps(diagnostics()),flush=True)
        elif a.action=="create-runtime":local_runtime()
        elif a.action=="install-wheels":install_pack(a.folder)
        elif a.action in {"import-model","import-writer"}:import_model(a.folder,writer=a.action=="import-writer")
        elif a.action=="download-writer":
            if any((MODEL_ROOT/name).exists() or (MODEL_ROOT/name).is_symlink() for name in ("report-writer","report-writer.manifest.json","report-writer.provenance.json")):raise ValueError("Writer already exists")
            from provision_writer import build
            from huggingface_hub import snapshot_download
            with tempfile.TemporaryDirectory(prefix="safereport-writer-") as tmp:
                folder=Path(tmp)/"pack"
                build(folder,snapshot_download)
                import_model(folder,writer=True)
        return 0
    except Exception:
        # Deliberately avoid reporting filesystem names, credentials, or library exceptions.
        print(json.dumps({"error":"setup_failed","action":a.action}),flush=True)
        return 1
if __name__=="__main__":raise SystemExit(main())
