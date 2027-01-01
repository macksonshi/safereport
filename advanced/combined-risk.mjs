// Qualitative prompts, not a probability, anonymity score or external identity lookup.
export function combinedRisk(analysis){
 const categories=new Set(analysis.contexts.flatMap(c=>c.categories||[]));
 const clues=analysis.contexts.length;
 const direct=analysis.direct.length;
 return {categories:[...categories],multipleClues:clues>=2||clues>0&&direct>0,
 linkedCategories:categories.size>=2,reviewRequired:clues>0||direct>0};
}
