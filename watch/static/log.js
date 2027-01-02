'use strict';
(()=>{
// The page "Protokoll" / "Log" (ME-888): the log of api/log, filtered and searched here, page by page.
const $=i=>document.getElementById(i);
const LANG=document.documentElement.lang==='de'?'de':'en',T=(de,en)=>LANG==='de'?de:en,LOCALE=T('de-DE','en-GB');
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const KINDS=[['',T('Alle','All')],['test',T('Tests','Tests')],['result',T('Ergebnisse','Results')],['problem',T('Probleme','Problems')],['device',T('Geräte','Devices')],['system','System']];
let kind='';
for(const [value,name] of KINDS){
  const b=el('button',name);b.type='button';b.value=value;b.setAttribute('aria-pressed',String(!value));
  b.onclick=()=>{kind=value;page=0;for(const o of $('logkinds').children)o.setAttribute('aria-pressed',String(o===b));draw()};$('logkinds').append(b);
}
$('logsearch').placeholder=T('Suchen','Search');$('logsearch').setAttribute('aria-label',T('Suchen','Search'));
const per=Parts.chooser(()=>Parts.pageSize(25),n=>{Parts.choose(n);page=0;draw()});$('logpages').append(per);
$('logback').textContent=T('‹ Zurück','‹ Back');$('lognext').textContent=T('Weiter ›','Next ›');
let entries=null,page=0,timer=0;
const opened=new Set(); // the entries unfolded, kept over a reload
const dayOf=t=>new Date(t*1000).toLocaleDateString(LOCALE,{weekday:'short',day:'2-digit',month:'2-digit',year:'numeric'});
const clock=t=>new Date(t*1000).toLocaleTimeString(LOCALE,{hour:'2-digit',minute:'2-digit'});
function dayName(t){
  const today=new Date(),yesterday=new Date(today.getFullYear(),today.getMonth(),today.getDate()-1),d=new Date(t*1000).toDateString();
  return d===today.toDateString()?T('Heute','Today'):d===yesterday.toDateString()?T('Gestern','Yesterday'):dayOf(t);
}
function draw(){
  if(!entries)return;
  const game=document.body.dataset.game,search=$('logsearch').value.trim().toLocaleLowerCase(LOCALE);
  const rows=entries.filter(e=>(!game||!e.game||e.game===game)&&(!kind||e.kind===kind)&&(!search||[dayOf(e.time),clock(e.time),e.event,e.device,e.test,e.comment].join(' ').toLocaleLowerCase(LOCALE).includes(search)));
  const SIZE=Parts.pageSize(25)||Math.max(1,rows.length),pages=Math.max(1,Math.ceil(rows.length/SIZE));page=Math.min(page,pages-1);
  const head=[T('Zeit','Time'),T('Ereignis','Event'),'Test',T('Kommentar','Comment'),T('Gerät','Device')];
  const table=el('table'),top=el('tr',null,'head');top.append(...head.map(h=>el('th',h)));table.append(top);
  let day='';
  for(const e of rows.slice(page*SIZE,(page+1)*SIZE)){
    if(dayOf(e.time)!==day){day=dayOf(e.time);const tr=el('tr',null,'day'),th=el('th',dayName(e.time));th.colSpan=head.length;tr.append(th);table.append(tr)}
    const tr=el('tr'),badge=el('span',e.event,'mark '+(e.tone??e.kind));
    const name=el('td',null,'name');name.setAttribute('translate','no');
    if(e.run&&e.test){const a=el('a',e.test);a.href=`./?lang=${LANG}&test=${encodeURIComponent(e.run)}#results`;name.append(a)}else name.textContent=e.test??'';
    const what=el('td',null,'what'),more=e.details,id=e.time+e.event+e.test;what.append(badge);
    tr.append(el('td',clock(e.time),'time'),what,name,el('td',e.comment??'','remark'),el('td',e.device??'','device'));
    table.append(tr);
    if(more){
      const under=el('tr',null,'more'),cell=el('td'),dl=el('dl',null,'facts');cell.colSpan=head.length;
      for(const [k,v] of more.facts){const d=el('div');d.append(el('dt',k),el('dd',v));dl.append(d)}
      if(more.facts.length)cell.append(dl);
      if(more.lines.length){const pre=el('pre',more.lines.join('\n'));pre.setAttribute('translate','no');cell.append(el('p',T('Letzte Zeilen dazu:','Last lines about it:'),'dim tiny'),pre)}
      const link=e.run&&el('a',T('Zum Test','Go to the test'));
      if(link){link.href=`./?lang=${LANG}&test=${encodeURIComponent(e.run)}#results`;const p=el('p');p.append(link);cell.append(p)}
      under.append(cell);table.append(under);
      const arrow=el('button',null,'arrow');arrow.type='button';arrow.setAttribute('aria-label',T('Details','Details'));
      const show=open=>{under.hidden=!open;arrow.textContent=open?'▾':'▸';arrow.setAttribute('aria-expanded',String(open));open?opened.add(id):opened.delete(id)};
      show(opened.has(id));what.prepend(arrow);tr.classList.add('folds');
      tr.onclick=ev=>{if(!ev.target.closest('a'))show(under.hidden)};
    }
  }
  $('loglist').replaceChildren(rows.length?table:el('p',entries.length?T('Kein Eintrag passt zur Auswahl.','No entry matches.'):T('Noch keine Einträge.','No entries yet.')));
  $('logpages').hidden=rows.length<=Math.min(Parts.pageSize(25)||10,10);per.draw();
  $('logback').hidden=$('lognext').hidden=$('logpage').hidden=pages<2;$('logpage').textContent=T(`Seite ${page+1} von ${pages}`,`Page ${page+1} of ${pages}`);
  $('logback').disabled=!page;$('lognext').disabled=page>=pages-1;
}
async function load(){
  clearTimeout(timer);
  if(location.hash!=='#log')return;
  if(!document.hidden)try{
    const r=await fetch('api/log?lang='+LANG,{cache:'no-store'});if(!r.ok)throw 0;
    entries=(await r.json()).entries;draw();
  }catch(e){}
  clearTimeout(timer);timer=setTimeout(load,30000);
}
$('logsearch').oninput=()=>{page=0;draw()};
$('logback').onclick=()=>{page--;draw()};$('lognext').onclick=()=>{page++;draw()};
new MutationObserver(()=>{page=0;draw()}).observe(document.body,{attributes:true,attributeFilter:['data-game']});
addEventListener('hashchange',load);
document.addEventListener('visibilitychange',load);
load();
})();
