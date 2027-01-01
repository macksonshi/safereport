"""Connected setup only: fetch pinned optional writer, check publisher-listed weight hash, produce private import pack.
No report input, telemetry, or runtime model downloads. No approval for real-world incident documentation.
"""
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import tempfile

REPO = "Qwen/Qwen2.5-0.5B-Instruct"
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
WEIGHT_SHA = "fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe"
FILES = {"LICENSE","README.md","config.json","generation_config.json","merges.txt","model.safetensors","tokenizer.json","tokenizer_config.json","vocab.json"}
def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def build(output, fetch):
    output=output.absolute()
    if output.exists() or not output.parent.is_dir():raise ValueError("Choose a new output folder in an existing directory")
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=".writer-provision-") as tmp:
        pack=pathlib.Path(tmp)/"pack";pack.mkdir(mode=0o700)
        target=pack/"report-writer";target.mkdir(mode=0o700)
        fetch(repo_id=REPO,revision=REVISION,local_dir=str(target),allow_patterns=sorted(FILES),token=False)
        shutil.rmtree(target/".cache",ignore_errors=True)
        if {p.name for p in target.iterdir()}!=FILES or any(not p.is_file() or p.is_symlink() for p in target.iterdir()):raise ValueError("Unexpected package contents")
        manifest={name:digest(target/name) for name in sorted(FILES)}
        if manifest["model.safetensors"]!=WEIGHT_SHA:raise ValueError("Weight hash mismatch")
        (pack/"report-writer.manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
        (pack/"provenance.json").write_text(json.dumps({"repo":REPO,"revision":REVISION,"publisher_weight_sha256":WEIGHT_SHA,"license":"Apache-2.0 per upstream pinned model card","license_review_attested":True,"limitations":"Other file hashes locally calculated; no independent signature, model suitability or training-data review."},indent=2)+"\n")
        # Prevent overwriting an existing destination.
        if output.exists():raise ValueError("Destination now exists")
        pack.rename(output)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=pathlib.Path,required=True)
    p.add_argument("--license-reviewed",action="store_true",required=True)
    a=p.parse_args()
    os.umask(0o077)
    os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"]="1"
    from huggingface_hub import snapshot_download
    build(a.output,snapshot_download)
    print("Private writer pack ready. Quit SafeReport, then import the folder from its setup dialog. Fictional use only.")
if __name__=="__main__":main()
