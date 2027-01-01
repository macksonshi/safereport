// Experimental local multinomial naive Bayes classifier. Synthetic training only.
const training=[
  [
    "en",
    1,
    "I am the only nurse at the village clinic"
  ],
  [
    "en",
    1,
    "My brother is the mayor of the town"
  ],
  [
    "en",
    1,
    "I live beside the school near the market"
  ],
  [
    "en",
    1,
    "I work as a teacher at the local school"
  ],
  [
    "en",
    0,
    "Several people witnessed an incident"
  ],
  [
    "en",
    0,
    "The report describes damage to buildings"
  ],
  [
    "en",
    0,
    "A meeting took place in the region"
  ],
  [
    "en",
    0,
    "Residents reported a disruption"
  ],
  [
    "fr",
    1,
    "Je suis la seule infirmière du village"
  ],
  [
    "fr",
    1,
    "Mon frère est le maire de la ville"
  ],
  [
    "fr",
    1,
    "Je réside près de l'école du quartier"
  ],
  [
    "fr",
    1,
    "Je travaille comme enseignant dans cette école"
  ],
  [
    "fr",
    0,
    "Plusieurs personnes ont observé un incident"
  ],
  [
    "fr",
    0,
    "Le rapport décrit des dégâts matériels"
  ],
  [
    "fr",
    0,
    "Une réunion a eu lieu dans la région"
  ],
  [
    "fr",
    0,
    "Des habitants signalent une perturbation"
  ],
  [
    "sw",
    1,
    "Mimi ndiye muuguzi pekee katika kijiji"
  ],
  [
    "sw",
    1,
    "Ndugu yangu ni meya wa mji"
  ],
  [
    "sw",
    1,
    "Ninaishi karibu na shule ya kijiji"
  ],
  [
    "sw",
    1,
    "Ninafanya kazi kama mwalimu katika shule"
  ],
  [
    "sw",
    0,
    "Watu kadhaa walishuhudia tukio"
  ],
  [
    "sw",
    0,
    "Ripoti inaeleza uharibifu wa majengo"
  ],
  [
    "sw",
    0,
    "Mkutano ulifanyika katika eneo"
  ],
  [
    "sw",
    0,
    "Wakazi waliripoti usumbufu"
  ]
];
function tokenize(s){return s.normalize('NFKC').toLowerCase().match(/[\p{L}\p{M}]+/gu)||[];}
export function contextualReview(text,lang){const rows=training.filter(x=>x[0]===lang);if(!rows.length)throw Error('Unsupported language');const counts=[new Map(),new Map()], totals=[0,0], vocab=new Set();for(const [,y,s] of rows)for(const w of tokenize(s)){vocab.add(w);counts[y].set(w,(counts[y].get(w)||0)+1);totals[y]++;}return text.split(/(?<=[.!?])\s+|\n+/u).filter(s=>s.trim()).map(sentence=>{const residual=sentence.replace(/\[(?:EMAIL|PHONE|NAME|ID|ADDRESS|IDENTIFIER|COURRIEL|TÉLÉPHONE|NOM|IDENTIFIANT|ADRESSE|BARUA PEPE|SIMU|JINA|KITAMBULISHO|ANWANI)\]/gu,'');const contactOnly=/^(?:my (?:phone number|email(?: address)?) is|contact|mon numéro de téléphone est|mon adresse électronique est|mon courriel est|nambari yangu ya simu ni|barua pepe yangu ni)\s*[.!?]?\s*$/iu.test(residual.trim())&&residual!==sentence;let logOdds=0,known=0;for(const w of tokenize(residual)){if(!vocab.has(w))continue;known++;logOdds+=Math.log(((counts[1].get(w)||0)+1)/(totals[1]+vocab.size))-Math.log(((counts[0].get(w)||0)+1)/(totals[0]+vocab.size));}return {sentence,flag:!contactOnly&&known>=2&&logOdds>0,known};});}
