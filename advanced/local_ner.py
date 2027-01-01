"""Experimental local NER benchmark. Fictional input only."""
import os
os.environ["HF_HUB_OFFLINE"]="1"
os.environ["TRANSFORMERS_OFFLINE"]="1"
os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
import argparse, hashlib, json, pathlib, time
def verify(root, manifest):
    expected=json.loads(manifest.read_text())
    actual={}
    for p in root.rglob("*"):
        if p.is_symlink(): raise ValueError("Symlink in model directory")
        if p.is_file():
            h=hashlib.sha256()
            with p.open("rb") as f:
                for block in iter(lambda:f.read(1048576),b""): h.update(block)
            actual[p.relative_to(root).as_posix()]=h.hexdigest()
    if not expected or actual!=expected: raise ValueError("Model integrity mismatch")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",required=True,type=pathlib.Path)
    p.add_argument("--manifest",required=True,type=pathlib.Path)
    p.add_argument("--input",required=True,type=pathlib.Path)
    a=p.parse_args()
    verify(a.model,a.manifest)
    from transformers import AutoTokenizer, AutoModelForTokenClassification, pipeline
    t=time.perf_counter()
    tokenizer=AutoTokenizer.from_pretrained(str(a.model),local_files_only=True,trust_remote_code=False)
    model=AutoModelForTokenClassification.from_pretrained(str(a.model),local_files_only=True,trust_remote_code=False,use_safetensors=True)
    ner=pipeline("token-classification",model=model,tokenizer=tokenizer,aggregation_strategy="simple",device=-1)
    load_ms=(time.perf_counter()-t)*1000
    for line in a.input.read_text(encoding="utf-8").splitlines():
        case=json.loads(line)
        if case.get("synthetic") is not True: raise ValueError("Synthetic fixtures only")
        text=case["text"]
        if len(tokenizer.encode(text))>min(tokenizer.model_max_length,512): raise ValueError("Input too long; refusing silent truncation")
        t=time.perf_counter()
        findings=ner(text)
        print(json.dumps({"id":case["id"],"load_ms":load_ms,"inference_ms":(time.perf_counter()-t)*1000,"findings":[{"start":int(f["start"]),"end":int(f["end"]),"label":f["entity_group"],"score":float(f["score"])} for f in findings]}))
if __name__=="__main__": main()
