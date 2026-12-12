document.querySelectorAll('.public-menu').forEach(menu=>{
  const button=menu.querySelector('.public-menu-toggle'),panel=menu.querySelector('.public-menu-links');
  const setOpen=open=>{menu.toggleAttribute('open',open);button.setAttribute('aria-expanded',String(open));panel.hidden=!open;};
  button.addEventListener('click',()=>setOpen(button.getAttribute('aria-expanded')!=='true'));
  menu.addEventListener('keydown',event=>{if(event.key==='Escape'){setOpen(false);button.focus();}});
  panel.addEventListener('click',event=>{if(event.target.closest('a'))setOpen(false);});
  document.addEventListener('click',event=>{if(!menu.contains(event.target))setOpen(false);});
});
