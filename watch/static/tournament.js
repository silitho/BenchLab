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
for(const [id,de,en] of [['now','Jetzt','Now'],['queue','Tests','Tests'],['tournament','Turniere','Tournaments'],['results','Ergebnisse','Results'],['replay','Partien','Games'],['log','Protokoll','Log']]){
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
// "?" behind SB (TOURN-11): one box for all buttons, outside #main, so that it stays open when the page is drawn anew
const sbBox=el('div','help-box'),sbFor=el('p',''),sbText=el('p','');
sbBox.id='sbhelp';sbBox.popover='auto';sbBox.setAttribute('role','note');
sbBox.append(el('b','','SB · Sonneborn-Berger'),sbFor,sbText,el('p','dim',T('Beispiel: 40 Punkte gegen einen Gegner mit 250 Punkten ergeben 10.000.','Example: 40 points against an opponent with 250 points give 10,000.')));
document.body.append(sbBox);
sbText.textContent=T('Die Punkte gegen jeden Gegner werden mit dessen Gesamtpunkten multipliziert und addiert. Punkte gegen starke Gegner zählen so mehr.','The points against each opponent are multiplied by that opponent\'s total points and added up. Points against strong opponents count for more.');
let sbFrom=null;
function place(){
  if(!sbFrom)return;
  const r=sbFrom.getBoundingClientRect(),wide=document.documentElement.clientWidth,box=sbBox.offsetWidth,mid=r.left+r.width/2;
  const edge=Math.min(wide,sbFrom.closest('.card').getBoundingClientRect().right);
  const left=Math.max(12,Math.min(mid-box/2,edge-box-12));
  sbBox.style.left=left+scrollX+'px';sbBox.style.top=r.bottom+scrollY+11+'px';sbBox.style.setProperty('--arrow',mid-left-6+'px');
}
sbBox.addEventListener('toggle',place);addEventListener('resize',place);
addEventListener('scroll',()=>{if(sbBox.matches(':popover-open'))place()},true);
// where: 'head' in the table head, 'foot' under the table of a phone, which has no table head
function sbHelp(kind,where){
  const b=el('button','help','?');b.type='button';b.dataset.help=where;b.popoverTargetElement=sbBox;
  b.setAttribute('aria-label',T('Was ist SB?','What is SB?'));
  b.onclick=()=>{sbFrom=b;sbFor.textContent=kind==='gauntlet'?T('Zusatzwertung, hier ohne Einfluss auf die Reihenfolge.','An extra figure, which does not change the order here.')
    :kind==='swiss'?T('Entscheidet, wenn Punkte und Buchholz gleich sind.','Decides when points and Buchholz are level.'):T('Entscheidet bei Punktgleichstand.','Decides when points are level.');
    // already open from the other place: it moves along
    if(sbBox.matches(':popover-open'))requestAnimationFrame(place)};
  return b;
}
// After the page is drawn anew, the open box belongs to the new button
function reanchor(){
  if(!sbBox.matches(':popover-open'))return;
  sbFrom=document.querySelector(`#main [data-help="${sbFrom?.dataset.help}"]`);
  if(sbFrom)place();else sbBox.hidePopover();
}
const sbHead=(head,kind)=>el('tr','',...head.map(h=>el('th','',h,h==='SB'&&sbHelp(kind,'head'))));
const sbFoot=kind=>el('span','sbfoot',' SB ',sbHelp(kind,'foot'));
function standings(t){
  if(go(t))return goStandings(t);
  const head=[T('Platz','Rank'),T('Name','Name'),T('Punkte','Points'),T('Partien','Games'),T('Siege','Wins'),T('Remis','Draws'),T('Niederlagen','Losses'),'%','SB'];
  return el('section','card',el('h2','',T('Tabelle','Standings')),el('div','scroll',el('table','standings stack',sbHead(head,t.kind),
    ...t.players.map((p,i)=>el('tr','',...[i+1,asis(el('span','',p.name)),points(p.points),p.games,p.wins,p.draws,p.losses,p.score==null?'–':num(p.score),points(p.sb)].map((c,n)=>cell(c,head[n])))))),
    el('p','dim',t.kind==='gauntlet'?T('Gauntlet: die geprüfte Engine steht oben, die Gegner folgen nach ihren Punkten in Prozent.','Gauntlet: the engine under test is on top, the others follow by their score in percent.')
      :T('Reihenfolge: Punkte, dann Sonneborn-Berger (SB), dann Siege.','Order: points, then Sonneborn-Berger (SB), then wins.'),sbFoot(t.kind)));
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
    el('p','dim',[go(t)?`Go ${t.size??'?'}×${t.size??'?'} · Komi ${t.komi??'–'} · ${t.rules??'–'}`:null,t.kind==='gauntlet'?'Gauntlet':t.kind==='knockout'?T('K.-o.-Turnier','Knockout'):t.kind==='swiss'?T(`Schweizer System, ${t.planned} Runden`,`Swiss system, ${t.planned} rounds`):t.kind==='roundrobin'||!go(t)?T('Rundenturnier','Round robin'):null,go(t)&&goClock(t),t.running?T('läuft','running'):(cup(t)?t.done:t.total&&t.played>=t.total)?T('beendet','finished'):T('beendet oder angehalten','ended or stopped'),t.tc,end&&T('Ende etwa ','ends about ')+end].filter(Boolean).join(' · ')),
    el('p','',t.total==null&&go(t)?T(`${t.played} Partien gespielt`,`${t.played} games played`):T(`${t.played} von ${t.total??'?'} Partien gespielt`,`${t.played} of ${t.total??'?'} games played`)),t.total==null&&go(t)?null:bar,
    t.now.length?el('p','dim',T('Am Brett: ','Being played: '),asis(el('span','',t.now.map(g=>`${g[0]} – ${g[1]}`).join(' · ')))):null);
}

// Knockout and Swiss tournaments (SPEC TOURN-8 to 10)
const cup=t=>t.kind==='knockout'||t.kind==='swiss';
const koName=n=>n===1?T('Finale','Final'):n===2?T('Halbfinale','Semifinals'):n===4?T('Viertelfinale','Quarterfinals'):T(`Runde der letzten ${2*n}`,`Round of ${2*n}`);
const byText=(m,w)=>m.by==='seed'?T(`nach ${m.games.length} Partien gleich, ${w} kommt als höher Gesetzte weiter`,`level after ${m.games.length} games, ${w} advances as the higher seed`):m.by==='tiebreak'?T('Entscheidung im Stechen','decided in a tie-break'):m.by==='bye'?T('Freilos','bye'):'';
// Records of a Go tournament, all games or one
const sgfLink=t=>{const a=el('a','btn',T('SGF aller Partien','SGF of all games'));a.href=`api/sgf?run=${encodeURIComponent(t.id)}`;a.download='';return a};
const replay=(t,n,text)=>{const a=el('a','',text);a.href=`./?lang=${LANG}&game=${encodeURIComponent(t.id)}:${n}#games`;return a};
const chip=(t,g)=>{const text=g.result?sign(g.result==='1-0'?1:g.result==='0-1'?0:.5)+'–'+sign(g.result==='0-1'?1:g.result==='1-0'?0:.5):g.live?'▶':'·';
  const c=g.n!=null?replay(t,g.n,text):el('span','',text);c.title=go(t)?T(`${g.white} (Schwarz) – ${g.black} (Weiß)`,`${g.white} (Black) – ${g.black} (White)`):`${g.white} – ${g.black}`;c.className=g.live?'chip live':'chip';return c};
function matchBox(t,m){
  const line=(name,i)=>el('div','side'+(name&&m.winner===name?' through':''),name?asis(el('span','name',name)):el('span','dim',T('noch offen','to be decided')),el('b','',m.games.length?points(m.score[i]):''));
  if(m.by==='bye')return el('div','match bye',el('div','side through',asis(el('span','name',m.winner)),el('b','','')),el('small','dim',T('Freilos','Bye')));
  const live=m.games.some(g=>g.live),note=byText(m,m.winner);
  return el('div','match'+(live?' live':''),line(m.a,0),line(m.b,1),m.games.length?el('div','chips',...m.games.map(g=>chip(t,g))):null,note?el('small','dim',note):null);
}
function tree(t){
  return el('section','card',el('h2','',T('Turnierbaum','Bracket')),
    el('p','dim',T('Wer weiterkommt, steht fett. Ein Klick auf ein Ergebnis spielt die Partie nach.','The engine that advances is bold. A click on a result replays the game.')),
    el('div','tree',...t.rounds.map(r=>el('div','round',el('h3','',koName(r.matches.length)),el('div','slots',...r.matches.map(m=>matchBox(t,m)))))),
    t.done?el('p','winner',T('Sieger: ','Winner: '),asis(el('b','',t.winner))):null);
}
function swissStandings(t){
  const head=[T('Platz','Rank'),T('Name','Name'),T('Punkte','Points'),T('Partien','Games'),T('Siege','Wins'),T('Remis','Draws'),T('Niederlagen','Losses'),'Buchholz','SB'];
  return el('section','card',el('h2','',T('Tabelle','Standings')),el('div','scroll',el('table','standings stack',sbHead(head,'swiss'),
    ...t.table.map((p,i)=>el('tr','',...[i+1,asis(el('span','',p.name)),points(p.points),p.games,p.wins,p.draws,p.losses,points(p.buchholz),points(p.sb)].map((c,n)=>cell(c,head[n])))))),
    el('p','dim',T('Reihenfolge: Punkte, Buchholz (Punkte der Gegner), Sonneborn-Berger (SB), Siege, Name.','Order: points, Buchholz (points of the opponents), Sonneborn-Berger (SB), wins, name.'),sbFoot('swiss')),
    t.early?el('p','',T(`Keine weitere Runde ohne Wiederholung: Das Turnier endet nach Runde ${t.rounds.length}.`,`No further round without a rematch: the tournament ends after round ${t.rounds.length}.`)):null);
}
let roundChosen={};
function pairingsCard(t){
  // the running round, else the latest one with a game, is shown first
  const running=t.rounds.find(r=>r.matches.some(m=>m.games.some(g=>g.live))),latest=[...t.rounds].reverse().find(r=>r.matches.some(m=>m.games.some(g=>g.result)));
  const current=running||(!t.done&&t.rounds.at(-1))||latest||t.rounds[0],wanted=t.rounds.find(r=>r.r===roundChosen[t.id])||current;
  if(!wanted)return null;
  const buttons=el('div','buttons switch',...t.rounds.map(r=>{const b=el('button','btn',T('Runde ','Round ')+r.r);b.type='button';b.setAttribute('aria-pressed',String(r===wanted));
    b.onclick=()=>{roundChosen[t.id]=r.r;shown='';show(last)};return b}));
  // Go: the first mover is Black; "white" of the data is the first mover of either game
  const head=[T('Brett','Board'),go(t)?T('Schwarz','Black'):T('Weiß','White'),go(t)?T('Weiß','White'):T('Schwarz','Black'),T('Ergebnis','Result')];
  const rows=wanted.matches.map(m=>el('tr','',cell(m.m,head[0]),cell(asis(el('span','',m.a)),head[1]),cell(asis(el('span','',m.b)),head[2]),
    cell(el('div','chips',m.games.some(g=>g.result)?el('b','',`${points(m.score[0])} : ${points(m.score[1])}`):null,...m.games.map(g=>chip(t,g))),head[3])));
  return el('section','card',el('h2','',T('Paarungen','Pairings')),buttons,
    el('div','scroll',el('table','standings stack pairs',el('tr','',...head.map(h=>el('th','',h))),...rows)),
    wanted.bye?el('p','dim',T('Spielfrei mit den Punkten einer gewonnenen Paarung: ','Sits out with the points of a won pairing: '),asis(el('span','',wanted.bye))):null);
}
function cupGames(t){
  const all=el('a','btn',T('PGN aller Partien','PGN of all games'));all.href=`api/pgn?run=${encodeURIComponent(t.id)}`;all.download='';
  const records=go(t)?(t.sgf?sgfLink(t):null):all;
  const where=g=>t.kind==='knockout'?`${koName(t.rounds[g.round-1].matches.length)}`:T(`Runde ${g.round}, Brett ${g.match}`,`Round ${g.round}, board ${g.match}`);
  return el('section','card',el('h2','',T('Partien','Games')),el('p','dim',T('Alle beendeten Partien. Ein Klick spielt eine nach.','All finished games. A click replays one.')),
    records&&el('div','buttons',records),
    el('ol','gamelist',...t.games.map(g=>{const a=replay(t,g.n,'');a.append(el('span','dim',go(t)?g.n:g.n+1),asis(el('span','',`${g.white} – ${g.black}`)),el('b','',g.result??''),el('small','dim',[where(g),g.opening].filter(Boolean).join(' · ')));return el('li','',a)})));
}

// The latest finished games of a chess tournament; a click opens one on the spectator page
function gameList(t){
  if(!t.games?.length)return null;
  return el('section','card',el('h2','',T('Partien','Games')),el('p','dim',T(`Die letzten ${t.games.length} beendeten Partien. Ein Klick spielt eine nach.`,`The latest ${t.games.length} finished games. A click replays one.`)+(go(t)?' '+T('Zuerst genannt ist Schwarz.','Black is named first.'):'')),
    go(t)&&t.sgf?el('div','buttons',sgfLink(t)):null,
    el('ol','gamelist',...t.games.map(g=>{
      const a=el('a','',el('span','dim',go(t)?g.n:g.n+1),asis(el('span','',`${g.white} – ${g.black}`)),el('b','',g.result??''),el('small','dim',g.opening??''));
      a.href=`./?lang=${LANG}&game=${encodeURIComponent(t.id)}:${g.n}#games`;return el('li','',a)})));
}

let shown='',last=null;
const storedGame=()=>{try{return localStorage.getItem('game')??'chess'}catch(e){return''}};
const chosen=()=>decodeURIComponent(location.hash.slice(1));
function show(data){
  const key=JSON.stringify(data);if(key===shown)return;shown=key;last=data;
  // One game at a time, chosen with the switch of the header (game.js)
  const now=Game.of(data.present)||data.tournament?.game,t=data.tournament?.game===now?data.tournament:null,list=data.list.filter(r=>r.game===now);
  $('pick').hidden=list.length<2;
  $('choice').replaceChildren(...list.map(r=>{const o=el('option','',(r.title||r.id)+(r.running?T(' (läuft)',' (running)'):''));o.value=r.id;return asis(o)}));
  if(t)$('choice').value=t.id;
  $('main').replaceChildren(...t?(t.kind==='knockout'?[status(t),tree(t),cupGames(t)]:t.kind==='swiss'?[status(t),swissStandings(t),pairingsCard(t),cupGames(t)]:[status(t),standings(t),crosstable(t),gameList(t)]).filter(Boolean):[el('section','card',el('h2','',T('Noch kein Turnier','No tournament yet')),
    el('p','dim',T('Ein Turnier ist ein Match mit drei oder mehr Engines, zum Beispiel: sprt.py tournament engine-a engine-b engine-c (mit --knockout oder --swiss 3 als K.-o. oder Schweizer System). Für Go: gomatch.py tournament.','A tournament is a match with three or more engines, for example: sprt.py tournament engine-a engine-b engine-c (with --knockout or --swiss 3 as a knockout or Swiss system). For Go: gomatch.py tournament.')))]);
  reanchor();
}
let timer=0,asked=0;
async function refresh(){
  clearTimeout(timer);const mine=++asked;
  if(!document.hidden)try{
    const r=await fetch(`api/tournament?lang=${LANG}&id=${encodeURIComponent(chosen())}&game=${storedGame()}`,{cache:'no-store'});if(!r.ok)throw 0;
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
