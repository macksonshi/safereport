// Experimental deterministic baseline; not an AI model.
export function review(text) {
  const rules = [
    ['email', /[\w.+-]+@[\w.-]+\.[a-z]{2,}/giu],
    ['phone', /(?<!\w)\+?\d(?:[ .()-]*\d){7,14}(?!\w)/gu],
    ['self_identification', /(?:my name is|je m'appelle|jina langu ni)\s+[^\n,.!?;]+/giu]
  ];
  const findings = [];
  for (const [type, pattern] of rules) for (const m of text.matchAll(pattern)) findings.push({type,start:m.index,end:m.index+m[0].length});
  findings.sort((a,b)=>a.start-b.start || b.end-a.end);
  const merged=[];
  for(const f of findings){const last=merged.at(-1);if(last && f.start<last.end){last.end=Math.max(last.end,f.end);last.type='identifier';}else merged.push({...f});}
  let output=text;
  for(const f of [...merged].reverse()) output=output.slice(0,f.start)+'[REDACTED]'+output.slice(f.end);
  return {findings:merged,output};
}
