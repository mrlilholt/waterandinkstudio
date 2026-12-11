import {approvedMarkup} from './approved-assets.mjs';
const target=document.querySelector('[data-approved-assets]');
if(target){const kind=target.dataset.approvedAssets;if(['wallpapers','collectors'].includes(kind)){try{const response=await fetch('/discovery/'+kind+'.json');if(response.ok){const html=approvedMarkup(kind,await response.json());if(html)target.innerHTML=html;}}catch{ /* Keep the quiet, useful static fallback. */ }}}
