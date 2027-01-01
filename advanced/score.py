"""Score independently annotated synthetic JSONL against local NER output.
Gold rows: id, lang, synthetic:true, text, entities:[{start,end,label}].
Exact span and label matching; no report text printed."""
import json,sys,collections
def read(path):
    rows=[json.loads(x) for x in open(path,encoding="utf-8") if x.strip()]
    result={r["id"]:r for r in rows}
    if len(result)!=len(rows): raise ValueError("Duplicate IDs")
    return result
gold,pred=map(read,sys.argv[1:3])
if not gold or gold.keys()!=pred.keys(): raise ValueError("Missing or extra predictions")
counts=collections.defaultdict(lambda:[0,0,0])
def spans(items): return {(x["start"],x["end"],x["label"]) for x in items}
for k,g in gold.items():
    if g.get("synthetic") is not True: raise ValueError("Synthetic only")
    a,b=spans(g["entities"]),spans(pred[k]["findings"])
    for label in {x[2] for x in a|b}|{"all"}:
        aa={x for x in a if label=="all" or x[2]==label}
        bb={x for x in b if label=="all" or x[2]==label}
        c=counts[g["lang"],label];c[0]+=len(aa&bb);c[1]+=len(bb-aa);c[2]+=len(aa-bb)
    if a!=b: print(json.dumps({"case":k,"missed":sorted(a-b),"extra":sorted(b-a)}))
for (lang,label),(tp,fp,fn) in sorted(counts.items()):
    print(json.dumps(dict(lang=lang,label=label,tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)))
