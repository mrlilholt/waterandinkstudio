const host=document.querySelector('.hero-art');
if(host?.querySelector('.hero-photo-frame')){
  const frame=host.querySelector('.hero-photo-frame'),link=host.querySelector('.hero-art-link'),pause=host.querySelector('.hero-pause'),next=host.querySelector('.hero-next'),counter=document.querySelector('.hero-index'),motion=matchMedia('(prefers-reduced-motion: reduce)');
  let photos=[],position=0,timer=null,paused=false,busy=false;
  function stop(){clearInterval(timer);timer=null;}
  function schedule(){stop();if(photos.length>1&&!paused&&!motion.matches&&!document.hidden)timer=setInterval(advance,8000);}
  async function advance(){
    if(busy||photos.length<2)return;busy=true;const index=(position+1)%photos.length,photo=photos[index],image=new Image();image.className='hero-photo';image.alt=photo.alt;image.width=900;image.height=900;
    try{image.src=photo.image;await image.decode();const old=frame.querySelector('.is-current');frame.append(image);requestAnimationFrame(()=>requestAnimationFrame(()=>{image.classList.add('is-current');old?.classList.remove('is-current');}));setTimeout(()=>{old?.remove();busy=false;},900);position=index;link.href=photo.href;if(counter)counter.textContent=String(position+1).padStart(2,'0')+' / '+String(photos.length).padStart(2,'0');}catch{busy=false;}
  }
  pause.addEventListener('click',()=>{paused=!paused;pause.textContent=paused?'Play':'Pause';pause.setAttribute('aria-pressed',String(paused));schedule();});
  next.addEventListener('click',()=>{advance();schedule();});
  document.addEventListener('visibilitychange',schedule);motion.addEventListener('change',()=>{pause.hidden=motion.matches;schedule();});
  fetch('/discovery/hero.json').then(r=>{if(!r.ok)throw Error('Hero pool unavailable');return r.json();}).then(data=>{photos=data.artworks.filter(p=>/^wi-[a-f0-9]{16}$/.test(p.id)&&/^\/discovery\/photos\/[a-f0-9]{16}\.jpg$/.test(p.image)&&p.href==='/gallery/?artwork='+p.id);if(photos.length<2)return;pause.hidden=motion.matches;next.hidden=false;pause.setAttribute('aria-pressed','false');schedule();}).catch(()=>{/* The baked original photograph remains visible. */});
}
