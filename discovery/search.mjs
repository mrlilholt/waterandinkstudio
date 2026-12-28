// Pure, dependency-free search. All filtering happens before ranking or fallback.
export const normalize = value => String(value || '').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').normalize('NFC').toLowerCase().replace(/[×*]/g,'x').replace(/[’']/g,'').replace(/[^\p{L}\p{N}$&.\s-]/gu,' ').replace(/\s+/g,' ').trim();
const STOP = new Set('something for my a an the in of to and artwork art painting paintings original originals gift lover lovers me find with'.split(' '));
export function distance(a,b){const row=Array.from({length:b.length+1},(_,i)=>i);for(let i=1;i<=a.length;i++){let prev=row[0];row[0]=i;for(let j=1;j<=b.length;j++){const old=row[j];row[j]=Math.min(row[j]+1,row[j-1]+1,prev+(a[i-1]===b[j-1]?0:1));prev=old;}}return row[b.length];}
export function parse(query, dictionary={equivalent:{},related:{}}) {
 let text=normalize(query), constraints={},excluded=[];
 for(const [phrase,canonical] of Object.entries(dictionary.conceptPhrases||{}))text=text.split(phrase).join(canonical);
 const take=(regex,fn)=>{text=text.replace(regex,(...m)=>{fn(m);return ' ';});};
 take(/(?:under|below|less than|up to)\s*(\d+(?:\.\d+)?)\s*(?:inches|inch|in)\s*(wide|tall|high)/g,m=>constraints[m[2]==='wide'?'maxWidth':'maxHeight']=+m[1]);
 take(/(?:under|below|less than)\s*\$?\s*(\d+(?:\.\d+)?)(?![\d.]|\s*(?:inches|inch|in)\b)/g,m=>constraints.maxPrice=Number(m[1])*100-0.001);
 take(/(?:up to|at most|maximum)\s*\$?\s*(\d+(?:\.\d+)?)/g,m=>constraints.maxPrice=Number(m[1])*100);
 take(/(?:over|above|more than)\s*\$?\s*(\d+(?:\.\d+)?)/g,m=>constraints.minPrice=Number(m[1])*100+0.001);
 take(/\$(\d+(?:\.\d+)?)\s*(?:to|-)\s*\$?(\d+(?:\.\d+)?)/g,m=>{constraints.minPrice=Number(m[1])*100;constraints.maxPrice=Number(m[2])*100;});
 take(/(\d+(?:\.\d+)?)\s*(?:x|×|by)\s*(\d+(?:\.\d+)?)\s*(?:inches|inch|in)?/g,m=>{constraints.width=+m[1];constraints.height=+m[2];});

 take(/\b(black and white|black & white|b&w|monochrome|monochromatic|grayscale)\b/g,()=>constraints.palette='monochrome');
 take(/\b(red|blue|green|orange|purple|pink|yellow)\b/g,m=>constraints.color=m[1]);
 take(/\bnot for sale\b/g,()=>constraints.availability='not_for_sale');
 take(/(?:priced at|exactly)\s*\$\s*(\d+(?:\.\d+)?)/g,m=>{constraints.minPrice=Number(m[1])*100;constraints.maxPrice=Number(m[1])*100;});
 take(/(?:^|\s)(?:not|no|without|exclude|excluding)\s+([\p{L}]+)/gu,m=>excluded.push(m[1]));
 take(/\b(available|sold|reserved)\b/g,m=>constraints.availability=m[1]);
 take(/\b(originals?|prints?|books?|wallpapers?)\b/g,m=>constraints.type=m[1].replace(/s$/,''));
 take(/\b(horizontal|landscape orientation|portrait|square|panoramic|vertical banner|tall and narrow|tall narrow)\b/g,m=>constraints.orientation=({horizontal:'landscape','landscape orientation':'landscape','tall and narrow':'banner','tall narrow':'banner','vertical banner':'banner'})[m[1]]||m[1]);
 take(/\bsmall\b/g,()=>constraints.small=true);
 // Phrase replacement before tokenization retains compound meanings.
 const phrases=Object.keys(dictionary.equivalent).filter(k=>k.includes(' ')).sort((a,b)=>b.length-a.length);
 for(const phrase of phrases)text=text.split(phrase).join(dictionary.equivalent[phrase]);
 let terms=text.split(/\s+/).filter(Boolean).filter(t=>!STOP.has(t));
 terms=terms.map(t=>dictionary.equivalent[t]||t.replace(/ies$/,'y').replace(/(?<!s)s$/,''));
 const vocabulary=Object.keys(dictionary.equivalent).filter(x=>!x.includes(' '));
 terms=terms.map(t=>{if(t.length<5||dictionary.equivalent[t])return dictionary.equivalent[t]||t;const near=vocabulary.find(v=>distance(t,v)===1);return near?dictionary.equivalent[near]:t;});
 return {query:normalize(query),terms:[...new Set(terms)],constraints,excluded};
}
export function eligible(work,c){
 const price=work.priceCents,d=work.dimensions;
 if(c.availability&&work.availability!==c.availability)return false;
 if(c.type&&work.type!==c.type)return false;
 if(c.palette&&!(work.tags?.visual||[]).includes(c.palette))return false;
 if(c.color&&!(work.tags?.visual||[]).includes(c.color))return false;
 if((c.maxPrice!=null||c.minPrice!=null)&&!Number.isInteger(price))return false;
 if(c.maxPrice!=null&&price>c.maxPrice||c.minPrice!=null&&price<c.minPrice)return false;
 if(['width','height','maxWidth','maxHeight','small','orientation'].some(k=>c[k]!=null)&&!d)return false;
 if(c.width!=null&&(d.width!==c.width||d.height!==c.height))return false;
 if(c.maxWidth!=null&&d.width>c.maxWidth||c.maxHeight!=null&&d.height>c.maxHeight)return false;
 if(c.small&&(d.width>18||d.height>24))return false;
 if(c.orientation){const ratio=d.width/d.height;const valid={landscape:ratio>1,portrait:ratio<1,square:Math.abs(ratio-1)<.05,panoramic:ratio>=2,banner:ratio<=.5};if(!valid[c.orientation])return false;}
 return true;
}
function fields(w,dictionary={equivalent:{}}){const canon=value=>dictionary.equivalent[normalize(value)]||normalize(value);return {title:normalize([w.title,w.japanese,w.romaji,...(w.aliases||[])].join(' ')),literal:(w.tags?.subjects||[]).map(canon),category:(w.collections||[]).map(canon),visual:(w.tags?.visual||[]).map(canon),mood:(w.tags?.mood||[]).map(canon),placement:[...(w.tags?.placement||[]),...(w.tags?.gifts||[])].map(canon)};}
const includes=(values,term)=>values.some(x=>x===term||x.split(' ').some(word=>word===term||word.replace(/ies$/,'y').replace(/(?<!s)s$/,'')===term));
export function search(works,query='',filters={},dictionary={equivalent:{},related:{}}){
 const parsed=parse(query,dictionary);
 // A complete recorded title is literal text, not a negation or size request. Explicit UI filters still apply.
 if(parsed.query&&works.some(w=>[w.title,w.japanese,w.romaji,...(w.aliases||[])].some(t=>t&&normalize(t)===parsed.query))){parsed.excluded=[];parsed.constraints={};}
 const known=new Set([...Object.keys(dictionary.equivalent),...Object.values(dictionary.equivalent),...Object.keys(dictionary.related||{})]);const titleWords=[...new Set(works.flatMap(w=>normalize(w.title).split(/[\s-]+/)))];parsed.terms=parsed.terms.map(term=>term.length>=5&&!known.has(term)&&!titleWords.includes(term)?(titleWords.find(word=>Math.abs(word.length-term.length)<=1&&distance(word,term)===1)||term):term);
 const constraints={...parsed.constraints,...Object.fromEntries(Object.entries(filters).filter(([,v])=>v!==''&&v!=null))};
 const pool=works.filter(w=>eligible(w,constraints)).filter(w=>{const f=fields(w,dictionary);return !parsed.excluded.some(t=>includes([f.title,w.availability,w.type,...f.literal,...f.category,...f.visual,...f.mood,...f.placement],dictionary.equivalent[t]||t));});
 const ranked=pool.map(work=>{const f=fields(work,dictionary);let weights=parsed.terms.map(term=>{
  if(includes(f.literal,term))return 90;
  if(f.title.split(/[\s-]+/).some(word=>word===term||word.replace(/ies$/,'y').replace(/(?<!s)s$/,'')===term)||f.title.includes(term)&&/[^\x00-\x7F]/.test(term))return 90;
  const equivalents=Object.keys(dictionary.equivalent).filter(k=>dictionary.equivalent[k]===term);
  if(equivalents.some(e=>includes(f.literal,e)||f.title.split(' ').includes(e)))return 85;
  if(includes(f.category,term))return 80;
  if(includes(f.visual,term))return 70;
  if(includes(f.mood,term))return 60;
  if(includes(f.placement,term))return 40;
  if((dictionary.related[term]||[]).some(r=>includes(f.literal,r)||f.title.split(' ').includes(r)))return 75;
  if((dictionary.related[term]||[]).some(r=>includes(f.category,r)))return 65;
  if((dictionary.related[term]||[]).some(r=>includes([...f.visual,...f.mood],r)))return 55;
  return 0;
 });
 const exactTitle=parsed.query&&[work.title,work.japanese,work.romaji,...(work.aliases||[])].some(t=>normalize(t)===parsed.query);
 const complete=exactTitle||weights.every(Boolean);const strong=weights.length&&weights.every(w=>w>=80);
 // Highest evidence tier dominates; compound bonuses are capped below the next tier.
 const score=exactTitle?100:weights.length?Math.max(...weights)+(complete?Math.min(9,weights.filter(Boolean).length):0)/10:0;
 return {work,score,complete,kind:exactTitle||strong?'match':'related',matched:weights.filter(Boolean).length};
 }).filter(r=>!parsed.terms.length||r.matched||r.score===100).sort((a,b)=>Number(b.complete)-Number(a.complete)||b.score-a.score||a.work.id.localeCompare(b.work.id));
 const matches=ranked.filter(r=>r.complete&&r.kind==='match');
 const related=ranked.filter(r=>!matches.includes(r));
 const fallback=parsed.terms.length&&!ranked.length?pool.slice(0,6).map(work=>({work,kind:'curated',score:0})):[];
 return {parsed,constraints,matches:parsed.terms.length?matches:ranked,related:parsed.terms.length?related:[],fallback,total:pool.length,constrained:Object.keys(constraints).length>0};
}
export function daily(works,date=new Date()){const key=new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).format(date);const pool=works.filter(w=>w.ippukuEligible).sort((a,b)=>a.id.localeCompare(b.id));let hash=0;for(const c of key)hash=(hash*31+c.charCodeAt(0))>>>0;return {key,work:pool.length?pool[hash%pool.length]:null};}

// Preserve earlier gallery links without publishing a source-to-public ID map.
export async function resolvePublicId(value){if(/^wi-[a-f0-9]{16}$/.test(value))return value;const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(value)));return 'wi-'+[...bytes].map(b=>b.toString(16).padStart(2,'0')).join('').slice(0,16);}
