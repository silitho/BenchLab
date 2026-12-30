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
$('heading').textContent=T('Turniere','Tournaments');$('picklabel').textContent=T('Turnier','Tournament');
$('dash').href='dashboard?lang='+LANG;
$('games').setAttribute('aria-label',T('Spiel','Game'));
for(const [id,de,en] of [['now','Jetzt','Now'],['queue','Tests','Tests'],['tournament','Turniere','Tournaments'],['results','Ergebnisse','Results'],['replay','Partien','Games']]){
  const a=$('views').appendChild(document.createElement('a'));a.textContent=T(de,en);
  a.href=id==='tournament'?'tournament?lang='+LANG:'./?lang='+LANG+'#'+(id==='replay'?'games':id);if(id==='tournament')a.setAttribute('aria-current','page');
}
$('offline').textContent=T('Keine Verbindung zum Testrechner. Die Anzeige steht.','No connection to the test computer. The page has stopped updating.');

const el=(tag,cls,...kids)=>{const e=document.createElement(tag);if(cls)e.className=cls;e.append(...kids.filter(k=>k!=null&&k!==false).map(k=>k instanceof Node?k:String(k)));return e};
// Names stay as they are when the browser translates the page
const asis=e=>(e.setAttribute('translate','no'),e);
const num=(v,d=1)=>v==null?'–':v.toLocaleString(LOCALE,{minimumFractionDigits:d,maximumFractionDigits:d});
const points=v=>v.toLocaleString(LOCALE,{maximumFractionDigits:2});
const sign=p=>p===1?'1':p===0?'0':'½';

// Go: Black moves first; results by colour and the lead in points instead of the chess figures
const go=t=>t.game==='go';
const cell=(c,label)=>{const e=el('td',label===T('Name','Name')?'wide':'',c);e.dataset.label=label;return e};
function goStandings(t){
  const jigo=t.players.some(p=>p.draws),part=([p,n])=>`${points(p)} / ${n}`;
  const head=[T('Platz','Rank'),T('Name','Name'),T('Punkte','Points'),T('Partien','Games'),T('Siege','Wins'),...jigo?['Jigo']:[],T('Niederlagen','Losses'),'%',T('mit Schwarz','as Black'),T('mit Weiß','as White'),T('Ø Punktabstand','Avg. margin')];
  return el('section','card',el('h2','',T('Tabelle','Standings')),el('div','scroll',el('table','standings stack',el('tr','',...head.map(h=>el('th','',h))),
    ...t.players.map((p,i)=>el('tr','',...[i+1,asis(el('span','',p.name)),points(p.points),p.games,p.wins,...jigo?[p.draws]:[],p.losses,p.score==null?'–':num(p.score),part(p.first),part(p.second),margin(p.margin)].map((c,n)=>cell(c,head[n])))))),
    el('p','dim',(t.kind==='gauntlet'?T('Gauntlet: gesetzte Engines stehen oben. ','Gauntlet: the seeded engines are on top. '):'')+T('Reihenfolge: Punktquote, dann Punkte. Punktabstand: Vorsprung in Go-Punkten über die ausgezählten Partien, ohne Aufgabe, Zeit und Ausfälle.','Order: score in percent, then points. Margin: lead in Go points over the games counted to the end, without resignations, time forfeits and failures.')));
}
const margin=v=>v==null?'–':(v>0?'+':'')+num(v);
// Time per engine as sigo-match gives it: main time, then period seconds for so many stones
function goClock(t){
  if(!t.time)return null;
  const each=[...new Set(t.time.map(c=>!c?T('ohne Uhr','no clock'):!c.period?`${c.main} s`:(c.main?`${c.main} s + `:'')+(c.stones===1?T(`${c.period} s je Zug`,`${c.period} s per move`):T(`${c.period} s je ${c.stones} Steine`,`${c.period} s per ${c.stones} stones`))))];
  return each.length===1?each[0]:T('verschiedene Bedenkzeiten','different time controls');
}
function standings(t){
  if(go(t))return goStandings(t);
  const head=[T('Platz','Rank'),T('Name','Name'),T('Punkte','Points'),T('Partien','Games'),T('Siege','Wins'),T('Remis','Draws'),T('Niederlagen','Losses'),'%','SB'];
  return el('section','card',el('h2','',T('Tabelle','Standings')),el('div','scroll',el('table','standings stack',el('tr','',...head.map(h=>el('th','',h))),
    ...t.players.map((p,i)=>el('tr','',...[i+1,asis(el('span','',p.name)),points(p.points),p.games,p.wins,p.draws,p.losses,p.score==null?'–':num(p.score),points(p.sb)].map((c,n)=>cell(c,head[n])))))),
    el('p','dim',t.kind==='gauntlet'?T('Gauntlet: die geprüfte Engine steht oben, die Gegner folgen nach ihren Punkten in Prozent.','Gauntlet: the engine under test is on top, the others follow by their score in percent.')
      :T('Reihenfolge: Punkte, dann Sonneborn-Berger (SB), dann Siege.','Order: points, then Sonneborn-Berger (SB), then wins.')));
}
function crosstable(t){
  const head=el('tr','',el('th','','#'),el('th','name',T('Name','Name')),...t.players.map((p,i)=>{const h=el('th','',i+1);h.title=p.name;return h}),el('th','',T('Punkte','Points')));
  const rows=t.players.map((p,i)=>el('tr','',el('td','',i+1),el('td','name',asis(el('span','',p.name))),
    ...t.cells[i].map((c,j)=>{
      if(i===j)return el('td','self','');
      if(!c)return el('td','','–');
      const td=el('td','',el('b','',points(c.points),el('span','of',' / '+c.games.length)),
        c.games.length>12&&el('small','last',T('letzte 12','last 12')),el('small','',c.games.slice(-12).map(g=>sign(g[0])).join('')));
      const colour=w=>c.games.filter(g=>g[1]===w).reduce((a,g)=>a+g[0],0),count=w=>c.games.filter(g=>g[1]===w).length;
      td.title=`${p.name} – ${t.players[j].name}: ${points(c.points)} / ${c.games.length}. `+(go(t)?T(`Mit Schwarz ${points(colour('w'))} / ${count('w')}, mit Weiß ${points(colour('b'))} / ${count('b')}. Punktabstand ${margin(c.margin)}.`,`As Black ${points(colour('w'))} / ${count('w')}, as White ${points(colour('b'))} / ${count('b')}. Margin ${margin(c.margin)}.`):T(`Mit Weiß ${points(colour('w'))} / ${count('w')}, mit Schwarz ${points(colour('b'))} / ${count('b')}.`,`As White ${points(colour('w'))} / ${count('w')}, as Black ${points(colour('b'))} / ${count('b')}.`));
      return td}),el('td','',el('b','',points(p.points)))));
  return el('section','card',el('h2','',T('Kreuztabelle','Crosstable')),el('p','dim',T('Punkte der Zeile gegen die Spalte / gespielte Partien. Darunter die höchstens 12 letzten Partien (1, ½, 0).','Points of the row against the column / games played. Below them at most the latest 12 games (1, ½, 0).')),
    el('div','scroll',el('table','cross',head,...rows)));
}
function status(t){
  const share=t.total?Math.min(100,100*t.played/t.total):0,bar=el('div','bar'),fill=el('i');fill.style.left='0';fill.style.width=share+'%';bar.append(fill);
  const end=t.running&&t.end?new Date(t.end*1000).toLocaleString(LOCALE,{weekday:'short',hour:'2-digit',minute:'2-digit'}):null;
  return el('section','card',el('h2','',asis(el('span','',t.title||t.id))),
    el('p','dim',[go(t)?`Go ${t.size??'?'}×${t.size??'?'} · Komi ${t.komi??'–'} · ${t.rules??'–'}`:null,t.kind==='gauntlet'?'Gauntlet':go(t)&&t.kind!=='roundrobin'?null:T('Rundenturnier','Round robin'),go(t)&&goClock(t),t.running?T('läuft','running'):t.total&&t.played>=t.total?T('beendet','finished'):T('beendet oder angehalten','ended or stopped'),t.tc,end&&T('Ende etwa ','ends about ')+end].filter(Boolean).join(' · ')),
    el('p','',t.total==null&&go(t)?T(`${t.played} Partien gespielt`,`${t.played} games played`):T(`${t.played} von ${t.total??'?'} Partien gespielt`,`${t.played} of ${t.total??'?'} games played`)),t.total==null&&go(t)?null:bar,
    t.now.length?el('p','dim',T('Am Brett: ','Being played: '),asis(el('span','',t.now.map(g=>`${g[0]} – ${g[1]}`).join(' · ')))):null);
}

// The latest finished games of a chess tournament; a click opens one on the spectator page
function gameList(t){
  if(!t.games?.length)return null;
  return el('section','card',el('h2','',T('Partien','Games')),el('p','dim',T(`Die letzten ${t.games.length} beendeten Partien. Ein Klick spielt eine nach.`,`The latest ${t.games.length} finished games. A click replays one.`)),
    el('ol','gamelist',...t.games.map(g=>{
      const a=el('a','',el('span','dim',g.n+1),asis(el('span','',`${g.white} – ${g.black}`)),el('b','',g.result??''),el('small','dim',g.opening??''));
      a.href=`./?lang=${LANG}&game=${encodeURIComponent(t.id)}:${g.n}#games`;return el('li','',a)})));
}

let shown='';
// The same choice as on the dashboard
let game='';try{game=localStorage.getItem('game')??''}catch(e){}
const chosen=()=>decodeURIComponent(location.hash.slice(1));
function show(data){
  const key=JSON.stringify(data);if(key===shown)return;shown=key;
  const t=data.tournament;
  // One game at a time; the switch is there only if both have a tournament.
  const now=t?.game,list=data.list.filter(r=>r.game===now),both=data.list.length>list.length;
  $('games').hidden=!both;
  $('games').replaceChildren(...both?[['chess',T('Schach','Chess')],['go','Go']].map(([id,name])=>{const b=el('button','',name);b.type='button';b.setAttribute('aria-pressed',String(now===id));
    b.onclick=()=>{game=id;try{localStorage.setItem('game',id)}catch(e){}history.replaceState(null,'',location.pathname+location.search);refresh()};return b}):[]);
  $('pick').hidden=list.length<2;
  $('choice').replaceChildren(...list.map(r=>{const o=el('option','',(r.title||r.id)+(r.running?T(' (läuft)',' (running)'):''));o.value=r.id;return asis(o)}));
  if(t)$('choice').value=t.id;
  $('main').replaceChildren(...t?[status(t),standings(t),crosstable(t),gameList(t)].filter(Boolean):[el('section','card',el('h2','',T('Noch kein Turnier','No tournament yet')),
    el('p','dim',T('Ein Turnier ist ein Match mit drei oder mehr Engines, zum Beispiel: sprt.py tournament engine-a engine-b engine-c','A tournament is a match with three or more engines, for example: sprt.py tournament engine-a engine-b engine-c')))]);
}
let timer=0,asked=0;
async function refresh(){
  clearTimeout(timer);const mine=++asked;
  if(!document.hidden)try{
    const r=await fetch(`api/tournament?lang=${LANG}&id=${encodeURIComponent(chosen())}&game=${game}`,{cache:'no-store'});if(!r.ok)throw 0;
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
