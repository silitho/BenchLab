'use strict';
// The language menu of the header, the same on all pages. The page script has set <html lang>.
(()=>{
const button=document.getElementById('lang'),menu=document.getElementById('langmenu'),current=document.documentElement.lang;
button.textContent=current.toUpperCase()+' ▾';
button.setAttribute('aria-label',current==='de'?'Sprache':'Language');
const show=open=>{menu.hidden=!open;button.setAttribute('aria-expanded',String(open))};
button.onclick=()=>show(menu.hidden);
for(const choice of menu.querySelectorAll('[data-lang]')){
  const lang=choice.dataset.lang;
  if(lang===current)choice.setAttribute('aria-current','true');
  choice.onclick=()=>{
    if(lang===current){show(false);return}
    try{localStorage.setItem('lang',lang)}catch(e){}
    const u=new URL(location.href);u.searchParams.set('lang',lang);location.replace(u);
  };
}
document.addEventListener('click',e=>{if(!e.target.closest('.langsel'))show(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){show(false);button.focus()}});
})();
// ME-862: logo and name lead to the start page, in the chosen language
{const home=document.querySelector('header.top a.id');if(home)home.href='./?lang='+document.documentElement.lang+'#now'}
