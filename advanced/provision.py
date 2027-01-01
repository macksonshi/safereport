"""Connected provisioning only. Never pass report content to this script."""
import argparse, pathlib, json, hashlib, re
from huggingface_hub import HfApi, snapshot_download
p=argparse.ArgumentParser()
p.add_argument("--revision",required=True)
p.add_argument("--output",required=True,type=pathlib.Path)
p.add_argument("--license-reviewed",action="store_true")
a=p.parse_args()
repo="masakhane/afroxlmr-large-ner-masakhaner-1.0_2.0"
if not re.fullmatch("[a-f0-9]{40}",a.revision): raise SystemExit("Immutable commit required")
if not a.license_reviewed: raise SystemExit("Review checkpoint and dataset licensing first")
if a.output.exists(): raise SystemExit("Choose a new output directory")
info=HfApi().model_info(repo,revision=a.revision)
if info.sha!=a.revision: raise SystemExit("Revision mismatch")
if not any(s.rfilename.endswith(".safetensors") for s in info.siblings): raise SystemExit("No safetensors available; do not load pickle weights")
snapshot_download(repo_id=repo,revision=a.revision,local_dir=str(a.output),allow_patterns=["*.safetensors","*.json","*.model","*.txt","README.md","LICENSE*"])
import shutil
shutil.rmtree(a.output/".cache",ignore_errors=True)
manifest={}
for f in a.output.rglob("*"):
    if f.is_symlink(): raise SystemExit("Unexpected symlink")
    if f.is_file():
        with f.open("rb") as stream: manifest[f.relative_to(a.output).as_posix()]=hashlib.file_digest(stream,"sha256").hexdigest()
a.output.with_suffix(".manifest.json").write_text(json.dumps(manifest,indent=2))
a.output.with_suffix(".provenance.json").write_text(json.dumps({"repo":repo,"revision":a.revision,"license_review_attested":True,"note":"Locally calculated hashes; not independent publisher authentication"},indent=2))
