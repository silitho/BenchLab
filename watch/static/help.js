'use strict';
// A "?" that opens an explanation (TOURN-11, BAYES-6). One box for all buttons, beside the page's main part, so
// that it stays open when the page is drawn anew.
const Help=(()=>{
const box=document.createElement('div');box.id='helpbox';box.className='help-box';box.popover='manual';box.setAttribute('role','note');
document.body.append(box);
let from=null,key=null;
const open=()=>box.matches(':popover-open');
function place(){
  if(!from||!open())return;
  const r=from.getBoundingClientRect(),wide=document.documentElement.clientWidth,width=box.offsetWidth,mid=r.left+r.width/2;
  const card=from.closest('.card')?.getBoundingClientRect(),edge=Math.min(wide,card?.right??wide);
  const left=Math.max(12,Math.min(mid-width/2,edge-width-12));
  box.style.left=left+scrollX+'px';box.style.top=r.bottom+scrollY+11+'px';box.style.setProperty('--arrow',mid-left-6+'px');
}
const mark=on=>from?.setAttribute('aria-expanded',String(on));
function close(){if(open()){mark(false);box.hidePopover()}}
// paragraphs: [text] or [text,'dim']; they are set as text, never as HTML
function button(id,label,title,paragraphs){
  const b=document.createElement('button');b.type='button';b.className='help';b.textContent='?';b.dataset.help=id;
  b.setAttribute('aria-label',label);b.setAttribute('aria-expanded','false');
  b.onclick=()=>{
    if(open()&&key===id)return close();
    mark(false);from=b;key=id;
    const head=document.createElement('b');head.textContent=title;
    box.replaceChildren(head,...paragraphs.map(([text,cls])=>{const p=document.createElement('p');p.textContent=text;if(cls)p.className=cls;return p}));
    if(!open())box.showPopover();
    mark(true);place();
  };
  return b;
}
// After the page is drawn anew, the open box belongs to the new button
function reanchor(){
  if(!open())return;
  from=[...document.querySelectorAll('.help')].find(b=>b.dataset.help===key)??null;
  if(from){mark(true);place()}else close();
}
addEventListener('click',e=>{if(!box.contains(e.target)&&!e.target.closest('.help'))close()},true);
addEventListener('keydown',e=>{if(e.key==='Escape')close()});
addEventListener('resize',place);addEventListener('scroll',place,true);
return{button,reanchor};
})();
