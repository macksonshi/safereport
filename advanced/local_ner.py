"""Local transformer adapter. Experimental; fictional inputs only."""
import os
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                  HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1")
import argparse
import hashlib
import json
import pathlib
import time
import math

MAX_CHARS = 8000
LABELS = {"PER", "PERSON", "LOC", "LOCATION", "ORG", "ORGANIZATION", "GPE", "MISC", "DATE"}

class InputLimit(ValueError):
    pass

def verify(root, manifest):
    expected = json.loads(manifest.read_text(encoding="utf-8"))
    actual = {}
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Invalid model directory")
    for p in root.rglob("*"):
        if p.is_symlink():
            raise ValueError("Symlink in model directory")
        if p.is_file():
            with p.open("rb") as f:
                actual[p.relative_to(root).as_posix()] = hashlib.file_digest(f, "sha256").hexdigest()
    if not expected or actual != expected:
        raise ValueError("Model integrity mismatch")

class LocalNER:
    def __init__(self, root, manifest):
        t = time.perf_counter()
        verify(root, manifest)
        self.verify_ms = (time.perf_counter()-t)*1000
        from transformers import AutoTokenizer, AutoModelForTokenClassification, pipeline
        t = time.perf_counter()
        self.tokenizer = AutoTokenizer.from_pretrained(str(root), local_files_only=True, trust_remote_code=False)
        model = AutoModelForTokenClassification.from_pretrained(str(root), local_files_only=True,
                        trust_remote_code=False, use_safetensors=True)
        labels = {str(x).upper().removeprefix("B-").removeprefix("I-").removeprefix("E-").removeprefix("S-")
                  for x in model.config.id2label.values()}
        if not labels <= LABELS | {"O"} or not labels & {"PER","PERSON"}:
            raise ValueError("Unsupported checkpoint labels")
        self.ner = pipeline("token-classification", model=model, tokenizer=self.tokenizer,
                            aggregation_strategy="simple", device=-1)
        self.limit = min(self.tokenizer.model_max_length, getattr(model.config, "max_position_embeddings", 512), 512)
        self.load_ms = (time.perf_counter()-t)*1000

    def infer(self, text):
        if not isinstance(text, str) or len(text) > MAX_CHARS:
            raise InputLimit("Report exceeds character limit")
        if len(self.tokenizer.encode(text, truncation=False)) > self.limit:
            raise InputLimit("Report exceeds token limit")
        t = time.perf_counter()
        findings = []
        for f in self.ner(text):
            start, end, label, score = int(f["start"]), int(f["end"]), str(f["entity_group"]).upper(), float(f["score"])
            if not (0 <= start < end <= len(text) and label in LABELS and math.isfinite(score) and 0 <= score <= 1):
                raise ValueError("Invalid model output")
            findings.append(dict(start=start, end=end, label=label, score=score))
        return {"inference_ms": (time.perf_counter()-t)*1000, "findings": findings}

def model_args(p):
    home = pathlib.Path.home()/".safereport-models"
    p.add_argument("--model", type=pathlib.Path, default=home/"afroxlmr-large")
    p.add_argument("--manifest", type=pathlib.Path, default=home/"afroxlmr-large.manifest.json")

def main():
    p = argparse.ArgumentParser()
    model_args(p)
    p.add_argument("--input", required=True, type=pathlib.Path)
    a = p.parse_args()
    model = LocalNER(a.model, a.manifest)
    for line in a.input.read_text(encoding="utf-8").splitlines():
        case = json.loads(line)
        if case.get("synthetic") is not True:
            raise ValueError("Synthetic fixtures only")
        print(json.dumps({"id": case["id"], "load_ms": model.load_ms, **model.infer(case["text"])}))

if __name__ == "__main__":
    main()
