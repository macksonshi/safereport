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

def token_windows(text, tokenizer, limit, overlap=64):
    """Bounded overlapping character windows from the fast tokenizer's original offsets.
    Re-tokenize each slice to ensure the model never silently truncates it.
    """
    if not isinstance(text, str) or len(text) > MAX_CHARS:
        raise InputLimit("Report exceeds character limit")
    if len(tokenizer.encode(text, truncation=False)) <= limit:
        return [(0, len(text))]
    budget = limit - tokenizer.num_special_tokens_to_add(pair=False)
    if budget < 2:
        raise InputLimit("Invalid model token budget")
    overlap = min(overlap, budget//3)
    encoded = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True, truncation=False)
    offsets = encoded["offset_mapping"]
    if not offsets or any(not (0 <= a < b <= len(text)) for a,b in offsets):
        raise InputLimit("Invalid tokenizer offsets")
    if any(a[0] > b[0] or a[1] > b[1] for a,b in zip(offsets,offsets[1:])):
        raise InputLimit("Nonmonotonic tokenizer offsets")
    windows = []
    first = 0
    while first < len(offsets):
        last = min(first+budget, len(offsets))
        while last > first:
            start = 0 if first == 0 else offsets[first][0]
            end = len(text) if last == len(offsets) else offsets[last-1][1]
            if len(tokenizer.encode(text[start:end], truncation=False)) <= limit:
                break
            last -= 1
        if last <= first:
            raise InputLimit("Cannot tokenize report safely")
        windows.append((start,end))
        if len(windows) > 64:
            raise InputLimit("Report exceeds window limit")
        if last == len(offsets):
            break
        first = max(first+1, last-overlap)
    return windows

def merge_window_findings(findings):
    """Deduplicate and union overlapping same-label spans; retain conflicting labels."""
    merged = []
    for label in sorted({f["label"] for f in findings}):
        group = []
        for f in sorted((x for x in findings if x["label"]==label),key=lambda x:(x["start"],x["end"])):
            if group and f["start"] < group[-1]["end"]:
                group[-1]["end"] = max(group[-1]["end"],f["end"])
                group[-1]["score"] = min(group[-1]["score"],f["score"])
            else:
                group.append(dict(f))
        merged.extend(group)
    return sorted(merged,key=lambda x:(x["start"],x["end"],x["label"]))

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
        t = time.perf_counter()
        windows = token_windows(text, self.tokenizer, self.limit)
        findings = []
        for left,right in windows:
            for f in self.ner(text[left:right]):
                start, end, label, score = int(f["start"]), int(f["end"]), str(f["entity_group"]).upper(), float(f["score"])
                if not (0 <= start < end <= right-left and label in LABELS and math.isfinite(score) and 0 <= score <= 1):
                    raise ValueError("Invalid model output")
                findings.append(dict(start=left+start, end=left+end, label=label, score=score))
        return {"inference_ms": (time.perf_counter()-t)*1000, "findings": merge_window_findings(findings),
                "windows": len(windows)}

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
