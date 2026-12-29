'use strict';
(()=>{
// Standings and crosstable of one tournament. Everything shown comes from api/tournament, which knows
// players and results only, so that other games can use the same page.
const $=i=>document.getElementById(i);
const pick=v=>v==='de'||v==='en'?v:null;
let stored=null;try{stored=localStorage.getItem('lang')}catch(e){}
const LANG=pick(new URLSearchParams(location.search).get('lang'))??pick(stored)??pick(document.documentElement.dataset.default)??(navigator.language.toLowerCase().startsWith('de')?'de':'en');
const T=(de,en)=>LANG==='de'?de:en,LOCALE=T('de-DE','en-GB');
document.documentElement.lang=LANG;
$('lang').textContent=T('English','Deutsch');
$('lang').onclick=()=>{const other=T('en','de');try{localStorage.setItem('lang',other)}catch(e){}const u=new URL(location.href);u.searchParams.set('lang',other);location.replace(u)};
$('heading').textContent=T('Turniere','Tournaments');$('picklabel').textContent=T('Turnier','Tournament');
$('live').textContent=T('Zuschauerseite','Spectator page');$('live').href='./?lang='+LANG;$('dash').href='dashboard?lang='+LANG;
$('offline').textContent=T('Keine Verbindung zum Testrechner. Die Anzeige steht.','No connection to the test computer. The page has stopped updating.');

const el=(tag,cls,...kids)=>{const e=document.createElement(tag);if(cls)e.className=cls;e.append(...kids.filter(k=>k!=null&&k!==false).map(k=>k instanceof Node?k:String(k)));return e};
// Names stay as they are when the browser translates the page
const asis=e=>(e.setAttribute('translate','no'),e);
const num=(v,d=1)=>v==null?'–':v.toLocaleString(LOCALE,{minimumFractionDigits:d,maximumFractionDigits:d});
const points=v=>v.toLocaleString(LOCALE,{maximumFractionDigits:2});
const sign=p=>p===1?'1':p===0?'0':'½';

function standings(t){
  const head=[T('Platz','Rank'),T('Name','Name'),T('Punkte','Points'),T('Partien','Games'),T('Siege','Wins'),T('Remis','Draws'),T('Niederlagen','Losses'),'%','SB'];
  return el('section','card',el('h2','',T('Tabelle','Standings')),el('div','scroll',el('table','standings',el('tr','',...head.map(h=>el('th','',h))),
    ...t.players.map((p,i)=>el('tr','',...[i+1,asis(el('span','',p.name)),points(p.points),p.games,p.wins,p.draws,p.losses,p.score==null?'–':num(p.score),points(p.sb)].map(c=>el('td','',c)))))),
    el('p','dim',t.kind==='gauntlet'?T('Gauntlet: die geprüfte Engine steht oben, die Gegner folgen nach ihren Punkten in Prozent.','Gauntlet: the engine under test is on top, the others follow by their score in percent.')
      :T('Reihenfolge: Punkte, dann Sonneborn-Berger (SB), dann Siege.','Order: points, then Sonneborn-Berger (SB), then wins.')));
}
function crosstable(t){
  const head=el('tr','',el('th','','#'),el('th','name',T('Name','Name')),...t.players.map((p,i)=>{const h=el('th','',i+1);h.title=p.name;return h}),el('th','',T('Punkte','Points')));
  const rows=t.players.map((p,i)=>el('tr','',el('td','',i+1),el('td','name',asis(el('span','',p.name))),
    ...t.cells[i].map((c,j)=>{
      if(i===j)return el('td','self','');
      if(!c)return el('td','','–');
      const td=el('td','',el('b','',points(c.points)),el('small','',c.games.slice(-12).map(g=>sign(g[0])).join('')));
      const colour=w=>c.games.filter(g=>g[1]===w).reduce((a,g)=>a+g[0],0),count=w=>c.games.filter(g=>g[1]===w).length;
      td.title=`${p.name} – ${t.players[j].name}: ${points(c.points)} / ${c.games.length}. `+T(`Mit Weiß ${points(colour('w'))} / ${count('w')}, mit Schwarz ${points(colour('b'))} / ${count('b')}.`,`As White ${points(colour('w'))} / ${count('w')}, as Black ${points(colour('b'))} / ${count('b')}.`);
      return td}),el('td','',el('b','',points(p.points)))));
  return el('section','card',el('h2','',T('Kreuztabelle','Crosstable')),el('p','dim',T('Punkte der Zeile gegen die Spalte, darunter die letzten Partien (1, ½, 0).','Points of the row against the column, below them the latest games (1, ½, 0).')),
    el('div','scroll',el('table','cross',head,...rows)));
}
function status(t){
  const share=t.total?Math.min(100,100*t.played/t.total):0,bar=el('div','bar'),fill=el('i');fill.style.left='0';fill.style.width=share+'%';bar.append(fill);
  const end=t.running&&t.end?new Date(t.end*1000).toLocaleString(LOCALE,{weekday:'short',hour:'2-digit',minute:'2-digit'}):null;
  return el('section','card',el('h2','',asis(el('span','',t.title||t.id))),
    el('p','dim',[t.kind==='gauntlet'?'Gauntlet':T('Rundenturnier','Round robin'),t.running?T('läuft','running'):T('beendet oder angehalten','ended or stopped'),t.tc,end&&T('Ende etwa ','ends about ')+end].filter(Boolean).join(' · ')),
    el('p','',T(`${t.played} von ${t.total??'?'} Partien gespielt`,`${t.played} of ${t.total??'?'} games played`)),bar,
    t.now.length?el('p','dim',T('Am Brett: ','Being played: '),asis(el('span','',t.now.map(g=>`${g[0]} – ${g[1]}`).join(' · ')))):null);
}

let shown='';
const chosen=()=>decodeURIComponent(location.hash.slice(1));
function show(data){
  const key=JSON.stringify(data);if(key===shown)return;shown=key;
  const t=data.tournament;
  $('pick').hidden=data.list.length<2;
  $('choice').replaceChildren(...data.list.map(r=>{const o=el('option','',(r.title||r.id)+(r.running?T(' (läuft)',' (running)'):''));o.value=r.id;return asis(o)}));
  if(t)$('choice').value=t.id;
  $('main').replaceChildren(...t?[status(t),standings(t),crosstable(t)]:[el('section','card',el('h2','',T('Noch kein Turnier','No tournament yet')),
    el('p','dim',T('Ein Turnier ist ein Match mit drei oder mehr Engines, zum Beispiel: sprt.py start --new … --opponent … --opponent … --round-robin --games 600','A tournament is a match with three or more engines, for example: sprt.py start --new … --opponent … --opponent … --round-robin --games 600')))]);
}
let timer=0,asked=0;
async function refresh(){
  clearTimeout(timer);const mine=++asked;
  if(!document.hidden)try{
    const r=await fetch(`api/tournament?lang=${LANG}&id=${encodeURIComponent(chosen())}`,{cache:'no-store'});if(!r.ok)throw 0;
    const data=await r.json();if(mine!==asked)return;
    $('offline').hidden=true;show(data);
  }catch(e){if(mine!==asked)return;$('offline').hidden=false}
  timer=setTimeout(refresh,5000);
}
// The address keeps the chosen tournament; without one the page follows the running one.
$('choice').onchange=()=>{location.hash=encodeURIComponent($('choice').value)};
addEventListener('hashchange',refresh);
refresh();
})();
