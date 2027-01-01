// Qualitative prompts, not probabilities or anonymity scores.
export function combinedRisk(analysis){
 const categories=new Set(analysis.contexts.flatMap(c=>c.categories||[]));
 const clues=analysis.contexts.length;
 return {categories:[...categories],multipleClues:clues>=2,linkedCategories:categories.size>=2,reviewRequired:clues>0||analysis.direct.length>0};
}
