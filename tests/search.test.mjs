import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import {search,parse,daily} from '../discovery/search.mjs';
const works=JSON.parse(fs.readFileSync(new URL('../discovery/index.json',import.meta.url))).artworks;const dict=JSON.parse(fs.readFileSync(new URL('../discovery/synonyms.json',import.meta.url)));const run=q=>search(works,q,{},dict);const results=r=>[...r.matches,...r.related,...r.fallback].map(x=>x.work);
const matrix=['Something peaceful for my kitchen','Snowy Japanese village','Black and white painting for an office','Small original under $100','Gift for a mushroom lover','Something playful','Tea room artwork','Horizontal winter landscape','Ensō','余白','Japanese sunset','Artwork for a reading nook','Tall narrow painting','Something cozy','Japanese architecture at night','Fox in the snow','Art for a coffee lover','Minimal artwork for a bedroom','mushrom','きのこ','kinoko','intergalactic submarine unicorn','under $0','sold',''];
for(const query of matrix)test('actual catalog: '+(query||'empty'),()=>{const r=run(query);for(const w of results(r)){assert.ok(works.some(x=>x.id===w.id));assert.ok(!('checkoutUrl' in w));}if(!r.total)assert.equal(results(r).length,0);});
test('mushroom misspelling and romaji find the same work',()=>{const ids=q=>[...run(q).matches,...run(q).related].map(x=>x.work.id);assert.ok(ids('kinoko').length);assert.deepEqual(ids('mushrom'),ids('kinoko'));assert.deepEqual(ids('きのこ'),ids('kinoko'));});
test('fox snow finds the sold Leap into Winter',()=>{const r=run('fox in the snow');assert.ok(r.matches.some(x=>x.work.title==='A Leap into Winter'&&x.work.availability==='sold'));assert.ok(r.matches.some(x=>x.work.title==='Fox in Snow'));assert.equal(results(run('available fox snow')).length,0);});
test('impossible limits never relax during fallback',()=>{for(const q of ['under $0','999 x 999 in','available','under 1 inches wide'])assert.equal(results(run(q)).length,0,q);});
test('size parser does not interpret inches as dollars',()=>{assert.equal(parse('under 12 inches wide',dict).constraints.maxPrice,undefined);assert.equal(parse('under 12 inches wide',dict).constraints.maxWidth,12);});
test('all price results including fallback satisfy strict maximum',()=>{for(const w of results(run('unicorn under $100')))assert.ok(w.priceCents<10000);});
test('physical dimensions required for orientation',()=>{for(const w of results(run('horizontal winter landscape')))assert.ok(w.dimensions.width>w.dimensions.height);for(const w of results(run('tall narrow painting')))assert.ok(w.dimensions.width/w.dimensions.height<=.5);});
test('full compound match outranks a partial match',()=>{const r=run('peaceful kitchen');assert.ok(r.related[0].complete);assert.ok(r.related.some(x=>x.work.title==='Room for Thinking'&&x.complete));});
test('exact title first',()=>assert.equal(run('Room for Thinking').matches[0].work.title,'Room for Thinking'));
test('unrelated query labels curated fallback',()=>{const r=run('intergalactic submarine unicorn');assert.equal(r.matches.length,0);assert.equal(r.related.length,0);assert.ok(r.fallback.length>=3&&r.fallback.length<=6);});
test('unknown inventory never becomes available',()=>{assert.equal(results(run('available')).length,0);assert.ok(works.every(w=>['sold','needs_review'].includes(w.availability)));});
test('daily deterministic across timezone and nonempty',()=>{const date=new Date('2026-12-11T02:00:00Z');assert.equal(daily(works,date).key,'2026-12-10');assert.equal(daily(works,date).work.id,daily([...works].reverse(),date).work.id);assert.ok(daily([]).work===null);});
test('new upload immediately participates without search code edits',()=>{const sample={...works[0],id:'test-canary',title:'New Canary Winter Lantern',tags:{subjects:['swing','enso'],mood:['playful'],visual:[],placement:[],gifts:[]},ippukuEligible:true};assert.equal(search([...works,sample],'New Canary Winter Lantern',{},dict).matches[0].work.id,'test-canary');});
test('no duplicate IDs or private operational fields',()=>{assert.equal(new Set(works.map(w=>w.id)).size,works.length);for(const w of works)for(const k of ['original_filename','platforms','source_folder','provenance','customer','email','checkoutUrl'])assert.ok(!(k in w));});
test('search benchmark under 100ms at current catalog size',()=>{const start=performance.now();for(let i=0;i<25;i++)run(matrix[i]);assert.ok((performance.now()-start)/25<100);});

test('designated Circle of Innocence has one stable record',()=>{const found=works.filter(w=>w.id==='1YFNckf8du93AqGchTpL2HH_1Oh1qMhcR');assert.equal(found.length,1);assert.equal(found[0].availability,'needs_review');assert.equal(run('Circle of Innocence').matches[0].work.id,found[0].id);});

test('operational condition notes never enter public titles',()=>{assert.ok(works.every(w=>!/(ripped|torn|damaged|production|unconfirmed)/i.test(w.title+' '+(w.japanese||''))));});

test('removed and alias sources never become new public artworks',()=>{for(const id of ['1zBIe-A5R6o39ngi4kfr2XlNOz5jJooyk','1c-8BZsPAZVArlWA2c6_qycWdPiQHXeHh','17a6Q2ixnv7Qcgo9rU421owfiRIXtINeV','1G9ioWKRaJshkZvyWkpX0mMPoZLfv4VgZ'])assert.ok(!works.some(w=>w.id===id));assert.equal(works.filter(w=>w.id==='1lL2Fmzgf7If4Ua_wQ2l31c-T-0lnYnWw').length,1);});

test('Japanese romanization homographs do not invent snowy subjects',()=>assert.ok(!run('fox in the snow').matches.some(x=>x.work.title==='The Courage to Leave the Earth')));

test('daily selection never promotes an unreviewed fallback',()=>assert.equal(daily([{id:'unreviewed',ippukuEligible:false}]).work,null));
