'use strict';
(()=>{
// The page "Ereignisse" (ME-888): the log of api/log, filtered and searched here, 25 entries a page.
const $=i=>document.getElementById(i),SIZE=25;
const LANG=document.documentElement.lang==='de'?'de':'en',T=(de,en)=>LANG==='de'?de:en,LOCALE=T('de-DE','en-GB');
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const KINDS=[['',T('Alle','All')],['test',T('Tests','Tests')],['result',T('Ergebnisse','Results')],['problem',T('Probleme','Problems')],['device',T('Geräte','Devices')],['system','System']];
for(const [value,name] of KINDS){const o=el('option',name);o.value=value;$('logkind').append(o)}
$('logsearch').placeholder=T('Suchen','Search');$('logsearch').setAttribute('aria-label',T('Suchen','Search'));
$('logback').textContent=T('‹ Neuere','‹ Newer');$('lognext').textContent=T('Ältere ›','Older ›');
let entries=null,page=0,timer=0;
const when=t=>new Date(t*1000).toLocaleString(LOCALE,{day:'2-digit',month:'2-digit',year:'2-digit',hour:'2-digit',minute:'2-digit'});
function draw(){
  if(!entries)return;
  const game=document.body.dataset.game,kind=$('logkind').value,search=$('logsearch').value.trim().toLocaleLowerCase(LOCALE);
  const rows=entries.filter(e=>(!game||!e.game||e.game===game)&&(!kind||e.kind===kind)&&(!search||[when(e.time),e.event,e.device,e.test,e.comment].join(' ').toLocaleLowerCase(LOCALE).includes(search)));
  const pages=Math.max(1,Math.ceil(rows.length/SIZE));page=Math.min(page,pages-1);
  const head=[T('Zeit','Time'),T('Ereignis','Event'),T('Gerät','Device'),'Test',T('Kommentar','Comment')];
  const table=el('table'),top=el('tr',null,'head');top.append(...head.map(h=>el('th',h)));table.append(top);
  for(const e of rows.slice(page*SIZE,(page+1)*SIZE)){
    const tr=el('tr');
    [[when(e.time),'time'],[e.event,e.kind==='problem'?'problem':''],[e.device,''],[e.test,''],[e.comment,'']].forEach(([text,cls],i)=>{
      const td=el('td',text??'',cls);if(i>1)td.dataset.label=head[i];
      if(i===3){td.setAttribute('translate','no');if(e.run&&text){const a=el('a',text);a.href=`./?lang=${LANG}&test=${encodeURIComponent(e.run)}#results`;td.replaceChildren(a)}}
      tr.append(td)});
    table.append(tr);
  }
  $('loglist').replaceChildren(rows.length?table:el('p',entries.length?T('Kein Eintrag passt zur Auswahl.','No entry matches.'):T('Noch keine Ereignisse.','No events yet.')));
  $('logpages').hidden=pages<2;$('logpage').textContent=T(`Seite ${page+1} von ${pages}`,`Page ${page+1} of ${pages}`);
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
$('logkind').onchange=$('logsearch').oninput=()=>{page=0;draw()};
$('logback').onclick=()=>{page--;draw()};$('lognext').onclick=()=>{page++;draw()};
new MutationObserver(()=>{page=0;draw()}).observe(document.body,{attributes:true,attributeFilter:['data-game']});
addEventListener('hashchange',load);
load();
})();
