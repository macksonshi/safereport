"""Real local-model long-window smoke: synthetic text; not a recall or security test."""
import argparse
from local_ner import LocalNER, model_args

def main():
    p=argparse.ArgumentParser()
    model_args(p)
    a=p.parse_args()
    model=LocalNER(a.model,a.manifest)
    text=("Several residents described a fictional incident near an imaginary town. "*80+
          "Amani Zuri reported additional fictional damage.")
    assert len(text)<8000
    r=model.infer(text)
    assert r["windows"]>1, "Expected multiple windows"
    assert all(0<=x["start"]<x["end"]<=len(text) for x in r["findings"])
    print("Long-report smoke passed:",r["windows"],"windows;",len(r["findings"]),"findings; fictional input only.")
if __name__=="__main__":main()
