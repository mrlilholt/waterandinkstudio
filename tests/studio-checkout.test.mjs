import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {stripeCheckoutAllowed,studioAvailability} from '../studio-checkout.mjs';

const source=fs.readFileSync(new URL('../studio.js',import.meta.url),'utf8');
const replacement=source.slice(source.indexOf('  const replaceStripeCheckout ='),source.indexOf('  const makeCatalogItem ='));
const create=source.slice(source.indexOf("  document.querySelector('#artwork-form').addEventListener('submit'"),source.lastIndexOf('\n}'));
const edit=source.slice(source.indexOf("  catalogEditor.addEventListener('submit'"),source.indexOf("  document.querySelector('#delete-artwork').addEventListener"));
function fixture(availability,isPublished,kind='studio',manualLink='',hasCheckout=true) {
 const data={title:'The Circle of Innocence | 無垢の円',description:'18 × 24 inches.',size_option:'Custom',price:'257',availability,etsy_url:'',stripe_payment_url:manualLink,is_published:isPublished?'on':'',new_arrival:'on'};
 const result={stripeCalls:0,authCalls:0,writes:[],messages:[]};let handler;
 const form={data,querySelector:()=>({disabled:false}),addEventListener:(_,fn)=>{handler=fn;},reset(){},elements:{new_arrival:{},is_published:{}}};
 const supabase={auth:{async getSession(){result.authCalls++;return {data:{session:{access_token:'fixture-only'}}};}},storage:{from:()=>({upload:async()=>({error:null})})},from:table=>({insert:async payload=>{result.writes.push({table,payload});return {error:null};},upsert:async payload=>{result.writes.push({table,payload});return {error:null};},update:payload=>({eq:async()=>{result.writes.push({table,payload});return {error:null};}})})};
 const context=vm.createContext({stripeCheckoutAllowed,studioAvailability,supabase,config:{url:'https://fixture.invalid'},FormData:class{constructor(f){this.data=f.data;}get(k){return this.data[k]||'';}},fetch:async()=>{result.stripeCalls++;return {ok:true,json:async()=>({checkoutUrl:'https://buy.stripe.com/fixture',stripeProductId:'fixture-product',stripePaymentLinkId:'fixture-link'})};},document:{querySelector:()=>form},catalogEditor:form,newImagePicker:{getItems:()=>['closeup.jpg','original.jpg','wide.jpg'].map(name=>({file:{name,type:'image/jpeg'}})),setItems(){}},editorImagePicker:{getItems:()=>['closeup.jpg','original.jpg','wide.jpg'].map(path=>({path,url:'https://fixture.invalid/'+path}))},selectedArtwork:{id:'existing-circle',source:kind,stripe_product_id:hasCheckout?'existing-product':null,stripe_payment_link_id:hasCheckout?'existing-link':null},uploadStatus:{},editorStatus:{},setStatus:(_,text)=>result.messages.push(text),loadArtworks:async()=>{},console});
 return {result,async run(mode){vm.runInContext(replacement+(mode==='create'?create:edit),context);await handler({preventDefault(){},currentTarget:form});return result;}};
}
for(const availability of ['inquiry','needs_review','sold']) {
 test('new '+availability+' work publishes without Stripe or a supplied stale payment link',async()=>{const r=await fixture(availability,true,'studio','https://buy.stripe.com/stale').run('create');assert.equal(r.stripeCalls,0);assert.equal(r.authCalls,0);assert.equal(r.writes.length,1);const {payload}=r.writes[0];assert.equal(payload.is_published,true);assert.equal(payload.stripe_payment_url,null);assert.equal(payload.stripe_product_id,null);assert.equal(payload.price_cents,25700);assert.deepEqual(Array.from(payload.additional_image_paths,p=>p.split('-').slice(2).join('-')),['original.jpg','wide.jpg']);});
 for(const kind of ['studio','legacy'])test('editing '+kind+' to '+availability+' clears website checkout without changing Stripe',async()=>{const r=await fixture(availability,true,kind).run('edit');assert.equal(r.stripeCalls,0);assert.equal(r.authCalls,0);const row=r.writes.find(w=>w.table===(kind==='legacy'?'legacy_artwork_links':'artworks'));assert.equal(row.payload.stripe_payment_url,null);assert.ok(!Object.hasOwn(row.payload,'stripe_product_id'));assert.ok(!Object.hasOwn(row.payload,'stripe_payment_link_id'));});
}
test('available draft never requests checkout and reports draft status accurately',async()=>{const r=await fixture('available',false).run('create');assert.equal(r.stripeCalls,0);assert.equal(r.writes[0].payload.is_published,false);assert.ok(r.messages.includes('Artwork saved as an unpublished draft.'));});
test('available published work still creates checkout',async()=>{const r=await fixture('available',true).run('create');assert.equal(r.stripeCalls,1);assert.equal(r.writes[0].payload.stripe_payment_url,'https://buy.stripe.com/fixture');});
test('available published edit still refreshes existing checkout',async()=>{const r=await fixture('available',true).run('edit');assert.equal(r.stripeCalls,1);assert.equal(r.writes[0].payload.stripe_payment_url,'https://buy.stripe.com/fixture');});
test('available unpublished edit preserves existing website link without Stripe refresh',async()=>{const r=await fixture('available',false).run('edit');assert.equal(r.stripeCalls,0);assert.ok(!Object.hasOwn(r.writes[0].payload,'stripe_payment_url'));});
test('missing or unrecognized stock never qualifies for checkout',()=>{for(const value of [null,undefined,'reserved','not_for_sale','unknown'])assert.equal(stripeCheckoutAllowed(value,true),false);});
test('catalog needs_review maps to the supported inquiry state without asserting stock',async()=>{const r=await fixture('needs_review',true).run('create');assert.equal(r.writes[0].payload.availability,'inquiry');assert.equal(r.stripeCalls,0);assert.equal(studioAvailability('sold'),'sold');});

test('reopened available published artwork receives its first checkout',async()=>{const r=await fixture('available',true,'studio','',false).run('edit');assert.equal(r.stripeCalls,1);assert.equal(r.writes[0].payload.stripe_product_id,'fixture-product');assert.equal(r.writes[0].payload.stripe_payment_link_id,'fixture-link');});
