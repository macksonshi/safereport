// Measure actual annotated character-span coverage separately from exact entity matching.
export function spanCoverage(gold, spans){
 let cursor=gold.start,covered=0;
 for(const f of [...spans].sort((a,b)=>a.start-b.start||a.end-b.end)){
  const start=Math.max(cursor,gold.start,f.start),end=Math.min(gold.end,f.end);
  if(end>start){covered+=end-start;cursor=end;}
 }
 return covered===gold.end-gold.start?'fullyCovered':covered?'partiallyCovered':'uncovered';
}
