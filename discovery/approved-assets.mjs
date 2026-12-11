// The private approval ledger stays outside this repository. Only approved
// public derivatives belong in these manifests. No accounts or new services.
const escape=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const safePath=(value,kind)=>typeof value==='string'&&new RegExp('^/assets/'+kind+'/[a-z0-9-]+\\.(?:jpg|jpeg|png|webp)$').test(value);
export function approvedMarkup(kind,manifest){
 if(!['wallpapers','collectors'].includes(kind)||!manifest||kind==='wallpapers'&&manifest.termsApproved!==true)return '';
 const items=(manifest.items||[]).filter(item=>item.approved===true&&/^wi-[a-f0-9]{16}$/.test(item.artworkId||'')&&safePath(item.preview,kind)&&(kind==='wallpapers'?safePath(item.download,kind):item.consentReviewed===true)).slice(0,6);
 if(!items.length)return '';
 const content=items.map(item=>`<article class="discovery-card"><img src="${escape(item.preview)}" alt="${escape(item.alt)}" loading="lazy"/><h2>${escape(item.title)}${item.japanese?`<span lang="ja">${escape(item.japanese)}</span>`:''}</h2>${item.caption?`<p>${escape(item.caption)}</p>`:''}${kind==='wallpapers'?`<p><a class="quiet-link" href="${escape(item.download)}" download>Download wallpaper</a></p>`:`<p>${escape(item.credit||'Shared with permission. Collector unnamed.')}</p>`}</article>`).join('');
 return `${kind==='wallpapers'?`<p>${escape(manifest.terms)}</p>`:''}<div class="discovery-grid">${content}</div>${kind==='collectors'?'<p><a class="quiet-link" href="mailto:waterandinkstudio@gmail.com?subject=Collector%20photo%20permission">Ask about a photograph or its permission</a></p>':''}`;
}
