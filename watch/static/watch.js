const NAME=document.body.dataset.name,REPOSITORY=document.body.dataset.repository;
'use strict';
(()=>{
const $=i=>document.getElementById(i);
// Language: the address (?lang=), the button, benchlab.ini, then the browser
const pick=v=>v==='de'||v==='en'?v:null;
let stored=null;try{stored=localStorage.getItem('lang')}catch(e){}
const LANG=pick(new URLSearchParams(location.search).get('lang'))??pick(stored)??pick(document.documentElement.dataset.default)??(navigator.language.toLowerCase().startsWith('de')?'de':'en');
const T=(de,en)=>LANG==='de'?de:en,LOCALE=T('de-DE','en-GB');
const api=(path,query)=>`api/${path}?lang=${LANG}${query?'&'+query:''}`;
document.documentElement.lang=LANG;
Parts.use(LANG);
const table=Parts.table;
// Only one language stays in the page, so that the browser can translate it
for(const e of document.querySelectorAll('body [lang]'))if(e.lang!==LANG)e.remove();
// Names, moves and program output stay as they are when the browser translates the page
const asis=e=>(e.setAttribute('translate','no'),e);
for(const [id,de,en] of [['lboard','Schachbrett','Chessboard'],['rboard','Schachbrett','Chessboard'],['first','Zum Anfang','To the start'],['prev','Vorheriger Zug','Previous move'],['next','Nächster Zug','Next move'],['last','Zum Ende','To the end']])$(id).setAttribute('aria-label',T(de,en));
const START='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR';
let state=null,got=0,game=null,at=0,listed='';
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const kp=text=>asis(el('span',text??'–'));
const num=(v,d=1)=>v.toLocaleString(LOCALE,{minimumFractionDigits:d,maximumFractionDigits:d});
const signed=(v,d=1)=>(v>0?'+':'')+num(v||0,d);
const score=p=>p.mate!=null?(p.mate<0?'−':'+')+T('Matt in ','mate in ')+Math.abs(p.mate):p.score!=null?signed(p.score,2):null;

function board(svg,fen,lm,flip){
  const xy=(x,y)=>[flip?7-x:x,flip?7-y:y];let s='';
  for(let y=0;y<8;y++)for(let x=0;x<8;x++)s+=`<rect x="${x*100}" y="${y*100}" width="100" height="100" style="fill:var(--${(x+y)%2?'sqd':'sql'})"/>`;
  if(lm)for(const q of [lm.slice(0,2),lm.slice(2,4)]){const [x,y]=xy(q.charCodeAt(0)-97,8-q[1]);s+=`<rect x="${x*100}" y="${y*100}" width="100" height="100" fill="#3ecf78" opacity=".75"/>`}
  fen.split(' ')[0].split('/').forEach((row,y)=>{let x=0;for(const c of row){if(c>='1'&&c<='8'){x+=+c;continue}
    if(!/[pnbrqk]/i.test(c))continue;const [a,b]=xy(x,y);s+=`<use href="#${c.toLowerCase()}" class="${c<'a'?'w':'b'}" x="${a*100}" y="${b*100}" width="100" height="100"/>`;x++}});
  svg.innerHTML=s;
}

// Pieces on the board and plies since the last capture or pawn move, as one line
function material(fen){
  const parts=fen.split(' '),count={};for(const c of parts[0])count[c]=(count[c]??0)+1;
  const names=T({q:['Dame','Damen'],r:['Turm','Türme'],b:['Läufer','Läufer'],n:['Springer','Springer'],p:['Bauer','Bauern']},{q:['queen','queens'],r:['rook','rooks'],b:['bishop','bishops'],n:['knight','knights'],p:['pawn','pawns']}),worth={q:9,r:5,b:3,n:3,p:1};
  let diff=0;const more=[[],[]];
  for(const k of 'qrbnp'){const d=(count[k.toUpperCase()]??0)-(count[k]??0);diff+=d*worth[k];if(d)more[d>0?0:1].push(Math.abs(d)+' '+names[k][Math.abs(d)>1?1:0])}
  const has=T(['Weiß','Schwarz'],['White','Black']).map((c,i)=>more[i].length?T(`${c} hat ${more[i].join(' und ')} mehr`,`${c} is up ${more[i].join(' and ')}`):null).filter(Boolean);
  const text=has.length?`Material: ${has.join(', ')}${diff?` (${diff>0?T('Weiß','White'):T('Schwarz','Black')} +${Math.abs(diff)})`:T(' (Wert gleich)',' (equal value)')}`:T('Material gleich','Material equal');
  const half=Number(parts[4]??0);
  return text+T(` · 50-Züge-Zähler: ${Math.floor(half/2)} von 50`,` · fifty-move counter: ${Math.floor(half/2)} of 50`);
}
const pgnLink=(run,n,text)=>{const a=el('a',text);a.href=`api/pgn?run=${encodeURIComponent(run)}`+(n==null?'':`&n=${n}`);a.download='';return a};

const open=new Set();
// Durations read the same everywhere: days, hours and minutes; hours and minutes without a whole day
const duration=m=>{if(m==null)return null;m=Math.round(m);const d=Math.floor(m/1440),h=Math.floor(m/60)%24,r=m%60;
  return [d?d+' '+(d===1?T('Tag','day'):T('Tage','days')):'',d||h?h+T(' Std.',' h'):'',r+T(' Min.',' min')].filter(Boolean).join(' ')};
const kinds=T({time:'Zeitüberschreitung',crash:'Absturz oder Verbindungsabbruch',stall:'Hänger',illegal:'Illegaler Zug'},{time:'Time forfeit',crash:'Crash or disconnect',stall:'Hang',illegal:'Illegal move'});

function warnings(run){
  const p=run.problems;if(!p)return null;
  if(!p.checked)return el('p',T('Zeitüberschreitungen, Abstürze, illegale Züge: nicht verfügbar, das Protokoll dieses Laufs fehlt oder ist leer.','Time forfeits, crashes, illegal moves: not available, the log of this run is missing or empty.'),'tiny');
  if(!p.list.length){
    const clean=el('div',null,'sec clean'),text=el('p',T('Alles sauber','All clean'));
    text.append(el('small',T('Keine Zeitüberschreitung, kein Absturz, kein illegaler Zug im Protokoll.','No time forfeit, no crash, no illegal move in the log.')));
    clean.append(el('span','✓','tick'),text);return clean;
  }
  const box=el('div',null,'warn');box.setAttribute('role','alert');
  box.append(el('b',T('⚠ Achtung: Partien sind nicht sauber zu Ende gegangen','⚠ Warning: games did not end properly')));
  for(const x of p.list){const q=el('p',`${kinds[x.kind]??x.kind}: ${x.count}× ${T('bei „','for "')}`);q.append(kp(x.engine),T('“','"'));box.append(q)}
  return box;
}

// series: [[x,value,error?]]; rules: horizontal lines [value,label]
function chart(title,series,rules,unit=T('Partie','Game'),names,dots=[]){
  const box=el('div'),h=el('h4',title);box.append(h);
  if(series.length<2){box.append(el('p',T('Noch nicht verfügbar (zu wenige Zwischenstände).','Not available yet (too few intermediate results).'),'tiny'));return box}
  const all=series.map(s=>s[1]).concat(rules.map(r=>r[0]),dots.map(d=>d[1]));
  let lo=Math.min(...all),hi=Math.max(...all);const pad=(hi-lo||1)*.1;lo-=pad;hi+=pad;
  const last=series[series.length-1][0],first=series[0][0],x=v=>(v-first)/(last-first||1)*600,y=v=>160-(v-lo)/(hi-lo)*160;
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('class','curve');svg.setAttribute('viewBox','0 0 600 160');svg.setAttribute('preserveAspectRatio','none');
  const clip=v=>Math.max(0,Math.min(160,y(v)));
  let s='';
  if(series[0][2]!=null)s+=`<polygon points="${series.map(p=>`${x(p[0])},${clip(p[1]+p[2])}`).concat([...series].reverse().map(p=>`${x(p[0])},${clip(p[1]-p[2])}`)).join(' ')}"/>`;
  for(const [u,v] of dots)s+=`<line class="tried" x1="${x(u)}" x2="${x(u)}" y1="${y(v)}" y2="${y(v)}"/>`;
  for(const [v] of rules)s+=`<line class="rule" x1="0" x2="600" y1="${y(v)}" y2="${y(v)}"/>`;
  s+=`<polyline points="${series.map(p=>`${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join(' ')}"/>`;
  svg.innerHTML=s;box.append(svg);
  const end=el('div',null,'ends');end.append(el('span',names?names[0]:`${unit} ${first}`),el('span',rules.map(r=>r[1]+' '+num(r[0],2)).join(' · ')),el('span',`${names?names[1]:unit+' '+last}${names?.[2]?'':': '+num(series[series.length-1][1],2)}`));
  box.append(end);return box;
}

function bars(items){
  const max=Math.max(1,...items.map(i=>i[1])),box=el('div',null,'bars');
  for(const [label,v] of items){const b=el('i');b.style.width=(v/max*100)+'%';const track=el('span');track.append(b);box.append(el('span',label),track,el('span',v.toLocaleString(LOCALE)))}
  return box;
}

function codeLink(run){
  const hand=explain(run).code,c=hand??run.code,hex=/^[0-9a-f]{7,40}$/;
  if(!c||!hex.test(c.base)||!hex.test(c.new))return el('p',T('Geprüfter Code (Commit): nicht verfügbar, beim Lauf nicht gespeichert.','Tested code (commit): not available, not stored with the run.'),'tiny');
  const p=el('p',T('Geprüfter Code: ','Tested code: ')),a=el('a',T(`Vergleich ${c.base.slice(0,7)} → ${c.new.slice(0,7)} auf GitHub`,`Compare ${c.base.slice(0,7)} → ${c.new.slice(0,7)} on GitHub`));
  a.href=`${REPOSITORY}/compare/${c.base}...${c.new}`;a.target='_blank';a.rel='noopener';
  p.append(a,el('span',hand?T(' (Commits von Hand hinterlegt)',' (commits entered by hand)'):T(` (Stand der Arbeitsordner beim Start${c.dirty?', mit nicht übernommenen Änderungen':''})`,` (state of the working folders at the start${c.dirty?', with uncommitted changes':''})`),'tiny'));return p;
}

function more(run){
  const d=el('details',null,'toggle'),key=run.id;d.open=open.has(key);
  d.append(el('summary',T('Mehr Zahlen: Tempo, Partiepaare, Verlauf, Bedingungen, Aufschlüsselung','More figures: speed, game pairs, course, conditions, breakdown')));
  const fill=()=>{
    if(d.children.length>1)return;
    const s=run.stats,pace=run.pace??{},b=run.breakdown;
    const dl=el('dl',null,'nums');
    const left=pace.remaining_minutes!=null?(pace.at_latest?T('spätestens ','at the latest '):'')+duration(pace.remaining_minutes):null;
    for(const [k,v] of [[T('Partien je Minute','Games per minute'),pace.per_minute==null?T('nicht verfügbar','not available'):num(pace.per_minute)],
      [run.sprt?T('Ende spätestens (Partiegrenze)','End at the latest (game limit)'):T('Voraussichtliches Ende','Expected end'),pace.end?when(pace.end):run.running?T('nicht verfügbar','not available'):'–'],
      [T('Restzeit','Time left'),left??(run.running?T('nicht verfügbar','not available'):'–')],
      [T('LOS (Wahrsch. besser)','LOS (likely better)'),s.los==null?'–':num(s.los)+' %'],[T('Remisquote','Draw ratio'),s.draw_ratio==null?'–':num(s.draw_ratio)+' %']]){const c=el('div');c.append(el('dt',k),el('dd',v));dl.append(c)}
    d.append(dl);
    if(pace.basis)d.append(el('p',T('Tempo berechnet aus: ','Speed calculated from: ')+pace.basis+'.','tiny'));
    d.append(chart(T('Elo-Verlauf (mit 95-%-Bereich)','Elo over time (with 95 % range)'),run.history.elo,[[0,T('Null','Zero')]]));
    if(run.opponents?.length)d.append(el('h4',T('Je Gegner','Per opponent')),table(T(['Gegner','Partien','Siege','Remis','Niederlagen','Punkte'],['Opponent','Games','Wins','Draws','Losses','Score']),run.opponents.map(o=>[kp(o[0]),...o.slice(1,5),num(o[5])+' %'])));
    if(run.search?.length){
      d.append(el('h4',T('Suche je Version','Search per version')),table(T(['Programm','Tiefe je Zug','Zeit je Zug','Knoten je Sekunde','Züge','Latenz (Mittel / höchste)','Kleinste Restzeit'],['Program','Depth per move','Time per move','Nodes per second','Moves','Latency (mean / most)','Smallest time left']),run.search.map(e=>[kp(e.engine),num(e.depth),num(e.time,2)+' s',e.nps==null?'–':rate(e.nps).replace(T(' Knoten/s',' nodes/s'),''),e.moves.toLocaleString(LOCALE),e.latency_ms==null?'–':e.latency_ms+' / '+e.max_latency_ms+' ms',e.time_left==null?'–':num(e.time_left,2)+' s'])),
        el('p',T('Mittel über alle beendeten Partien dieses Tests, ohne Buchzüge.','Mean over all finished games of this test, without book moves.'),'tiny'));
    }
    d.append(el('h4',T('Testbedingungen','Test conditions')),run.conditions.length?table(['',''],run.conditions):el('p',T('Nicht gespeichert.','Not stored.')),codeLink(run));
    d.append(el('h4',T(`Nach Farbe („${b.engine??'?'}“)`,`By colour ("${b.engine??'?'}")`)),table(T(['Farbe','Siege','Remis','Niederlagen','Punkte'],['Colour','Wins','Draws','Losses','Score']),['white','black'].map(c=>{const [w,dr,l]=b.color[c],n=w+dr+l;return[c==='white'?T('Weiß','White'):T('Schwarz','Black'),w,dr,l,n?num((w+dr/2)/n*100)+' %':'–']})));
    d.append(el('h4',T('Nach Eröffnung','By opening')));
    if(b.openings){d.append(table(T(['Eröffnung','Partien','Punkte'],['Opening','Games','Score']),b.openings.map(o=>[o.name,o.games,num(o.score)+' %'])));d.append(el('p',T(`Die häufigsten ${b.openings.length} von ${b.openings_total} Eröffnungen.`,`The ${b.openings.length} most frequent of ${b.openings_total} openings.`),'tiny'))}
    else d.append(el('p',T('Nicht verfügbar: Die Partien dieses Laufs enthalten keine Eröffnungsnamen.','Not available: the games of this run have no opening names.'),'tiny'));
    if(b.how?.length)d.append(el('h4',T('Wie die Partien endeten','How the games ended')),bars(b.how));
    d.append(el('h4',T('Partielänge (Züge)','Game length (moves)')));
    if(b.length)d.append(el('p',T(`Im Mittel ${num(b.length.mean)}, kürzeste ${b.length.min}, längste ${b.length.max}.`,`Mean ${num(b.length.mean)}, shortest ${b.length.min}, longest ${b.length.max}.`)),bars(b.length.bins));
  };
  if(d.open)fill();
  d.ontoggle=()=>{if(d.open){open.add(key);fill()}else open.delete(key)};
  return d;
}

let shownRun=null;
async function loadArchive(){
  const b=$('loadarchive'),box=$('archive');b.disabled=true;b.textContent=T('Lade …','Loading …');
  try{
    const {runs}=await(await fetch(api('archive'))).json();
    const rows=runs.map(r=>{
      const open=el('button',r.title??r.id,'link');if(!r.title)asis(open);open.type='button';open.onclick=()=>openRun(r.id);
      const date=new Date(r.changed*1000).toLocaleDateString(LOCALE);
      if(r.pending)return[date,kp(r.id),T('wird nach der Tempomessung berechnet','calculated after the speed measurement'),'','',''];
      const s=r.stats,llr=r.sprt?.llr;
      return[date,open,String(s.games),`${s.wins} / ${s.draws} / ${s.losses}`,s.elo==null?'–':`${signed(s.elo)} ± ${num(s.error)}`,
        /spsa/i.test(r.id)?T('Abstimmung (SPSA)','Tuning (SPSA)'):!r.sprt?T('kein SPRT','no SPRT'):llr==null?T('SPRT ohne LLR','SPRT without LLR'):llr>=r.sprt.upper?T('angenommen','accepted'):llr<=r.sprt.lower?T('abgelehnt','rejected'):T('ohne Entscheidung','no decision')];
    });
    box.replaceChildren(table(T(['Letzte Partie','Test','Partien','S / R / N','Elo','Ergebnis'],['Latest game','Test','Games','W / D / L','Elo','Result']),rows),el('p',T('Alle Tests, deren Partien noch im Testordner liegen. Gelöschte Ordner sind nicht verfügbar. Bei Parameter-Abstimmungen (SPSA) sagt Elo nichts über eine Änderung.','All tests whose games are still in the test folder. Deleted folders are not available. For parameter tunings (SPSA) Elo says nothing about a change.'),'tiny'));
    b.textContent=T('Archiv neu laden','Reload archive');
  }catch(e){b.textContent=T('Archiv laden (letzter Versuch fehlgeschlagen)','Load archive (last attempt failed)')}
  b.disabled=false;
}
// ME-857: one line per test, running ones first, as on OpenBench
let denseRows=null,denseGo=[],denseAt=0,denseShown='',denseLoad=Promise.resolve();
async function dense(){
  if(!state||$('v-queue').hidden)return;
  if(Date.now()-denseAt>20000){
    denseAt=Date.now();
    denseLoad=fetch(api('archive'),{cache:'no-store'}).then(r=>r.json()).then(d=>{denseRows=d.runs;denseGo=(d.go??[]).map(r=>({...r,go:true}))},()=>{denseAt=0});
  }
  await denseLoad;
  if(!denseRows)return;
  const live=new Map(state.runs.map(r=>[r.id,r])),goLive=new Set(state.go.filter(r=>r.running).map(r=>r.id)),game=document.body.dataset.game;
  const rows=[...denseRows,...denseGo].filter(r=>!/fehlstart/i.test(r.id)&&(!game||!!r.go===(game==='go'))).map(r=>{if(r.go)return{...r,running:goLive.has(r.id)};const now=live.get(r.id);return now?{...r,engines:now.engines??r.engines,played:now.played,stats:now.stats,sprt:now.sprt,running:now.running,code:now.code??r.code}:r})
    .sort((a,b)=>!!b.running-!!a.running||b.changed-a.changed);
  // ME-889: narrowed by result and by a search, then paged
  const search=$('densesearch').value.trim().toLocaleLowerCase(LOCALE);
  const found=rows.filter(r=>(!denseKind||denseTone(r)===denseKind)&&(!search||[r.title,r.id,r.code?.base,r.code?.new,new Date(r.changed*1000).toLocaleDateString(LOCALE,{day:'2-digit',month:'2-digit',year:'numeric'})].join(' ').toLocaleLowerCase(LOCALE).includes(search)));
  const size=denseSize||Math.max(1,found.length),pages=Math.max(1,Math.ceil(found.length/size));densePage=Math.min(densePage,pages-1);
  const shown=found.slice(densePage*size,(densePage+1)*size);
  const key=JSON.stringify([denseKind,search,denseSize,densePage,found.length,shown.map(r=>[r.id,r.running,r.pending,r.title,r.stats?.games,r.played,r.sprt?.llr])]);
  if(key===denseShown)return;denseShown=key;
  $('densesec').hidden=!rows.length;
  $('dense').replaceChildren(...shown.length?shown.map(denseRow):[el('p',T('Kein Test passt zur Auswahl.','No test matches.'))]);
  for(const b of $('densekinds').children)b.setAttribute('aria-pressed',String(b.value===denseKind));
  $('densecount').textContent=found.length===rows.length?T(`${rows.length} Tests`,`${rows.length} tests`):T(`${found.length} von ${rows.length} Tests`,`${found.length} of ${rows.length} tests`);
  densePer.draw();$('densepages').hidden=found.length<=Math.min(denseSize||10,10);
  $('denseback').hidden=$('densenext').hidden=$('densepage').hidden=pages<2;$('densepage').textContent=T(`Seite ${densePage+1} von ${pages}`,`Page ${densePage+1} of ${pages}`);
  $('denseback').disabled=!densePage;$('densenext').disabled=densePage>=pages-1;
}
// Tests a page, 0 = all; the choice is kept in the browser
const DENSE_SIZES=[5,10,25,50,100,0];let denseSize=10,denseKind='',densePage=0;
try{const kept=localStorage.getItem('densesize');if(kept!==null&&DENSE_SIZES.includes(+kept))denseSize=+kept}catch(e){}
// What the colour of a line says: running, passed (green), failed (red) or still open
function denseTone(r){
  const s=r.stats,p=r.sprt,spsa=/spsa/i.test(r.id),llr=p?.llr;
  if(r.running)return'running';
  if(r.pending||spsa)return'open';
  if(p)return llr==null?'open':llr>=p.upper?'passed':llr<=p.lower?'failed':'open';
  return s.elo==null?'open':s.elo-s.error>0?'passed':s.elo+s.error<0?'failed':'open';
}
for(const [value,name] of [['',T('Alle','All')],['running',T('Läuft','Running')],['passed',T('Angenommen','Accepted')],['failed',T('Abgelehnt','Rejected')],['open',T('Offen','Open')]]){
  const b=el('button',name);b.type='button';b.value=value;b.setAttribute('aria-pressed',String(!value));
  b.onclick=()=>{denseKind=value;densePage=0;dense()};$('densekinds').append(b);
}
const densePer=Parts.chooser(()=>denseSize,size=>{denseSize=size;densePage=0;try{localStorage.setItem('densesize',size)}catch(e){}dense()});
densePer.querySelector('.sizes').id='densesizes';$('densepages').append(densePer);
$('densesearch').placeholder=T('Suchen','Search');$('densesearch').setAttribute('aria-label',T('Tests durchsuchen','Search the tests'));
$('densesearch').oninput=()=>{densePage=0;dense()};
$('denseback').textContent=T('‹ Zurück','‹ Back');$('densenext').textContent=T('Weiter ›','Next ›');
for(const [id,step] of [['denseback',-1],['densenext',1]])$(id).onclick=()=>{densePage+=step;dense().then(()=>$('densesec').scrollIntoView())};
function denseRow(r){
  const row=el('div',null,'drow'),result=el('div',null,'dres'),name=el('div'),facts=el('div',null,'dfacts');
  const s=r.stats,p=r.sprt,spsa=/spsa/i.test(r.id),llr=p?.llr;
  if(r.pending)result.append(el('b','–'),el('small',T('wird berechnet','being calculated')));
  else if(p&&!spsa){
    result.append(el('b','LLR '+(llr==null?'–':num(llr,2))),el('small',`(${num(p.lower,2)} · ${num(p.upper,2)}) [${num(p.elo0,0)}, ${num(p.elo1,0)}]`));
  }else{
    result.append(el('b',spsa?'SPSA':s.elo==null?'–':signed(s.elo)),el('small',spsa?T('Abstimmung','tuning'):s.elo==null?'':'Elo ± '+num(s.error)));
  }
  row.classList.add(denseTone(r));
  const open=el('button',r.title??r.id,'link');if(!r.title)asis(open);open.type='button';
  // A Go match has no page of its own for old runs: its games are replayed
  open.onclick=()=>{if(r.running)return goView('now',$('runs'));
    if(r.go){sources();$('source').value=r.id;games();return goView('games',$('replay'))}
    goView('results',$('archiverun'));openRun(r.id)};
  name.append(open);if(r.running)name.append(el('span',T('läuft','running'),'badge'));
  const sub=el('small',new Date(r.changed*1000).toLocaleDateString(LOCALE,{day:'2-digit',month:'2-digit'}));
  const c=r.code,hex=/^[0-9a-f]{7,40}$/;
  if(c&&hex.test(c.base)&&hex.test(c.new)){const a=el('a',`${c.base.slice(0,7)} → ${c.new.slice(0,7)}`);a.href=`${REPOSITORY}/compare/${c.base}...${c.new}`;a.target='_blank';a.rel='noopener';asis(a);sub.append(' · ',a)}
  if(r.go){const clock=goClock(r);sub.append(` · ${goName(r)}${clock?' · '+clock:''}`)}
  const t=r.timing;if(t?.base!=null)sub.append(` · ${t.base.toLocaleString(LOCALE)} + ${(t.inc??0).toLocaleString(LOCALE)} s`);
  name.append(sub);
  if(!r.pending){
    // three or more programs: no result of one side, and the games are counted apart
    const multi=!r.go&&r.engines?.length>2,games=multi?r.played:s.games;
    if(games!=null)facts.append(el('span',`${T('Partien','Games')} ${num(games,0)}${r.total?' / '+num(r.total,0):''}`));
    if(!multi&&s.wins!=null)facts.append(el('span',`${T('S','W')} ${num(s.wins,0)} · ${T('R','D')} ${num(s.draws,0)} · ${T('N','L')} ${num(s.losses,0)}`));
    if(!multi&&s.penta)facts.append(el('span',`${T('Paare','Pairs')} [${s.penta.join(', ')}]`));
  }
  row.append(result,name,facts);return row;
}
async function openRun(id){
  const r=await fetch(api('run','id='+encodeURIComponent(id)));if(!r.ok)return;
  shownRun=await r.json();open.add(shownRun.id);
  $('archiverun').replaceChildren(runCard(shownRun));sources();$('archiverun').scrollIntoView();
}

// points: [{ply,score|mate}] from White's view; the scale ends at ±6 pawns. With first (did White make the
// first move?) the two programs get a line each, and moves where their scores differ by 1.5 are marked.
// pick(ply): a click chooses the move.
function curve(svg,points,plies,mark,first,pick){
  if(!points.length){svg.innerHTML='';return}
  const max=Math.max(plies,2),x=p=>p/max*600,y=v=>80-Math.max(-6,Math.min(6,v))*13;
  const value=p=>p.mate!=null?(p.mate<0?-6:6):p.score;
  const line=(list,cls)=>`<polyline class="${cls}" points="${list.map(p=>`${x(p.ply).toFixed(1)},${y(value(p)).toFixed(1)}`).join(' ')}"/>`;
  let s='<line x1="0" x2="600" y1="80" y2="80"/>';
  if(first==null)s+=line(points,'');
  else{
    const white=p=>(p.ply%2===1)===first;
    for(let i=1;i<points.length;i++){const a=points[i-1],b=points[i];
      if(b.ply-a.ply===1&&Math.abs(Math.max(-6,Math.min(6,value(a)))-Math.max(-6,Math.min(6,value(b))))>=1.5)s+=`<line class="split" x1="${x(b.ply)}" x2="${x(b.ply)}" y1="${y(value(a))}" y2="${y(value(b))}"/>`}
    s+=line(points.filter(white),'w')+line(points.filter(p=>!white(p)),'b');
  }
  svg.innerHTML=s+(mark!=null?`<line class="at" x1="${x(mark)}" x2="${x(mark)}" y1="0" y2="160"/>`:'');
  svg.onclick=pick?e=>{const r=svg.getBoundingClientRect();pick(Math.round((e.clientX-r.left)/r.width*max))}:null;
}

const clock=s=>s==null?'':`${s>=3600?Math.floor(s/3600)+':':''}${String(Math.floor(s/60)%60).padStart(2,'0')}:${String(Math.floor(s%60)).padStart(2,'0')}`;
function player(node,colour,name,extra,time,turn){
  node.dataset.colour=colour;asis(node.children[0]);
  // a limited strength is written as "@ 1600", so that it fits next to the clock
  node.children[0].textContent=(name??'').replace(/ UCI_LimitStrength=true UCI_Elo=(\d+)/,' @ $1');node.children[0].title=name??'';node.children[1].textContent=[colour==='white'?T('Weiß','White'):T('Schwarz','Black'),extra].filter(Boolean).join(' · ');node.children[2].textContent=clock(time);
  node.classList.toggle('turn',!!turn);
}

function moveList(ol,plies,current,pick){
  const near=ol.scrollHeight-ol.scrollTop-ol.clientHeight<40,pos=ol.scrollTop;
  ol.replaceChildren();
  for(let i=1;i<plies.length;i++){
    // one item per move number, so that a line never ends between the number and its move
    if(i%2){ol.append(el('li'));ol.lastChild.append(el('span',(i+1)/2+'.'))}
    const b=el(pick?'button':'span',plies[i].san);
    if(!pick&&i===plies.length-1)b.className='last';
    if(pick){b.type='button';b.onclick=()=>pick(i);b.setAttribute('aria-current',i===current)}
    ol.lastChild.append(b);
  }
  ol.scrollTop=!pick&&near?ol.scrollHeight:pos;
}

const reasons=T({mate:'Matt',resign:'Aufgabe',outoftime:'Zeit abgelaufen',timeout:'Partie verlassen',stalemate:'Patt',draw:'Remis',aborted:'abgebrochen'},{mate:'mate',resign:'resignation',outoftime:'out of time',timeout:'left the game',stalemate:'stalemate',draw:'draw',aborted:'aborted'});
function clocks(){
  const g=state?.bot;if(!g)return;
  const flip=g.own==='black',last=g.plies[g.plies.length-1],turn=last.fen.split(' ')[1];
  for(const [node,colour] of [[$('bottom'),flip?'black':'white'],[$('top'),flip?'white':'black']]){
    const p=g.players[colour],c=colour[0];
    let t=g.clock[c];
    if(!g.over&&turn===c&&g.plies.length>2)t=Math.max(0,t-g.clock.age-(Date.now()-got)/1000);
    player(node,colour,(p.title?p.title+' ':'')+(p.name??'?'),p.rating,t,!g.over&&turn===c);
  }
}
let played;
// WATCH-62: on a wide screen the game stands across both columns, below them, folded open or closed
const wide=matchMedia('(min-width:901px)');
function place(){
  const card=$('botsec'),machine=$('machinefold').closest('section'),home=document.querySelector('#v-now .home'),full=wide.matches;
  if(full===(card.parentNode===home))return;
  const [left,right]=home.querySelectorAll(':scope>.col');
  // WATCH-74: on a wide screen the test computer stands below the running test
  if(full){left.append(machine);home.append(card)}else{left.append(card);right.append(machine)}
}
wide.addEventListener('change',place);place();
// WATCH-74: the lists beside the running test are as long as it takes for both sides to end level
const LEAST=3,lists={next:[],last:[],events:[],lastLeast:LEAST,nextMore:null,lastMore:null};
function shownLists(n){
  $('nextlist').replaceChildren(...lists.next.slice(0,n.next),...lists.nextMore?[lists.nextMore]:[]);
  $('lastlist').replaceChildren(...lists.last.slice(0,n.last),...lists.lastMore?[lists.lastMore]:[]);
  $('events').replaceChildren(...lists.events.slice(0,n.events));
}
function fit(){
  const cols=document.querySelectorAll('#v-now .home>.col'),shown=cols[0].offsetWidth>0;
  for(const c of cols)for(const s of c.children)s.style.minHeight='';
  // one below the other on a narrow screen: nothing to level, all messages
  const n={next:LEAST,last:lists.lastLeast,events:shown&&wide.matches?LEAST:lists.events.length};
  shownLists(n);
  if(!shown||!wide.matches)return;
  const height=c=>c.offsetHeight,open=new Set(['next','last','events'].filter(k=>lists[k].length>n[k]));
  while(open.size&&height(cols[1])<height(cols[0]))for(const k of [...open]){
    n[k]++;shownLists(n);
    if(height(cols[1])>height(cols[0])){n[k]--;shownLists(n);open.delete(k)}
    else if(n[k]>=lists[k].length)open.delete(k);
  }
  // what is left, less than one line: the last box of the shorter side is drawn down
  // on the right a list takes it, not a box with one figure such as the strength
  const gap=height(cols[0])-height(cols[1]),short=cols[gap>0?1:0],boxes=[...short.children].reverse().filter(e=>e.offsetHeight);
  const box=(gap>0&&boxes.find(e=>['eventsec','lastsec','nextsec'].includes(e.id)))||boxes[0];
  if(gap&&box)box.style.minHeight=box.offsetHeight+Math.abs(gap)+'px';
}
// folding something open or shut on the left changes the lists at once
new ResizeObserver(()=>fit()).observe(document.querySelector('#v-now .home>.col'));
document.querySelector('#v-now .home>.col').addEventListener('toggle',()=>fit(),true);
function bot(){
  const g=state.bot,s=$('botstate');
  $('botsec').hidden=!state.has_bot;
  const playing=!!state.bot&&!state.bot.over;
  if(playing!==played){played=playing;$('botfold').open=playing}
  $('bothead').textContent=g&&!g.over?T('Laufende Partie auf Lichess','Current game on Lichess'):T('Letzte Partie auf Lichess','Last game on Lichess');
  if(!g){s.textContent=T('Zurzeit ist keine Partie im Protokoll des Bots.','There is no game in the log of the bot at the moment.');s.classList.remove('on');board($('lboard'),START);return}
  const last=g.plies[g.plies.length-1];
  board($('lboard'),last.fen,last.lm,g.own==='black');clocks();$('lmaterial').textContent=material(last.fen);
  s.classList.toggle('on',!g.over);
  const result=g.winner?(g.winner==='white'?'1-0':'0-1'):g.status==='aborted'?'':'½-½';
  s.textContent=g.over?`${T('Letzte Partie','Last game')}: ${result} (${reasons[g.status]??g.status??T('beendet','finished')})`:T(`${NAME} spielt gerade`,`${NAME} is playing`);
  const kind={bullet:'Bullet',blitz:'Blitz',rapid:T('Schnellschach','Rapid')}[g.speed]??g.speed??'';
  $('botinfo').replaceChildren(`${kind} ${g.tc[0]/60}+${g.tc[1]} · ${g.rated?T('gewertet','rated'):T('ungewertet','casual')} · ${T('letzter Zug','last move')}: `,last.san?kp(last.san):T('noch keiner','none yet'));
  const i=g.search??{},ev=i.evaluation;
  const fields=[[T(`Bewertung (${NAME})`,`Score (${NAME})`),ev==null?null:ev.startsWith('#')?T('Matt ','Mate ')+ev.slice(1):signed(+ev,2)],[T('Suchtiefe','Depth'),i.depth],[T('Knoten','Nodes'),i.nodes?.replace('.',T(',','.')).replace(/ ?K$/,T(' Tsd.',' k')).replace(/ ?M$/,T(' Mio.',' M'))],[T('Knoten je Sekunde','Nodes per second'),i.speed?.replace('nps','').replace('.',T(',','.')).replace(/ ?K$/,T(' Tsd.',' k')).replace(/ ?M$/,T(' Mio.',' M'))]];
  $('search').replaceChildren(...fields.map(([k,v])=>{const d=el('div');d.append(el('dt',k),el('dd',v??'–'));return d}));
  $('pv').replaceChildren(i.pv?kp(i.pv):'–');
  curve($('botcurve'),g.curve,g.plies.length-1);
  moveList($('botmoves'),g.plies);
}

function explain(run){
  const entry=state.queue?.items?.find(q=>q.folder&&(run.id===q.folder||run.id.startsWith(q.folder+'/')));
  if(entry)return entry;
  if(run.title)return{title:run.title,text:run.text??''};
  if(run.sprt)return{title:run.id.split('/').pop(),text:run.new===run.base?T(`Geprüft wird eine Änderung: das neue Programm („new“) gegen das Vergleichsprogramm („base“), beide melden sich als ${run.new}.`,`A change is tested: the new program ("new") against the base program ("base"), both report as ${run.new}.`):T(`Geprüft wird, ob „${run.new}“ stärker ist als „${run.base}“.`,`Tests whether "${run.new}" is stronger than "${run.base}".`)};
  return{title:run.id,text:T(`Vergleich „${run.engines.join('“ gegen „')}“. Keine Beschreibung hinterlegt.`,`"${run.engines.join('" against "')}". No description stored.`)};
}
// WATCH-70: the verdict of a test as a short headline with a badge, the explanation small below it
function verdict(run){
  const s=run.stats,p=run.sprt,a=run.engines[0];
  const badge=run.running?T('Zwischenstand','So far'):T('Endstand','Final');
  if(/spsa/i.test(run.id))return{head:T('Parameter-Abstimmung (SPSA)','Parameter tuning (SPSA)'),text:T('Die Partien vergleichen keine feste Änderung.','The games do not compare a fixed change.')};
  if(p){
    const decided=T('Entschieden','Decided');
    if(p.llr!=null&&p.llr>=p.upper)return{tone:'up',badge:decided,head:T('▲ Die Änderung ist angenommen','▲ The change is accepted'),text:T(`Mehr als ${signed(p.elo0,0)} Elo.`,`More than ${signed(p.elo0,0)} Elo.`)};
    if(p.llr!=null&&p.llr<=p.lower)return{tone:'down',badge:decided,head:T('▼ Die Änderung ist abgelehnt','▼ The change is rejected'),text:T(`Kein Hinweis auf ${signed(p.elo1,0)} Elo.`,`No sign of ${signed(p.elo1,0)} Elo.`)};
    return run.running?{badge,head:T('Noch nicht entschieden','Not decided yet'),text:T('Der Test läuft weiter.','The test goes on.')}
      :{badge,head:T('Ohne Entscheidung','No decision'),text:T('Beendet oder angehalten.','Ended or stopped.')};
  }
  const fixed=T('Feste Partienzahl, kein SPRT.','Fixed number of games, no SPRT.');
  if(s.elo==null)return{badge,head:T('Noch zu wenige Partien','Too few games yet'),text:fixed};
  if(Math.abs(s.elo)>s.error)return{badge,tone:s.elo>0?'up':'down',head:s.elo>0?T(`▲ „${a}“ ist stärker`,`▲ "${a}" is stronger`):T(`▼ „${a}“ ist schwächer`,`▼ "${a}" is weaker`),
    text:T('Der Abstand ist größer als die Unsicherheit. ','The gap is larger than the uncertainty. ')+fixed};
  return{badge,head:T('Noch kein sicherer Unterschied','No certain difference yet'),text:fixed};
}
// the box with that verdict; the expected end of a running test stands below a line
function verdictBox(v,end){
  const box=el('div',null,'verdict'+(v.tone?' '+v.tone:'')),top=el('p',null,'head');
  top.append(el('b',v.head));if(v.badge)top.append(el('span',v.badge,'badge off'));
  box.append(top);if(v.text)box.append(el('p',v.text,'why'));
  if(end){const p=el('p',end[0]+': ','why end');p.append(el('b',end[1]));box.append(p)}
  return box;
}
const value=s=>s.mate!=null?T('Matt in ','mate in ')+Math.abs(s.mate)+(s.mate<0?T(' (gegen sich)',' (against itself)'):''):s.score!=null?signed(s.score,2):'–';
const rate=v=>v==null?'':v>=1e6?num(v/1e6)+T(' Mio. Knoten/s',' M nodes/s'):num(v/1e3,0)+T(' Tsd. Knoten/s',' k nodes/s');
function liveGame(g){
  const card=el('div',null,'game'),svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('class','board');svg.setAttribute('viewBox','0 0 800 800');svg.setAttribute('role','img');svg.setAttribute('aria-label',T('Brett der Partie ','Board of game ')+g.number);
  board(svg,g.fen,g.lm);
  const bar=(colour,name)=>{
    const c=colour[0],node=el('div',null,'pl');node.append(el('b'),el('span'),el('time'));
    let t=g.clock[c];const turn=g.clock.turn===c;
    if(turn&&g.clock.age!=null&&t!=null)t=Math.max(0,t-g.clock.age-(Date.now()-got)/1000);
    player(node,colour,name,null,t,turn);return node;
  };
  const head=el('p',`${T('Partie','Game')} ${g.number}`,'strong');if(g.san)head.append(' · ',kp(Math.ceil(g.plies/2)+(g.plies%2?'. ':'… ')+g.san));
  // board and clocks, then everything about them: a game that runs alone sets the two side by side
  const front=el('div'),about=el('div');card.append(front,about);
  front.append(head,bar('black',g.black),svg,bar('white',g.white));about.append(el('p',material(g.fen),'tiny mat'));
  // the curve stands above the lines that come and go, at the same height in every card
  const chart=document.createElementNS('http://www.w3.org/2000/svg','svg');
  chart.setAttribute('class','curve');chart.setAttribute('viewBox','0 0 600 160');chart.setAttribute('preserveAspectRatio','none');
  curve(chart,g.curve,g.plies,null,(g.clock.turn!=='b')===(g.plies%2===0));about.append(chart);
  for(const [c,label] of [['w',T('Weiß','White')],['b',T('Schwarz','Black')]]){
    // both programs keep their two places, so that the card stays as high as it is
    const s=g.search[c];
    about.append(el('p',s?`${label}: ${value(s)} · ${T('Tiefe','depth')} ${s.depth??'–'}${s.nps?' · '+rate(s.nps):''}`:`${label}: –`,'line'),asis(el('p',s?.pv??'','pv')));
  }
  return card;
}
// From the drift of the LLR so far; only a rough guide, the LLR is a random walk
function forecast(run){
  const p=run.sprt,n=run.stats.games,llr=p?.llr,rate=run.pace?.per_minute;
  if(!run.running||llr==null||llr>=p.upper||llr<=p.lower)return null;
  if(n<200||Math.abs(llr)<0.3)return el('p',T('Voraussichtliches Ende: noch nicht abschätzbar, die Richtung ist zu unklar.','Expected end: cannot be estimated yet, the direction is too unclear.'),'tiny');
  const bound=llr>0?p.upper:p.lower,total=Math.round(n*bound/llr),word=llr>0?T('Annahme','acceptance'):T('Ablehnung','rejection');
  if(run.total&&total>run.total)return el('p',T(`Hochrechnung: Geht es so weiter, fällt bis zur Partiegrenze (${run.total}) keine Entscheidung.`,`Forecast: at this rate there is no decision up to the game limit (${run.total}).`));
  const minutes=rate?Math.round((total-n)/rate):null;
  const games=(Math.round(total/100)*100).toLocaleString(LOCALE);
  return el('p',T(`Hochrechnung: ${word} nach etwa ${games} Partien${minutes==null?'':`, also in etwa ${duration(minutes).replace(/\.$/,'')}`}. Grob, kann sich noch stark ändern.`,`Forecast: ${word} after about ${games} games${minutes==null?'':`, that is in about ${duration(minutes)}`}. Rough, may still change a lot.`));
}
// WATCH-71: the games in progress as a block with their number
function gamesBlock(count){
  const box=el('div',null,'sec'),head=el('p',T('Laufende Partien','Games in progress'),'sechead');
  head.append(el('span',String(count),'badge off'));box.append(head);return box;
}
function strikes(run){
  if(!run.striking?.length)return null;
  const d=el('details',null,'toggle'),key=run.id+' striking';d.open=open.has(key);d.ontoggle=()=>d.open?open.add(key):open.delete(key);
  d.append(el('summary',`${T('Auffällige Partien','Striking games')} (${run.striking.length})`));
  const list=table(T(['Partie','Paarung','Zug','Was auffällt'],['Game','Pairing','Move','What stands out']),run.striking.map(s=>{
    const b=el('button',String(s.n+1),'link');b.type='button';b.onclick=()=>show_game(run.id,s.n,s.ply);
    return[b,kp(`${s.white} – ${s.black} ${s.result}`),String(Math.ceil(s.ply/2)),s.why];
  }),'striking '+run.id);
  list.querySelector('table').classList.add('stack');d.append(list);return d;  // long engine names: blocks on a phone
}
async function show_game(id,n,ply){
  sources();$('source').value=id;games(true);
  const sel=$('pick');
  if(![...sel.options].some(o=>o.value===String(n)))sel.add(new Option(`${T('Partie','Game')} ${goSource(id)?n:n+1}`,n));
  sel.value=n;await load();if(game&&ply!=null)go(ply);goView('games',$('replay'));
}
function runCard(run){
    const e=explain(run),s=run.stats,d=el('article',null,'run'),h=el('h3',e.title);
    h.append(el('span',run.running?T('läuft','running'):T('beendet/angehalten','ended/stopped'),'badge'+(run.running?'':' off')));
    d.append(h,el('p',e.text),verdictBox(verdict(run),run.running&&run.pace?.end?[run.sprt?T('Ende spätestens','End at the latest'):T('Voraussichtliches Ende','Expected end'),when(run.pace.end)]:null));
    const p=run.sprt,left=run.pace?.remaining_minutes;
    d.append(...Parts.figures({sprt:p,llr:p?.llr,games:run.played??s.games,total:run.total,wdl:[s.wins,s.draws,s.losses],elo:s.elo,error:s.error,los:s.los,nelo:s.nelo,nerror:s.nelo_error,
      time:run.running?duration(left)??'–':null,timeLabel:p?T('Höchstens bis zur Partiegrenze','At most up to the game limit'):T('Restzeit','Time left'),
      timeNote:run.pace?.per_minute?num(run.pace.per_minute)+T(' Partien je Minute',' games per minute'):'',penta:s.penta,who:run.engines[0],curve:p?run.history.llr:null,key:'llr '+run.id}));
    const guess=p&&forecast(run);if(guess)d.append(guess);
    const warn=warnings(run);if(warn)d.append(warn);
    if(run.running){
      const block=gamesBlock(run.live.length);d.append(block);
      const shown=run.live.filter(g=>g.fen),hidden=run.live.filter(g=>!g.fen);
      if(shown.length){const grid=el('div',null,'games');for(const g of shown)grid.append(liveGame(g));
        block.append(grid,el('p',T('Bewertung aus Sicht der jeweiligen Seite, Kurve: oben gut für Weiß. Die Bretter werden etwa alle 3 Sekunden erneuert.','Score seen from the side to which it belongs; curve: up is good for White. The boards renew about every 3 seconds.'),'tiny'))}
      if(hidden.length){const ul=el('ul',null,'boards');
        for(const g of hidden){const li=el('li',`${T('Partie','Game')} ${g.number}: `);li.append(kp(`${g.white} – ${g.black}`));ul.append(li)}
        block.append(ul,el('p',T('Brett, Uhren und Bewertung dieser Partien sind nicht verfügbar: Der Lauf wurde ohne Live-Protokoll gestartet.','Board, clocks and score of these games are not available: the run was started without a live log.'),'tiny'))}
    }
    const notable=strikes(run);if(notable)d.append(notable);
    d.append(more(run));
    const dl_pgn=el('p',null,'tiny');dl_pgn.append(pgnLink(run.id,null,T('Alle Partien dieses Tests als PGN herunterladen','Download all games of this test as PGN')));d.append(dl_pgn);
    if(run.finished.length){const b=el('button',T('Letzte beendete Partie ansehen','Show the last finished game'),'btn');b.type='button';b.onclick=()=>{$('source').value=run.id;games();goView('games',$('replay'))};d.append(el('p'),b)}
    return d;
}
let progressed='';
// Finished Go matches with a verdict of the SPRT, oldest first, in the shape of the chess tests
function goDecided(){
  const all=new Map([...(state.go_last??[]),...(state.go??[]).filter(r=>!r.running)].map(r=>[r.id,r]));
  return[...all.values()].filter(r=>r.verdict==='H1'||r.verdict==='H0').sort((a,b)=>a.changed-b.changed)
    .map(r=>({id:r.id,title:r.title,date:r.changed,games:r.duel?.games??0,elo:r.duel?.elo??0,error:r.duel?.margin??0,verdict:r.verdict==='H1'?'angenommen':'abgelehnt'}));
}
function progress(){
  const go=!!state.go_only||document.body.dataset.game==='go',rows=go?goDecided():state.progress??[],ratings=go?state.go_board?.ratings:state.ratings;
  $('progresssec').hidden=!rows.length&&!ratings;
  const key=JSON.stringify([rows,ratings]);if(key===progressed)return;progressed=key;
  const passed=rows.filter(r=>r.verdict==='angenommen').length,total=rows.reduce((a,r)=>a+(r.verdict==='angenommen'?r.elo:0),0);
  $('progress').replaceChildren(
    ...rows.length?[el('p',T(`${signed(total,0)} Elo aus ${passed} angenommenen von ${rows.length} SPRT-Tests`,`${signed(total,0)} Elo from ${passed} accepted of ${rows.length} SPRT tests`),'strong'),...waterfall(rows),
      el('p',T('Die Summe ist eine Obergrenze: Ein angenommener SPRT überschätzt den Gewinn meist, und gegen die eigene Vorversion fallen die Werte höher aus als gegen fremde Programme. Gezählt sind nur Tests, deren Ordner noch da sind.','The sum is an upper limit: an accepted SPRT usually overstates the gain, and against the previous version the figures are higher than against other programs. Only tests whose folders are still there are counted.'),'tiny')]:[],
    ...ratings?Parts.rating(ratings):[]);
}
// WATCH-73: one line per test. A bar starts at the sum reached before it; only accepted tests add to the sum.
// rows: oldest first. Returns the chart, its buttons to page (newest page first) and the key to the marks
function waterfall(rows){
  let sum=0;const steps=rows.map(r=>{const from=sum;if(r.verdict==='angenommen')sum+=r.elo;return{r,from,to:sum}});
  const sums=[0,...steps.map(s=>s.to)];
  let lo=Math.min(...sums),hi=Math.max(...sums,lo+1);
  const rough=(hi-lo)/4,ten=10**Math.floor(Math.log10(rough)),step=ten*[1,2,2.5,5,10].find(f=>f*ten>=rough);
  lo=Math.floor(lo/step)*step;hi=Math.ceil(hi/step)*step;
  const ticks=[];for(let v=lo;v<=hi+step/2;v+=step)ticks.push(Math.round(v*100)/100);
  const x=v=>(v-lo)/(hi-lo)*100,digits=step<1?1:0;
  const mark=(tag,cls,left,width)=>{const e=el(tag,null,cls);e.style.left=left+'%';if(width!=null)e.style.width=width+'%';return e};
  const track=(...marks)=>{const t=el('span',null,'wtrack');t.append(...ticks.map(v=>mark('u',v?'':'zero',x(v))),...marks);t.setAttribute('aria-hidden','true');return t};
  const line=(cls,name,meta,bar,value)=>{const row=el('div',null,'wrow '+cls),who=el('span',null,'wname');who.append(name,el('small',meta));row.append(who,bar,el('span',value,'wvalue'));return row};
  const make=({r,from,to})=>{
    const counts=r.verdict==='angenommen',kind=counts?r.elo<0?'loss':'gain':r.verdict==='abgelehnt'?'rejected':'open';
    const bar=counts?mark('i','',x(Math.min(from,to)),Math.abs(x(to)-x(from))):mark('i','',x(to));
    const after=counts?el('em',num(to,0)):null;if(after){after.style.setProperty('--at',x(Math.max(from,to))+'%');after.title=T('Summe danach','Sum after it')}
    const word=counts?null:r.verdict==='abgelehnt'?T('abgelehnt','rejected'):T('ohne Entscheidung','no decision');
    const meta=[new Date(r.date*1000).toLocaleDateString(LOCALE),`${num(r.games,0)} ${T('Partien','games')}`,word].filter(Boolean).join(' · ');
    return line(kind,kp(r.title??r.id.split('/').pop()),meta,track(bar,...after?[after]:[]),r.elo==null?'–':`${signed(r.elo)} ± ${num(r.error??0)}`);
  };
  const box=el('div',null,'water'),list=el('div',null,'wlist');
  const head=el('div',null,'wrow whead');head.append(el('span','Test'),el('span',null),el('span',T('Elo (95 %)','Elo (95 %)'),'wvalue'));
  const end=track(mark('i','',x(Math.min(0,sum)),Math.abs(x(sum)-x(0))));
  const foot=line('wsum'+(sum<0?' loss':''),el('span',T('Gesamt','Total')),'',end,signed(sum,0));
  const axis=el('div',null,'wrow waxis'),scale=el('span',null,'wtrack');
  scale.append(...ticks.map((v,i)=>mark('span',i===0?'first':i===ticks.length-1?'last':'',x(v))));
  [...scale.children].forEach((e,i)=>e.textContent=num(ticks[i],digits)+(i===ticks.length-1?' Elo':''));
  axis.append(el('span',null),scale,el('span',null));
  // newest first for the pages, shown oldest first (column-reverse), so that the last line leads to the total
  const nav=Parts.paged(list,'progress',[...steps].reverse(),make);
  box.append(head,list,foot,axis);
  const keys=el('p',null,'wkeys');
  for(const [cls,text] of [['gain',T('angenommen, zählt zur Summe','accepted, counts for the sum')],['rejected',T('abgelehnt, zählt nicht','rejected, does not count')],
    ...rows.some(r=>r.verdict!=='angenommen'&&r.verdict!=='abgelehnt')?[['open',T('ohne Entscheidung, zählt nicht','no decision, does not count')]]:[]]){const k=el('span',text);k.prepend(el('i',null,cls));keys.append(k)}
  return[box,...nav?[nav]:[],keys];
}
let versioned='';
function versions(){
  const list=state.versions??[];$('versionsec').hidden=!list.length;
  const key=JSON.stringify(list);if(key===versioned)return;versioned=key;
  const parts=[];
  if(list.length>1)parts.push(chart(T('Summe seit der ersten Version (Elo)','Sum since the first version (Elo)'),list.map((v,i)=>[i+1,v.total,Math.sqrt(list.slice(1,i+1).reduce((a,b)=>a+(b.error??0)**2,0))]),[[0,T('Null','Zero')]],T('Version','Version')));
  parts.push(table(T(['Version','Elo zur vorigen','± (95 %)','Summe','Partien'],['Version','Elo to the one before','± (95 %)','Sum','Games']),[...list].reverse().map(v=>[kp(v.label),v.games&&v.elo!=null?signed(v.elo,0):'–',v.games&&v.error!=null?num(v.error,0):'–',signed(v.total,0),v.games])));
  $('versions').replaceChildren(...parts);
}
let tested='';
function testsuites(){
  const list=state.epd??[];$('epdsec').hidden=!list.length;
  const key=JSON.stringify(list);if(key===tested)return;tested=key;
  const groups=new Map();
  for(const e of list){const k=`${e.suite} · ${e.limit}`;if(!groups.has(k))groups.set(k,[]);groups.get(k).push(e)}
  const parts=[];
  for(const [name,runs] of groups){
    parts.push(asis(el('h3',name)));
    if(runs.length>1)parts.push(chart(T('Gelöste Stellungen','Solved positions'),runs.map((e,i)=>[i+1,e.solved]),[],T('Lauf','Run')));
    parts.push(table(T(['Stand','Version','Gelöst'],['Date','Version','Solved']),[...runs].reverse().map(e=>[when(e.time),kp(e.label),`${e.solved} / ${e.positions}`])));
  }
  parts.push(el('p',T('Teststellungen zeigen Taktik und Endspiele im Vergleich der Versionen. Sie ersetzen keinen SPRT.','Test positions show tactics and endgames from version to version. They do not replace an SPRT.'),'tiny'));
  $('epd').replaceChildren(...parts);
}
function events(){
  const list=state.events??[];$('eventsec').hidden=!list.length;
  lists.events=list.map(e=>el('li',when(e.time)+': '+e.text));
}
let balanced='';
function balance(){
  const b=state.balance;$('balancesec').hidden=!b;
  const key=JSON.stringify(b);if(!b||key===balanced)return;balanced=key;
  // + is good for White; below half a pawn the position counts as level
  const verdict=e=>{if(!e)return null;
    if(e.mate!=null)return T(`Matt in ${Math.abs(e.mate)} für ${e.mate>0?'Weiß':'Schwarz'}`,`mate in ${Math.abs(e.mate)} for ${e.mate>0?'White':'Black'}`);
    const v=e.cp/100,side=v>0?T('Weiß','White'):T('Schwarz','Black');
    return(v>0?'+':v<0?'−':'')+num(Math.abs(v),2)+' ('+(Math.abs(e.cp)<50?T('ausgeglichen','level'):Math.abs(e.cp)<150?T(`${side} etwas besser`,`${side} slightly better`):T(`schief, ${side} klar besser`,`lopsided, ${side} clearly better`))+')'};
  const cards=(title,rows,none)=>{
    const out=[el('h3',title)];if(!rows.length)return[...out,el('p',none,'tiny')];
    const grid=el('div',null,'games small');grid.style.setProperty('--n',Math.min(6,Math.max(4,b.drawish.length,b.onesided.length)));
    for(const r of rows){const card=el('div',null,'game'),svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
      svg.setAttribute('class','board');svg.setAttribute('viewBox','0 0 800 800');svg.setAttribute('role','img');svg.setAttribute('aria-label',r.name);board(svg,r.fen);
      card.append(asis(el('p',r.name,'strong')),svg,el('p',T(`${r.games} Partien: ${r.white} × Weiß, ${r.draws} × Remis, ${r.black} × Schwarz · ${r.fen.split(' ')[1]==='w'?'Weiß':'Schwarz'} am Zug`,`${r.games} games: ${r.white} × White, ${r.draws} × draw, ${r.black} × Black · ${r.fen.split(' ')[1]==='w'?'White':'Black'} to move`),'tiny'));
      if(r.eval)card.append(el('p',(b.engine??'Engine')+': '+verdict(r.eval),'tiny eval'));
      grid.append(card)}
    return[...out,grid];
  };
  $('balance').replaceChildren(
    el('p',T('Stellungen, aus denen über alle Partien auffällig oft Remis herauskommt (mindestens 75 %) oder eine Seite viel häufiger gewinnt. Sie zeigen wenig darüber, welche Version stärker ist, und lassen sich aus den Testeröffnungen streichen.','Positions that, over all games, are drawn strikingly often (at least 75 %) or won by one side far more often. They say little about which version is stronger and can be taken out of the test openings.')),
    el('p',T(`Gezeigt ab ${b.enough} Partien je Stellung. Auch dann kann Zufall dahinterstecken: auffällig, nicht bewiesen.${b.engine?' Die Bewertung der Engine zeigt, ob die Stellung selbst schief ist (+ gut für Weiß).':''}`,`Shown from ${b.enough} games per position. Even then it may be chance: striking, not proven.${b.engine?' The evaluation of the engine shows whether the position itself is lopsided (+ is good for White).':''}`),'tiny'),
    el('p',T(`${b.games.toLocaleString(LOCALE)} Partien aus ${b.positions.toLocaleString(LOCALE)} Startstellungen, davon ${b.often.toLocaleString(LOCALE)} mit mindestens ${b.enough} Partien.`,`${b.games.toLocaleString(LOCALE)} games from ${b.positions.toLocaleString(LOCALE)} start positions, ${b.often.toLocaleString(LOCALE)} of them with at least ${b.enough} games.`)),
    ...cards(T('Fast nur Remis','Almost only draws'),b.drawish,T(`Keine Stellung mit mindestens ${b.enough} Partien ist fast nur Remis.`,`No position with at least ${b.enough} games is almost only drawn.`)),
    ...cards(T('Einseitig','One-sided'),b.onesided,T(`Keine Stellung mit mindestens ${b.enough} Partien ist deutlich einseitig.`,`No position with at least ${b.enough} games is clearly one-sided.`)),
    el('h3',T('Nach Eröffnung (ungefähr)','By opening (approximate)')),
    table(T(['Eröffnung','Partien','Remis','Punkte für Weiß'],['Opening','Games','Draws','Score for White']),b.families.map(f=>[kp(f.name),f.games.toLocaleString(LOCALE),num(f.draw)+' %',num(f.white)+' %'])),
    el('p',T('„ähnlich …“ ist die nächstliegende bekannte Stellung (höchstens drei Figuren stehen anders), sonst beschreibt der Name nur den Bauernaufbau.','"like …" is the nearest known position (at most three pieces stand differently), otherwise the name only describes the pawn structure.'),'tiny'));
}
// Thinking time per ply: White above the line, Black below
function times(svg,plies,mark){
  const max=Math.max(0.001,...plies.map(p=>p.time??0)),w=600/Math.max(1,plies.length-1);
  svg.innerHTML=`<line x1="0" x2="600" y1="80" y2="80"/>`+plies.map((p,i)=>{if(!i||p.time==null)return'';const h=p.time/max*78,up=p.fen?p.fen.split(' ')[1]==='b':p.last.color==='b';
    return`<rect x="${((i-1)*w).toFixed(1)}" y="${(up?80-h:80).toFixed(1)}" width="${Math.max(1,w-1).toFixed(1)}" height="${h.toFixed(1)}" class="${i===mark?'at':''}"/>`}).join('');
}

// Running tests in full, finished ones as one line that opens on a click
const problems=run=>run.problems?.list?.length>0;
function shortVerdict(run){
  const p=run.sprt;
  if(/spsa/i.test(run.id))return T('Abstimmung','Tuning');
  if(!p)return run.engines?.length>2?T('Turnier','Tournament'):'Match';
  return p.llr!=null&&p.llr>=p.upper?T('angenommen','accepted'):p.llr!=null&&p.llr<=p.lower?T('abgelehnt','rejected'):T('ohne Entscheidung','no decision');
}
function doneRow(run){
  const d=el('details',null,'done'),key='done '+run.id,s=run.stats,sum=el('summary');
  d.dataset.run=run.id;
  sum.append(el('span',explain(run).title,'name'),el('span',shortVerdict(run),'badge off'),
    el('span',s.elo==null?'–':`Elo ${signed(s.elo)} ± ${num(s.error)}`,'elo'));
  if(problems(run))sum.append(el('span',T('⚠ Fehler','⚠ problems'),'bad'));
  d.append(sum);
  const fill=()=>{if(d.children.length<2)d.append(runCard(run))};
  d.open=open.has(key);if(d.open)fill();
  d.ontoggle=()=>{if(d.open){open.add(key);fill()}else open.delete(key)};
  return d;
}
// Go matches of sigo-match. Black moves first.
const COLUMNS='ABCDEFGHJKLMNOPQRSTUVWXYZ';
// Rows from the top as the server gives them; a ring marks the last move
function goBoard(svg,rows,last){
  const n=rows.length,step=760/n,at=i=>40+step*(i+.5),line=step*(n-1),size=Math.min(26,step*.5);
  let s='<rect width="800" height="800" fill="#dcb35c"/>';
  for(let i=0;i<n;i++)s+=`<path d="M${at(0)} ${at(i)}h${line}M${at(i)} ${at(0)}v${line}" stroke="#4a3a1a" stroke-width="1.5" fill="none"/>`
    +`<g fill="#4a3a1a" font-size="${size}" text-anchor="middle" dominant-baseline="central"><text x="${at(i)}" y="22">${COLUMNS[i]}</text><text x="22" y="${at(i)}">${n-i}</text></g>`;
  // Star points as on real boards: four corners and the middle (9×9, 13×13), from 19×19 the sides too
  const e=n>11?3:2,m=(n-1)/2,stars=n<7?[]:[e,n-1-e,...n%2&&n>=19?[m]:[]];
  const dots=stars.flatMap(x=>stars.map(y=>[x,y]));if(n%2&&n>=7&&n<19)dots.push([m,m]);
  for(const [x,y] of dots)s+=`<circle cx="${at(x)}" cy="${at(y)}" r="${step*.1}" fill="#4a3a1a"/>`;
  rows.forEach((row,y)=>[...row].forEach((c,x)=>{if(c!=='.')s+=`<circle class="stone ${c}" cx="${at(x)}" cy="${at(y)}" r="${step*.47}" fill="${c==='b'?'#20282d':'#fff'}" stroke="#20282d" stroke-width="1.5"/>`}));
  if(last?.point&&rows[last.point[1]][last.point[0]]!=='.')s+=`<circle class="lastmove" cx="${at(last.point[0])}" cy="${at(last.point[1])}" r="${step*.22}" fill="none" stroke="#3ecf78" stroke-width="${step*.1}"/>`;
  svg.innerHTML=s;
}
function goGame(g){
  const card=el('div',null,'game'),svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('class','board');svg.setAttribute('viewBox','0 0 800 800');svg.setAttribute('role','img');svg.setAttribute('aria-label',T('Brett der Partie ','Board of game ')+g.number);
  goBoard(svg,g.board,g.last);
  const bar=(colour,name)=>{
    const node=el('div',null,'pl');node.append(el('b'),el('span'),el('time'));
    const turn=(g.last?g.last.color!==colour[0]:colour==='black');
    player(node,colour,name,turn?T('am Zug','to move'):null,null,turn);return node;
  };
  // Every line above the board is one line high, so that the boards of a row stay level
  const head=el('p',`${T('Partie','Game')} ${g.number}`,'strong'),move=el('p',`${T('Zug','Move')} ${g.moves}`,'move');
  if(g.last)move.append(' · ',kp(`${g.last.color==='b'?T('Schwarz','Black'):T('Weiß','White')} ${g.last.move==='pass'?T('passt','passes'):g.last.move}`));
  card.classList.add('go');card.append(head,move,bar('black',g.black),svg,bar('white',g.white),el('p',T(`Gefangene Steine: Schwarz ${g.captured.b}, Weiß ${g.captured.w}`,`Stones captured: Black ${g.captured.b}, White ${g.captured.w}`),'tiny'));return card;
}
const goName=r=>`Go ${r.size??'?'}×${r.size??'?'}`;
const goDuel=r=>r.engines.length===2;
// Time per engine as sigo-match gives it: main time, then period seconds for so many stones
const goTime=t=>!t?T('ohne Uhr','no clock'):!t.period?`${t.main} s`:(t.main?`${t.main} s + `:'')+(t.stones===1?T(`${t.period} s je Zug`,`${t.period} s per move`):T(`${t.period} s je ${t.stones} Steine`,`${t.period} s per ${t.stones} stones`));
function goClock(r){
  if(!r.time)return null;
  const each=r.time.map(goTime);
  return new Set(each).size===1?each[0]:each.map((t,i)=>`${r.engines[i]}: ${t}`).join(', ');
}
const goScore=r=>r.duel?`+${r.duel.wins} −${r.duel.losses} =${r.duel.draws}`:r.players.map(p=>`${p.name} ${p.points.toLocaleString(LOCALE)}/${p.games}`).join(' · ');
const goWord=r=>r.verdict==='H1'?T('angenommen','accepted'):r.verdict==='H0'?T('abgelehnt','rejected'):r.verdict===null&&!r.running?T('abgebrochen','broken off'):goDuel(r)?r.no_sprt?T('kein SPRT','no SPRT'):T('ohne Entscheidung','no decision'):r.kind==='gauntlet'?'Gauntlet':T('Turnier','tournament');
function goVerdict(r){
  const a=r.engines[0];
  if(r.verdict==='H1')return{tone:'up',badge:T('Entschieden','Decided'),head:T('▲ Die Änderung ist angenommen','▲ The change is accepted'),text:T(`„${a}“ ist stärker.`,`"${a}" is stronger.`)};
  if(r.verdict==='H0')return{tone:'down',badge:T('Entschieden','Decided'),head:T('▼ Die Änderung ist abgelehnt','▼ The change is rejected'),text:T(`„${a}“ bringt nicht genug.`,`"${a}" does not gain enough.`)};
  if(r.running)return goDuel(r)?{badge:T('Zwischenstand','So far'),head:T('Der Lauf geht weiter','The match goes on')}:{head:T('Das Turnier läuft','The tournament is running')};
  return{head:r.verdict===null?T('Angehalten oder abgebrochen','Stopped or broken off'):T('Beendet','Finished')};
}
function goCard(r){
  const d=el('article',null,'run'),h=el('h3',r.title),a=r.engines[0];
  h.append(el('span',r.running?T('läuft','running'):T('beendet/angehalten','ended/stopped'),'badge'+(r.running?'':' off')));
  const clock=goClock(r),what=el('p',`${goName(r)} · ${goTerms(r.komi,r.rules)}${clock?' · '+clock:''} · `);what.append(kp(r.engines.join(' – ')));
  d.append(h,what,verdictBox(goVerdict(r)));
  const s=r.duel,p=goDuel(r)&&r.sprt;
  d.append(...Parts.figures({sprt:p&&!r.no_sprt?p:null,llr:s?.llr,games:r.played,total:r.total,wdl:s?[s.wins,s.draws,s.losses]:null,elo:s?s.elo:undefined,error:s?.margin,los:s?100*s.los:null,penta:s?.pairs,who:a,curve:r.curve,key:'llr '+r.id}));
  if(p)d.append(el('p',T(`SPRT: ${signed(p.elo0,0)} gegen ${signed(p.elo1,0)} normalisierte Elo, höchstens ${r.total} Partien.`,`SPRT: ${signed(p.elo0,0)} against ${signed(p.elo1,0)} normalized Elo, at most ${r.total} games.`),'tiny'));
  else if(r.running&&r.total){  // WATCH-72: a finished match says this in the tile "Games" already
    const box=el('div',null,'progress'),bar=el('div',null,'llr'),fill=el('i');fill.style.left='0';fill.style.width=Math.min(100,100*r.played/r.total)+'%';bar.append(fill);
    box.append(bar,el('span',T(`${num(r.played,0)} von ${num(r.total,0)} Partien`,`${num(r.played,0)} of ${num(r.total,0)} games`)));d.append(box);
  }
  const part=([points,games])=>`${points.toLocaleString(LOCALE)} / ${games}`;
  d.append(table([T('Engine','Engine'),T('Punkte','Points'),T('Partien','Games'),T('mit Schwarz','as Black'),T('mit Weiß','as White'),T('Ø Punktabstand','Avg. margin')],
    r.players.map(p=>[kp(p.name),p.points.toLocaleString(LOCALE),p.games,part(p.first),part(p.second),p.margin==null?'–':signed(p.margin)])));
  if(r.players.length>2){const p=el('p'),link=el('a',T('Turnierseite mit Kreuztabelle','Tournament page with crosstable'));link.href=`tournament?lang=${LANG}#${encodeURIComponent(r.id)}`;p.append(link);d.append(p)}
  for(const x of r.problems){const q=el('p',`⚠ ${x.kind==='T'?T('Zeitüberschreitungen','Time forfeits'):T('Ausfälle oder illegale Züge','Failures or illegal moves')}: ${x.count}× `,'warn');q.append(kp(x.engine));d.append(q)}
  if(r.running){
    const block=gamesBlock(r.live.length);d.append(block);
    const ul=el('ul',null,'boards'),grid=el('div',null,'games');
    // Larger boards get wider columns, so that their points stay readable
    grid.style.gridTemplateColumns=`repeat(auto-fill,minmax(min(${r.size>13?360:r.size>9?300:260}px,100%),1fr))`;
    for(const g of r.live){
      if(g.board){grid.append(goGame(g));continue}  // no board: the size of the board is not known
      const li=el('li',`${T('Partie','Game')} ${g.number}, ${T('Zug','move')} ${g.moves}: `);li.append(kp(`${g.black} (${T('Schwarz','Black')}) – ${g.white} (${T('Weiß','White')})`));ul.append(li)}
    block.append(grid,ul);
  }
  if(r.recent.length){
    const det=el('details',null,'toggle'),key=r.id+' recent';det.open=open.has(key);det.ontoggle=()=>det.open?open.add(key):open.delete(key);
    det.append(el('summary',T('Letzte Ergebnisse','Latest results')),table([T('Partie','Game'),T('Schwarz','Black'),T('Weiß','White'),T('Ergebnis','Result')],
      r.recent.map(g=>[g.number,kp(g.black),kp(g.white),kp(g.result)])));
    d.append(det);
  }
  return d;
}
function goRow(r){
  const d=el('details',null,'done'),key='done '+r.id,sum=el('summary');
  sum.append(el('span',r.title,'name'),el('span',goWord(r),'badge off'),el('span',goScore(r),'elo'));
  d.append(sum);
  const fill=()=>{if(d.children.length<2)d.append(goCard(r))};
  d.open=open.has(key);if(d.open)fill();
  d.ontoggle=()=>{if(d.open){open.add(key);fill()}else open.delete(key)};
  return d;
}
function runs(){
  const box=$('runs'),y=scrollY,live=state.runs.filter(r=>r.running),done=state.runs.filter(r=>!r.running);
  const goLive=state.go.filter(r=>r.running),goDone=state.go.filter(r=>!r.running);
  box.replaceChildren(...live.map(runCard),...goLive.map(goCard));
  // Parameter tunings play no match, so they get a short card of their own here.
  for(const t of working()){const card=el('section',null,'card');card.append(el('h2',t.title),el('p',t.text));box.append(card)}
  if(!live.length&&!goLive.length){const past=T('Beendete Tests stehen unter „Ergebnisse“.','Finished tests are under "Results".');
    const line=el('p',working().length?past:state.runs.length||goDone.length?T('Gerade läuft kein Test. ','No test is running right now. ')+past:T('Zurzeit keine Testpartien der letzten drei Tage gefunden.','No test games from the last three days found at the moment.'));
    box.append(line);
    if(state.other)box.append(otherLine(state.other,el('p',null,'notice')));}
  $('finished').replaceChildren(...done.map(doneRow),...goDone.map(goRow));
  if(!done.length&&!goDone.length)$('finished').append(el('p',T('In den letzten drei Tagen ist kein Test zu Ende gegangen.','No test ended in the last three days.')+(state.go_only?'':T(' Ältere stehen im Archiv.',' Older ones are in the archive.'))));
  if(scrollY!==y)scrollTo(0,y);
}
// Load of the test computer: figures and one bar per program group
function machine(){
  const m=state.machine,box=$('machine');if(!m)return;
  $('machinehead').textContent=T(`Testrechner · Last ${num(m.load[0])} bei ${m.cores.all??m.cores.fast+m.cores.slow} Kernen`,`Test computer · load ${num(m.load[0])} on ${m.cores.all??m.cores.fast+m.cores.slow} cores`);
  box.replaceChildren(...Parts.machine(m));
}
const startsAuto=q=>q?.auto?.active&&!q.auto.paused;
// Running tunings, which are not among the matches: title and progress
const working=()=>[...(state.tuning??[]).filter(t=>t.running).map(t=>({title:T('Parameter-Abstimmung (SPSA)','Parameter tuning (SPSA)'),text:T(`Iteration ${num(t.iteration,0)} von ${num(t.total,0)}`,`Iteration ${num(t.iteration,0)} of ${num(t.total,0)}`)})),
  ...(state.optimizing??[]).map(o=>({title:(state.queue?.items??[]).find(i=>i.folder&&(o.folder===i.folder||o.folder.startsWith(i.folder+'/')))?.title??T('Bayes-Optimierung','Bayesian optimization'),text:T(`${o.games} von ${o.total_games} Partien`,`${o.games} of ${o.total_games} games`)}))];
// Warnings and notes above the views; the figures of the running test stand on "Now"
function summary(){
  const m=state.machine;
  const box=$('summary');box.replaceChildren();
  // A link to a view of this page scrolls there, also when that view is already the current one.
  const note=(text,href,target,cls)=>{const p=el('p',null,'notice'+(cls?' '+cls:'')),a=el('a',text);a.href=href;p.append(a);box.append(p);
    if(href.startsWith('#'))a.onclick=e=>{e.preventDefault();goView(href.slice(1),target??document.body)}};
  for(const r of state.runs.filter(problems))note(T(`⚠ ${explain(r).title}: Partien sind nicht sauber zu Ende gegangen`,`⚠ ${explain(r).title}: games did not end properly`),r.running?'#now':'#results');
  if(state.ogs&&!state.ogs.over)note(T(`${ogsName()} spielt gerade auf OGS`,`${ogsName()} is playing on OGS`),'#now',$('ogssec'),'playing');
  if(m?.measuring)note(T('Gerade läuft eine Tempomessung.','A speed measurement is running.'),'#now',$('machinefold'));
  for(const t of (state.tuning??[]).filter(t=>t.running))note(T(`Abstimmung läuft: Iteration ${num(t.iteration,0)} von ${num(t.total,0)}`,`Tuning is running: iteration ${num(t.iteration,0)} of ${num(t.total,0)}`),'#queue');
  for(const o of state.optimizing??[])note(T(`Bayes-Optimierung läuft: ${o.iteration} von ${o.total} Runden fertig`,`Bayesian optimization is running: ${o.iteration} of ${o.total} iterations done`),'#queue');
  if(state.bot&&!state.bot.over)note(T(`${NAME} spielt gerade auf Lichess`,`${NAME} is playing on Lichess`),'#now',$('botsec'),'playing');
}
// A short row of a list on "Now": the name, and on the right what says most about it
function brief(name,right,handler){
  const row=el(handler?'button':'div',null,'brief'),side=el('span',null,'side');
  if(handler){row.type='button';row.onclick=handler}
  side.append(...right);row.append(el('span',name),side);return row;
}
const toView=name=>()=>goView(name,document.body);
const more_=(text,name)=>{const b=el('button',text,'link');b.type='button';b.onclick=toView(name);return b};
// ME-863: straight to the queue, which stands below the compact list in the Tests view
function queueLink(){
  const b=more_(T('Ganze Warteschlange','Whole queue'),'queue');
  b.onclick=()=>{goView('queue',$('queue').closest('section'));dense().then(()=>$('queue').closest('section').scrollIntoView())};
  return b;
}
// WATCH-52: verdict and gain of a finished Go match, as shortVerdict and the Elo of a chess test
function goDone(r){
  const d=r.duel,label=r.verdict==='H1'||r.verdict==='H0'||r.verdict===null||!goDuel(r)||r.no_sprt?goWord(r):r.sprt?T('ohne Entscheidung','no decision'):'Match';
  return brief(r.title,[el('span',label,'badge off'),...d?.wins&&d?.losses?[el('b',signed(d.elo))]:[]],()=>openTest(r.id));
}
// The column beside the running test: what comes, what came out, how strong the engine is
function home(){
  const q=state.queue;
  const planned=q?.items?.filter(i=>i.state==='geplant')??[],first=startsAuto(q)&&planned.find(i=>i.next);
  const next=first?[first,...planned.filter(i=>i!==first)]:planned;
  $('nextsec').hidden=!next.length;
  lists.next=next.map(i=>brief(i.title,i.start?[el('span',when(i.start),'dim')]:[],()=>openEntry(entryKey(i))));lists.nextMore=queueLink();
  const elo=s=>s?.elo==null?[]:[el('b',signed(s.elo))];
  let last=[...state.runs.filter(r=>!r.running).map(r=>brief(explain(r).title,[el('span',shortVerdict(r),'badge off'),...elo(r.stats)],()=>openTest(r.id))),
    ...state.go.filter(r=>!r.running).map(goDone)];
  // Older stored SPRT tests and Go matches follow; with nothing in the last three days they stand for those
  const seen=new Set([...state.runs,...state.go].map(r=>r.id));
  const older=[...[...state.progress??[]].reverse().filter(r=>!seen.has(r.id)).map(r=>brief(r.title??r.id.split('/').pop(),[el('span',T(r.verdict??'ohne Entscheidung',{angenommen:'accepted',abgelehnt:'rejected'}[r.verdict]??'no decision'),'badge off'),...elo(r)],r.id?()=>openTest(r.id):toView('results'))),
    ...(state.go_last??[]).filter(r=>!seen.has(r.id)).map(goDone)];
  lists.lastLeast=Math.min(LEAST,last.length||older.length);
  last=[...last,...older];
  $('lastsec').hidden=!last.length;
  const heading=$('nextsec').querySelector('h3');
  if(!heading.onclick){heading.classList.add('tl');heading.onclick=queueLink().onclick;heading.tabIndex=0;heading.setAttribute('role','link');heading.onkeydown=e=>{if(e.key==='Enter')heading.onclick()}}
  lists.last=last;lists.lastMore=more_(T('Alle Ergebnisse','All results'),'results');
  const e=state.strength;$('strengthsec').hidden=!e;
  // DASH-18: without a known rating of the opponent, a Go engine has only its distance to that one
  if(e)$('strength').replaceChildren(el('p',`${e.against?signed(e.elo,0):num(e.elo,0)} ± ${num(e.error,0)}`,'figure'),
    el('p',`Elo${e.against?` ${T('gegenüber','against')} ${e.against}`:''} · ${e.version??''} · ${T('gemessen ','measured ')}${new Date(e.date*1000).toLocaleString(LOCALE,{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})}${T(' Uhr','')}`,'dim'));
  ogsNow();
  const g=state.bot;$('lichessec').hidden=!state.has_bot;
  if(state.has_bot){
    const open_=()=>{$('botfold').open=true;$('botsec').scrollIntoView()};
    const result=g?.winner?(g.winner==='white'?'1-0':'0-1'):g&&g.status!=='aborted'?'½-½':'';
    $('lichessnow').replaceChildren(el('p',!g?T('Zurzeit keine Partie.','No game at the moment.'):g.over?`${T('Letzte Partie','Last game')}: ${result}`:T(`${NAME} spielt gerade`,`${NAME} is playing`),'strong'),
      ...g?[(()=>{const b=el('button',T('Partie ansehen','Show the game'),'link');b.type='button';b.onclick=open_;return b})()]:[]);
  }
}
// WATCH-52: the counterpart of the Lichess box for SiGo on OGS
function ogsNow(){
  const g=state.ogs;$('ogsnowsec').hidden=!g;if(!g)return;
  const other=g.own?g[g.own==='b'?'white':'black'].name:'';
  const came=g.over&&g.own&&g.winner?`${g.winner===g.own?T('gewonnen','won'):T('verloren','lost')} ${T('gegen','against')} ${other}`:'';
  const show=el('button',T('Partie ansehen','Show the game'),'link');show.type='button';show.onclick=()=>{$('ogsfold').open=true;$('ogssec').scrollIntoView()};
  $('ogsnow').replaceChildren(el('p',!g.over?T(`${ogsName()} spielt gerade`,`${ogsName()} is playing`):`${T('Letzte Partie','Last game')}${came?': '+came:''}`,'strong'),show);
}
// ME-848: the results come in tabs; opponents and engine health moved here from the dashboard
function resultTab(tab){
  $('v-results').dataset.tab=tab;
  for(const b of $('restabs').children)b.setAttribute('aria-pressed',String(b.dataset.tab===tab));
}
for(const b of $('restabs').children)b.onclick=()=>resultTab(b.dataset.tab);
resultTab('strength');
const shortDay=t=>new Date(t*1000).toLocaleDateString(LOCALE,{day:'2-digit',month:'2-digit'});
let opposed='',healthy='';
// WATCH-53: the order of the opponent cards; the choice is kept in the browser. Strong and weak go by the
// Elo of the latest match against the opponent; without an Elo it comes last
const OPP_SORTS=[['name',T('Name','Name')],['strong',T('Stärkste zuerst','Strongest first')],['weak',T('Schwächste zuerst','Weakest first')],['recent',T('Neueste zuerst','Newest first')]];
let oppSort='name';
try{const kept=localStorage.getItem('oppsort');if(OPP_SORTS.some(s=>s[0]===kept))oppSort=kept}catch(e){}
function sortOpponents(list){
  const names=[...new Set(list.map(o=>o.opponent))].sort((a,b)=>a.localeCompare(b,LOCALE,{numeric:true}));
  if(oppSort==='name')return names;
  const latest=new Map(list.map(o=>[o.opponent,o]));
  const key=oppSort==='recent'?n=>-latest.get(n).date:oppSort==='strong'?n=>latest.get(n).elo??Infinity:n=>-(latest.get(n).elo??-Infinity);
  // equal values keep the order of the names
  return names.sort((a,b)=>key(a)===key(b)?0:key(a)<key(b)?-1:1);
}
const oppShow=()=>{for(const b of $('oppsorts').children)b.setAttribute('aria-pressed',String(b.value===oppSort))};
$('oppsortlabel').textContent=T('Sortierung','Sort by');$('oppsorts').setAttribute('aria-label',T('Gegner sortieren','Sort the opponents'));
for(const [value,name] of OPP_SORTS){
  const b=el('button',name);b.type='button';b.value=value;
  b.onclick=()=>{oppSort=value;try{localStorage.setItem('oppsort',value)}catch(e){}opposed='';opponents()};$('oppsorts').append(b);
}
oppShow();
function opponents(){
  const go=!!state.go_only||document.body.dataset.game==='go',list=go?Parts.goResults(state.go_board):state.opponents??[],key=JSON.stringify(list);if(key===opposed)return;opposed=key;
  oppShow();$('oppsort').hidden=list.length<2;
  const box=$('opponentbox');
  if(!list.length){box.replaceChildren(el('p',T('Noch kein Match gegen fremde Engines.','No match against other engines yet.')));return}
  const grid=el('div',null,'oppcards');
  const order=sortOpponents(list);
  for(const name of order){
    grid.append(oppCard(name,list.filter(o=>o.opponent===name),{T,locale:LOCALE,link:o=>Parts.testLink(o.id)}));
  }
  box.replaceChildren(grid,oppTable(list,{T,locale:LOCALE,order:oppSort==='recent'?null:order}));
}
function health(){
  const go=!!state.go_only||document.body.dataset.game==='go',rows=state.health??[],key=JSON.stringify(go?state.go_board:rows);if(key===healthy)return;healthy=key;
  const parts=go?Parts.goEngine(state.go_board):[];
  $('enginebox').replaceChildren(...go?parts.length?parts:[el('p',T('Noch keine gespeicherten Läufe.','No stored matches yet.'))]:Parts.health(rows));
}
// Every game of the chosen test, filtered; the list is fetched when it is opened
let everyGame=null;
async function allGames(){
  const id=$('source').value,section=$('allgames'),go=!!goSource(id);
  section.hidden=!id||id==='lichess'||id==='ogs';
  if(section.hidden||$('allbody').hidden)return;
  $('allbody').querySelector('.filters').hidden=go;
  if(everyGame?.id!==id){
    everyGame={id,games:null};$('gametable').replaceChildren(el('p',T('Lade …','Loading …'),'tiny'));
    try{
      const r=await fetch(api('games','id='+encodeURIComponent(id)));if(!r.ok)throw 0;
      const games=(await r.json()).games;if(everyGame.id!==id)return;
      everyGame.games=games;
    }catch(e){everyGame=null;$('gametable').replaceChildren(el('p',T('Die Partien konnten nicht geladen werden.','The games could not be loaded.'),'tiny'));return}
    if(!go){
      const names=allRuns().find(r=>r.id===id)?.names??{},engines=[...new Set(everyGame.games.flatMap(g=>[g.white,g.black]))].sort();
      everyGame.names=names;
      $('fengine').replaceChildren(...engines.map(n=>asis(new Option(names[n]??n,n))));
      if(engines.includes('new'))$('fengine').value='new';
      $('fresult').replaceChildren(...Parts.results().map(([v,t])=>new Option(t,v)));
      $('fhow').replaceChildren(new Option(T('alle','all'),''),...[...new Set(everyGame.games.map(g=>g.how))].sort().map(h=>new Option(h,h)));
    }
  }
  if(everyGame.games)gameTable();
}
function gameTable(){
  const {id,games,names}=everyGame;
  const replay=n=>{const b=el('button',String(goSource(id)?n:n+1),'link');b.type='button';b.onclick=()=>show_game(id,n);return b};
  const key=['games',id,$('fengine').value,$('fresult').value,$('fhow').value].join(' ');
  $('gametable').replaceChildren(...goSource(id)?Parts.goGameList(games,g=>replay(g.n),key)
    :Parts.gameList(Parts.filterGames(games,$('fengine').value,$('fresult').value,$('fhow').value),names,g=>replay(g.n),key,$('fengine').value));
}
// ME-864: loaded on request, built like the archive; a second click reads the games again
$('loadgames').onclick=()=>{$('allbody').hidden=false;everyGame=null;$('loadgames').textContent=T('Partien neu laden','Reload games');allGames()};
for(const n of ['fengine','fresult','fhow'])$(n).onchange=()=>everyGame?.games&&gameTable();
// ME-842: the games of SiGo on OGS, shown like those of the Lichess bot
let ogsPlayed,ogsShown='';
const ogsName=()=>{const g=state.ogs;return g?.own?g[g.own==='b'?'black':'white'].name:'SiGo'};
function ogsBot(){
  const g=state.ogs;$('ogssec').hidden=!g;
  const rec=state.ogs_record?.all?.all;$('ogsrecordsec').hidden=!rec;
  ogsRecord();
  // With the switch on Go the tab has OGS only, and without its record there is no tab
  const tab=document.querySelector('#restabs [data-tab=lichess]'),go=document.body.dataset.game==='go';
  tab.hidden=go&&!rec;
  if(rec)for(const s of tab.children)s.textContent=go?'OGS':'Lichess & OGS';
  if(!g)return;
  const playing=!g.over;if(playing!==ogsPlayed){ogsPlayed=playing;$('ogsfold').open=playing}
  $('ogshead').textContent=playing?T('Laufende Partie auf OGS','Current game on OGS'):T('Letzte Partie auf OGS','Last game on OGS');
  const colour=c=>c==='b'?T('Schwarz','Black'):T('Weiß','White');
  $('ogsstate').textContent=playing?T(`${ogsName()} spielt gerade`,`${ogsName()} is playing`):g.winner?`${T('Sieger','Winner')}: ${colour(g.winner)}${g.outcome?' ('+g.outcome+')':''}`:g.annulled?T('Annulliert','Annulled'):T('Beendet','Finished');
  const age=Math.max(0,(Date.now()/1000)-(g.clock?.at??0)),turn=g.last?(g.last.color==='b'?'w':'b'):'b';
  const bar=(c,p)=>{const node=el('div',null,'pl');node.append(el('b'),el('span'),el('time'));
    let t=g.clock?.[c]??null;if(t!=null&&playing&&turn===c)t=Math.max(0,t-age);
    player(node,c==='b'?'black':'white',p.name+(p.rank?' '+p.rank:''),null,t,playing&&turn===c);return node};
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('class','board');svg.setAttribute('viewBox','0 0 800 800');svg.setAttribute('role','img');svg.setAttribute('aria-label',T('Go-Brett','Go board'));
  goBoard(svg,g.board,g.last);
  const s=g.search,facts=[[T('Gewinnchance','Win chance'),s?.winrate==null?null:num(100*s.winrate)+' %'],[T('Besuche','Visits'),s?.visits==null?null:num(s.visits,0)],[T('Zugzeit','Move time'),s?.seconds==null?null:num(s.seconds,2)+' s']];
  const dl=el('dl',null,'nums');for(const [k,v] of facts){const d=el('div');d.append(el('dt',k),el('dd',v??'–'));dl.append(d)}
  const info=el('p',`${g.size}×${g.size} · ${goTerms(g.komi,g.rules)}${g.ranked==null?'':' · '+(g.ranked?T('gewertet','rated'):T('ungewertet','casual'))} · ${T('Zug','Move')} ${g.number}`,'tiny');
  const captured=el('p',T(`Gefangene Steine: Schwarz ${g.captured.b}, Weiß ${g.captured.w}`,`Stones captured: Black ${g.captured.b}, White ${g.captured.w}`),'tiny');
  const left=el('div');left.append(bar('b',g.black),svg,bar('w',g.white),captured);
  const right=el('div');right.append(info,dl);
  if(s?.pv?.length)right.append(el('p',T('Erwartete Zugfolge: ','Expected line: ')+[s.pv].flat().join(' '),'tiny'));
  if(g.curve.length>1)right.append(chart(T('Gewinnchance von Schwarz (%)','Win chance of Black (%)'),g.curve.map(p=>[p.ply,100*p.black]),[[50,T('gleich','even')]],T('Zug','Move')));
  const show=el('button',T('Partien ansehen','Show the games'),'link');show.type='button';show.onclick=()=>{sources();$('source').value='ogs';games();goView('games',$('replay'))};
  if(state.ogs_games?.length)right.append(show);
  $('ogsgame').replaceChildren(left,right);
}
function ogsRecord(){
  const r=state.ogs_record,key=JSON.stringify(r);if(!r||key===ogsShown)return;ogsShown=key;
  const words={b:T('Schwarz','Black'),w:T('Weiß','White'),ranked:T('gewertet','rated'),casual:T('ungewertet','casual'),all:T('alle','all'),blitz:'Blitz',live:'Live',rapid:T('schnell','rapid'),correspondence:T('Fernpartie','correspondence')};
  const rows=[];
  for(const [head,table_] of [[T('Gesamt','Total'),r.all],[T('Farbe','Colour'),r.colour],[T('Tempo','Speed'),r.speed],[T('Wertung','Ranking'),r.ranked]])
    for(const [k,[w,l]] of Object.entries(table_))rows.push([head,words[k]??k,w,l,num(100*w/(w+l))+' %']);
  $('ogsrecord').replaceChildren(table(T(['Art','Wahl','Siege','Niederlagen','Punkte'],['Kind','Choice','Wins','Losses','Score']),rows));
}
// One view at a time, named in the address
const VIEWS=['now','queue','results','games','log'];
// A test folder with Go matches only has no queue, no replay and no archive: these are chess only
// ME-867: the list of all tests stands in the Tests view, so Go runs alone need that view too
const hidden=v=>!!state?.go_only&&v==='queue'&&!state.queue&&!state.go_sources?.length&&!state.other;
function view(){
  const name=VIEWS.find(v=>'#'+v===location.hash&&!hidden(v))??'now';
  for(const v of VIEWS)$('v-'+v).hidden=v!==name;
  document.body.dataset.view=name;
  for(const a of $('views').children){a.hidden=hidden(a.hash.slice(1));a.setAttribute('aria-current',a.hash==='#'+name?'page':'false')}
  $('loadarchive').closest('section').hidden=!!state?.go_only;
  if(name==='queue'&&state)dense();
  // before a link scrolls to something below the lists: they have their length then
  if(state)fit();
}
function goView(name,target){
  history.replaceState(null,'','#'+name);
  const tab=target.closest?.('section')?.dataset.tab;if(tab)resultTab(tab);
  view();target.scrollIntoView();
}
// More than a day ahead an estimate moves by hours from one look to the next: only the part of the day then
const partOfDay=d=>T(['nachts','vormittags','nachmittags','abends'],['night','morning','afternoon','evening'])[Math.floor(d.getHours()/6)];
const when=t=>{if(t==null)return null;const d=new Date(t*1000),day={weekday:'short',day:'2-digit',month:'2-digit'};
  return t*1000-Date.now()>864e5?`${d.toLocaleDateString(LOCALE,day)}, ${partOfDay(d)}`:d.toLocaleString(LOCALE,{...day,hour:'2-digit',minute:'2-digit'})+T(' Uhr','')};
function facts(pairs){
  const dl=el('dl',null,'nums');
  for(const [k,v] of pairs){const c=el('div');c.append(el('dt',k),el('dd',v??T('offen','open')));dl.append(c)}
  return dl;
}
// One shade of the page's green per queue position, neighbours light and dark in turn; finished tests are grey
const SHADES=['#1f7a4a','#3ecf78','#23584a','#7fd6a0','#178a6a','#5cb85c','#0f5c36','#4fb594'];
const isDone=item=>item.state.includes('erledigt');
const shade=(item,i)=>isDone(item)?'#8a949a':SHADES[i%SHADES.length];
// The queue's three groups; whether each is open survives the refreshes
const GROUPS=[['run',['Läuft','Running'],i=>i.state==='läuft'],['plan',['Geplant','Planned'],i=>i.state!=='läuft'&&!isDone(i)],['done',['Erledigt','Finished'],isDone]];
const opened={run:true,plan:true,done:false};
let marked=null;
const entryKey=item=>item.folder||item.title;
function chip(item,i){const c=el('i',i+1,'chip');c.style.background=shade(item,i);return c}
function link(node,target,handler){
  const a=el('a');a.href='#queue';a.append(node);a.dataset.to=target;
  a.onclick=e=>{e.preventDefault();handler()};return a;
}
function showEntry(i){
  const item=state.queue.items[i];marked=entryKey(item);if(only!=='all'){only='all';queue()}
  const card=$('entry'+i),group=card.closest('details');
  opened[group.dataset.group]=true;group.open=true;
  for(const other of $('queue').querySelectorAll('article'))other.classList.toggle('marked',other===card);
  card.scrollIntoView();
}
// ME-1083: from a name on "Now" or the dashboard to its queue entry or its test
function openEntry(key){
  const i=(state.queue?.items??[]).findIndex(x=>entryKey(x)===key),section=$('queue').closest('section');
  goView('queue',section);
  dense().then(()=>i<0?section.scrollIntoView():showEntry(i));
}
function openTest(id){
  if(goSource(id)){sources();$('source').value=id;games();goView('games',$('replay'))}
  else{goView('results',$('archiverun'));openRun(id).then(()=>setTimeout(()=>$('archiverun').scrollIntoView(),1500))}
}
function timeline(q){
  const parts=q.items.map((item,i)=>({item,i,min:item.total_minutes})).filter(p=>p.min>0&&inQueue(p.item));
  const sum=parts.reduce((a,p)=>a+p.min,0),bar=el('div',null,'timeline'),key=el('ul',null,'timekey'),late=q.total.at_latest;
  const share=min=>{const v=min/sum*100;return v<1?T('unter 1 %','under 1 %'):Math.round(v)+' %'};
  for(const p of parts){
    const seg=el('button',p.min/sum>=(innerWidth<600?0.07:0.04)?p.i+1:'');seg.type='button';seg.style.flexGrow=p.min;seg.style.background=shade(p.item,p.i);
    seg.title=`${p.i+1}. ${p.item.title}: ${duration(p.min)} (${share(p.min)})`;seg.setAttribute('aria-label',seg.title);seg.onclick=()=>showEntry(p.i);
    if(p.item.state==='läuft'&&p.item.remaining_minutes!=null){const gone=el('span');gone.style.width=Math.max(0,Math.min(100,(1-p.item.remaining_minutes/p.min)*100))+'%';seg.append(gone)}
    bar.append(seg);
  }
  q.items.forEach((item,i)=>{
    if(!inQueue(item))return;
    const li=el('li');
    li.append(chip(item,i),link(el('span',item.title),'entry'+i,()=>showEntry(i)),el('b',item.total_minutes>0?`${duration(item.total_minutes)} · ${share(item.total_minutes)}`:T('Dauer offen','duration open')),el('span','↓','go'));
    key.append(li);
  });
  if(!parts.length)return[key];
  const ends=el('div',null,'timeends');
  ends.append(el('span',parts[0].item.start?T('Beginn ','Start ')+when(parts[0].item.start):''),
    el('span',q.total.end?T(`Ende ${late?'spätestens ':''}${when(q.total.end)}`,`End ${late?'at the latest ':''}${when(q.total.end)}`):T('Ende offen','End open')));
  const missing=q.items.filter(inQueue).length-parts.length;
  return[bar,ends,key,el('p',T(`Die Breite zeigt den Anteil an der gesamten Dauer${late?', bei SPRT-Tests bis zur Partiegrenze':''}. Beim laufenden Test ist der erledigte Teil abgedunkelt.${missing?` Ohne belegbare Dauer und deshalb nicht im Balken: ${missing}.`:''} Ein Klick auf einen Eintrag führt zu seinen Details.`,`The width shows the share of the total duration${late?', for SPRT tests up to the game limit':''}. In the running test the finished part is darkened.${missing?` Without a known duration and therefore not in the bar: ${missing}.`:''} A click on an entry leads to its details.`),'tiny')];
}
// ME-846: the curves of a test open below its entry: LLR and Elo, or the parameter curves of a search
const fetching=new Set();
function fullRun(id){
  const run=state.runs.find(r=>r.id===id)??loaded[id];
  if(!run&&!fetching.has(id)){fetching.add(id);fetch(api('run','id='+encodeURIComponent(id))).then(r=>r.ok?r.json():null).then(r=>{if(r){loaded[id]=r;queue()}}).catch(()=>fetching.delete(id))}
  return run;
}
const fine=v=>v.toLocaleString(LOCALE,{maximumFractionDigits:3});
function runCurves(run){
  if(!run)return[el('p',T('Wird geladen.','Loading.'),'tiny')];
  const h=run.history??{};
  return[run.sprt&&chart(T('LLR-Verlauf','LLR over time'),h.llr??[],[[run.sprt.upper,T('angenommen','accepted')],[run.sprt.lower,T('abgelehnt','rejected')]]),
    chart(T('Elo-Verlauf (mit 95-%-Bereich)','Elo over time (with 95 % range)'),h.elo??[],[[0,T('Null','Zero')]])].filter(Boolean);
}
function bayesCurves(b){
  const grid=el('div',null,'params');
  for(const p of b.params){
    const at=x=>p.log?Math.log(x):x,shown=v=>p.choices?v:fine(v),ends=p.choices?[p.choices[0],p.choices[p.choices.length-1]]:[fine(p.line[0][0]),fine(p.line[p.line.length-1][0])];
    grid.append(chart(`${p.name}: Start ${shown(p.start)}, ${T('am besten','best')} ${shown(p.best)}`,p.line.map(([x,y,e])=>[at(x),y,e]),[[50,T('gleich stark','even')]],'',[...ends,true],(p.tried??[]).map(([x,y])=>[at(x),y])));
    if(p.choices)grid.lastChild.append(asis(el('p',p.choices.join(' · '),'tiny')));
  }
  return[el('p',T('Geschätzte Punkte in % gegen die Startwerte, mit 95-%-Bereich. Die Punkte sind die gemessenen Runden.','Estimated score in % against the start values, with the 95 % range. The dots are the measured iterations.'),'tiny'),grid,
    chart(T('Verlauf der Suche: bisher beste Punkte','Course of the search: best score so far'),b.course.map(([x,,y])=>[x,y]),[[50,T('gleich stark','even')]],T('Runde','Iteration'),null,b.course.map(([x,y])=>[x,y]))];
}
function spsaCurves(t){
  const grid=el('div',null,'params');
  for(const p of t.params)grid.append(chart(`${p.name}: Start ${fine(p.start)}, ${T('jetzt','now')} ${fine(p.now)}`,p.points,[[p.start,'Start']],T('Runde','Iteration')));
  return[grid];
}
function curves(item){
  if(!item.folder)return null;
  const own=list=>(list??[]).filter(x=>x.id.startsWith(item.folder+'/'));
  const runs=[...new Set([...own(state.runs),...own(state.progress)].map(r=>r.id))],bayes=own(state.bayes).filter(b=>b.params.every(p=>p.line?.length)),spsa=own(state.tuning);
  if(!runs.length&&!bayes.length&&!spsa.length)return null;
  const d=el('details',null,'toggle curves'),key='curves '+entryKey(item);d.open=open.has(key);
  d.append(el('summary',T('Diagramme','Charts')));
  const fill=()=>{if(d.children.length>1)return;d.append(...runs.flatMap(id=>runCurves(fullRun(id))),...bayes.flatMap(bayesCurves),...spsa.flatMap(spsaCurves))};
  if(d.open)fill();
  d.ontoggle=()=>{if(d.open){open.add(key);fill()}else open.delete(key)};
  return d;
}
function entry(item,i){
  const card=el('article',null,entryKey(item)===marked?'marked':''),head=el('h3'),done=isDone(item),late=item.at_latest;
  card.id='entry'+i;
  const up=el('button',T('↑ zur Übersicht','↑ to the overview'),'up');up.type='button';up.onclick=()=>$('queuesum').scrollIntoView();
  head.append(chip(item,i),el('span',item.title),...(item.next&&startsAuto(state.queue)?[el('span',T('startet als Nächstes','starts next'),'badge')]:[]),el('span',T(item.state,{'läuft':'running','geplant':'planned','angehalten':'stopped','erledigt':'done','vermutlich erledigt':'probably done'}[item.state]??item.state),'badge'+(item.state==='läuft'?'':' off')),up);
  card.append(head,el('p',item.text));
  const games=item.total_games?(item.games!=null?T(`${item.games} von ${late?'höchstens ':''}${item.total_games} Partien`,`${item.games} of ${late?'at most ':''}${item.total_games} games`):T(`${late?'höchstens ':''}${item.total_games} Partien`,`${late?'at most ':''}${item.total_games} games`)):null;
  if(games)card.append(el('p',games,'tiny'));
  if(item.state==='läuft'&&item.total_games&&item.games!=null){
    const done=Math.min(100,item.games/item.total_games*100),box=el('div',null,'done-bar'),track=el('span'),fill=el('i');
    fill.style.width=done+'%';track.append(fill);track.setAttribute('role','progressbar');track.setAttribute('aria-valuenow',Math.round(done));track.setAttribute('aria-label',T('Fortschritt','Progress'));
    box.append(track,el('b',num(done)+' %'));card.append(box);
  }
  if(state.queue.editable&&paired&&item.movable){
    const waiting=state.queue.items.filter(x=>x.movable),at=waiting.indexOf(item),tools=el('div',null,'entrytools');
    for(const [word,action,end] of [[T('⤒ Anfang','⤒ first'),'top',0],[T('▲ auf','▲ up'),'up',0],[T('▼ ab','▼ down'),'down',waiting.length-1],[T('⤓ Ende','⤓ last'),'bottom',waiting.length-1]]){
      const b=el('button',word);b.type='button';b.disabled=at===end;b.dataset.move=action;
      b.onclick=()=>change(action,item.key);tools.append(b);
    }
    card.append(tools);
  }
  // ME-872: start, pause, stop and delete, each after a question
  if(state.queue.editable&&paired&&item.actions){
    const tools=el('div',null,'entrytools'),name=item.title,running=item.state==='läuft';
    const words={launch:item.resumes?T('▶ Weiter','▶ Continue'):T('▶ Start','▶ Start'),stop:T('❚❚ Pause','❚❚ Pause'),reset:T('■ Stop','■ Stop'),delete:T('✕ Löschen','✕ Delete')};
    const ask={launch:()=>confirm(T(`„${name}“ jetzt ${item.resumes?'weiterlaufen lassen':'starten'}?`,`${item.resumes?'Continue':'Start'} "${name}" now?`)),
      stop:()=>confirm(T(`„${name}“ anhalten? Die gespielten Partien bleiben, „Weiter“ macht an der Stelle weiter.`,`Pause "${name}"? The games played stay, "Continue" goes on from there.`)),
      reset:()=>confirm(T(`„${name}“ beenden und auf Anfang setzen? Alle bisher gespielten Partien zählen dann nicht mehr.`,`End "${name}" and reset it? The games played so far no longer count.`)),
      delete:()=>confirm(T(`„${name}“ mit allen Daten löschen?${running?' Der Test läuft gerade und wird beendet.':''}`,`Delete "${name}" with all its data?${running?' The test is running and will be ended.':''}`))
        &&(prompt(T('Zur Sicherheit: Tippe LÖSCHEN ein.','To be sure: type DELETE.'))??'').trim().toUpperCase()===T('LÖSCHEN','DELETE')};
    for(const action of item.actions){
      const b=el('button',words[action]);b.type='button';b.dataset.action=action;
      b.onclick=async()=>{if(!ask[action]())return;b.disabled=true;await change(action,item.folder);b.disabled=false};
      tools.append(b);
    }
    card.append(tools);
  }
  card.append(facts(done?[[T('Tatsächliche Dauer','Actual duration'),duration(item.total_minutes)],[T('Fertig seit','Finished'),when(item.end)]]:
    [[late?T('Gesamtdauer höchstens','Total duration at most'):T('Gesamtdauer','Total duration'),duration(item.total_minutes)],
     [late?T('Restzeit höchstens','Time left at most'):T('Restzeit','Time left'),duration(item.remaining_minutes)],
     [item.state==='geplant'?(item.earliest?T('Start frühestens','Start at the earliest'):T('Start voraussichtlich','Expected start')):T('Gestartet','Started'),when(item.start)],
     [late?T('Fertig spätestens','Finished at the latest'):T('Fertig voraussichtlich','Expected finish'),when(item.end)]]));
  if(item.note)card.append(el('p',item.note,'tiny'));
  if(item.basis)card.append(el('p',(item.estimate?T('Schätzung: ','Estimate: '):T('Grundlage: ','Based on: '))+item.basis+'.','tiny'));
  const more=curves(item);if(more)card.append(more);
  return card;
}
function groupNote(key,items){
  if(key==='done'){const last=Math.max(0,...items.map(i=>i.end??0));return last?T('zuletzt ','last ')+when(last):''}
  if(key==='run'){const end=Math.max(0,...items.map(i=>i.end??0));return end?T('fertig etwa ','done about ')+when(end):''}
  const known=items.filter(i=>i.remaining_minutes!=null),sum=known.reduce((a,i)=>a+i.remaining_minutes,0);
  return known.length?T('zusammen ','together ')+duration(sum)+(known.length<items.length?T(' und mehr',' and more'):''):'';
}
function groups(q){
  const tools=el('div',null,'grouptools'),list=[];
  for(const [word,open] of [[T('Alle aufklappen','Open all'),true],[T('Alle einklappen','Close all'),false]]){
    const b=el('button',word);b.type='button';
    b.onclick=()=>{for(const d of $('queue').querySelectorAll('details[data-group]')){opened[d.dataset.group]=open;d.open=open}};
    tools.append(b);
  }
  for(const [key,name,member] of GROUPS){
    const rows=q.items.map((item,i)=>[item,i]).filter(([item])=>member(item)&&(only==='done'||inQueue(item)));
    if(!rows.length||(only!=='all'&&only!==key))continue;
    const d=el('details'),s=el('summary');d.dataset.group=key;d.open=opened[key]||only===key;
    s.append(el('span',T(...name)),el('span',rows.length,'count'),el('small',groupNote(key,rows.map(r=>r[0]))));
    s.onclick=()=>{opened[key]=!d.open};
    const body=el('div'),nav=Parts.paged(body,'queue '+key,rows,([item,i])=>entry(item,i));
    d.append(s,body,...nav?[nav]:[]);list.push(d);
  }
  return[tools,...list];
}
// Reordering and the automatic start need the token of the server, the same as on the dashboard
// The link that server.py prints carries it behind #token=; it is kept and taken out of the address.
function linkToken(){
  const m=location.hash.match(/^#token=(.+)$/);if(!m)return;
  const token=decodeURIComponent(m[1]);$('token').value=token;
  try{localStorage.setItem('benchlab-token',token)}catch(e){}
  history.replaceState(null,'',location.pathname+location.search+'#queue');
}
try{$('token').value=localStorage.getItem('benchlab-token')??''}catch(e){}
async function change(action,key){
  const box=$('queuemessage'),token=$('token').value.trim(),say=text=>{box.textContent=text;box.hidden=!text};
  if(!token&&!ownComputer){say(T('Dieses Gerät ist noch nicht gekoppelt. Dazu „Gerät koppeln“ auf dem Testrechner oder auf einem gekoppelten Gerät wählen und den Code scannen.','This device is not paired yet. Press "Pair a device" on the test computer or on a paired device and scan the code.'));return}
  try{
    const r=await fetch('api/control',{method:'POST',headers:{'Content-Type':'application/json',...(token&&{'X-BenchLab-Token':token})},body:JSON.stringify({action,run:key??''})});
    if(!r.ok){say(r.status===401?T('Das Token stimmt nicht.','The token is wrong.'):T('Fehlgeschlagen.','Failed.'));return}
    const out=await r.json(),text=out.done?'':out.message.startsWith('busy: ')?T('Nicht gestartet: Es läuft schon ein Test oder eine Messung. Zwei Tests gleichzeitig verfälschen beide Ergebnisse.','Not started: a test or measurement is already running. Two tests at once spoil both results.'):out.message;
    say(text);if(text&&['launch','stop','reset','delete'].includes(action))alert(text);
    if(token)try{localStorage.setItem('benchlab-token',token)}catch(e){}
    state=Game.state(await (await fetch(api('state'),{cache:'no-store'})).json());queue();summary();
  }catch(e){say(T('Keine Antwort.','No answer.'))}
}
// the switch shows what is; a change that did not happen puts it back
$('pause').onchange=async()=>{await change($('pause').checked?'continue':'pause');automaticStart(state.queue)};
function automaticStart(q){
  const a=q?.auto;$('queuecontrol').hidden=!a||!(q.editable||a.active||a.paused);
  if(!a)return;
  $('autostate').textContent=a.paused?T('Automatischer Start: angehalten.','Automatic start: paused.')+(a.error?' '+a.error:''):
    a.active?T('Automatischer Start: an. Vorbereitete Tests starten in dieser Reihenfolge, sobald der Rechner frei ist.','Automatic start: on. Prepared tests start in this order as soon as the computer is free.'):
    T('Automatischer Start: aus (watch/queuerun.py läuft nicht). Die Reihenfolge wirkt nur auf die Anzeige.','Automatic start: off (watch/queuerun.py is not running). The order only changes what is shown.');
  const box=$('pause');box.hidden=!q.editable||!paired;box.checked=a.active&&!a.paused;box.disabled=!a.active&&!a.paused;
}
// ME-873: on the test computer itself, and on a device that has the token (ME-875), the link with the
// token as a QR code for a further phone or tablet
function pairing(show){
  const token=$('token').value.trim();
  return fetch(show?'api/pair?show=1':'api/pair',{cache:'no-store',headers:token?{'X-BenchLab-Token':token}:{}});
}
// on the test computer itself the buttons work without a token (ME-879)
let ownComputer=false;
// the buttons show only where they work: on the test computer and on a paired device
let paired=false;
function pairOffer(){
  pairing().then(async r=>{const out=r.ok?await r.json():{};ownComputer=!!out.local;$('pairbox').hidden=!out.possible;$('pairhint').hidden=r.ok;
    if(paired!==r.ok){paired=r.ok;if(state)queue()}}).catch(()=>{});
}
$('pair').onclick=async()=>{
  const box=$('paircode');
  if(!box.hidden){box.hidden=true;box.replaceChildren();$('pair').setAttribute('aria-expanded','false');return}
  const r=await pairing(true).catch(()=>null);if(!r?.ok)return;
  const out=await r.json();
  // drawn inline: the page's security policy allows no data: pictures. The server makes it from numbers only.
  if(out.svg){const code=el('div',null,'qr');code.innerHTML=out.svg;code.setAttribute('role','img');code.setAttribute('aria-label',T('QR-Code zum Koppeln','QR code to pair a device'));box.append(code)}
  box.append(el('p',T('Mit der Kamera von iPad oder iPhone scannen und die Seite öffnen. Danach hat das Gerät die Tasten. Wer den Code sieht, kann Tests anhalten und löschen.','Scan with the camera of the iPad or phone and open the page. The device then has the buttons. Whoever sees the code can stop and delete tests.'),'tiny'));
  box.hidden=false;$('pair').setAttribute('aria-expanded','true');
};
// Finished tests can be left out of the queue; the browser keeps the choice
let showDone=true;try{showDone=localStorage.getItem('showdone')!=='no'}catch(e){}
$('showdone').checked=showDone;
$('showdone').onchange=()=>{showDone=$('showdone').checked;try{localStorage.setItem('showdone',showDone?'yes':'no')}catch(e){}if(state)queue()};
const inQueue=item=>showDone||!isDone(item);
// Which tests the list shows: all, running, waiting or finished
let only='all';
for(const b of $('chips').children)b.onclick=()=>{only=b.dataset.only;if(!state)return;queue();($('queue').querySelector('details[data-group]')??$('queue')).scrollIntoView({behavior:'smooth'})};
// ME-967: a running test of the other game is named, with the way there
function otherGame(id){
  const box=$('othergame');if(box.dataset.other===(id??''))return;
  box.dataset.other=id??'';box.hidden=!id;box.replaceChildren();if(!id)return;
  otherLine(id,box);
}
function otherLine(id,box){
  const b=el('button',id==='go'?T('Zu Go wechseln','Switch to Go'):T('Zu Schach wechseln','Switch to chess'),'link');
  b.type='button';b.onclick=()=>Game.choose(id);
  box.append(id==='go'?T('Gerade läuft ein Go-Test. ','A Go test is running right now. '):T('Gerade läuft ein Schach-Test. ','A chess test is running right now. '),b);
  return box;
}
function queue(){
  $('showdonebox').hidden=!state.queue?.items.some(isDone);
  const q=state.queue,box=$('queue'),sum=$('queuesum');box.replaceChildren();sum.replaceChildren();
  automaticStart(q);
  otherGame(state.other);
  if(!q){box.append(el('p',T('Keine Warteschlange hinterlegt.','No queue stored.')));return}
  const all=q.total,pre=(flag,word,v)=>v==null?null:(flag?word+' ':'')+v;
  sum.append(el('p',T(`Noch offen: ${all.items} ${all.items===1?'Test':'Tests'}${all.unknown?`, davon ${all.unknown} ohne belegbare Dauer (nicht in der Summe)`:''}`,`Still open: ${all.items} ${all.items===1?'test':'tests'}${all.unknown?`, ${all.unknown} of them without a known duration (not in the sum)`:''}`),'strong'),
    facts([[T('Restzeit aller offenen Tests','Time left for all open tests'),pre(all.at_latest,T('höchstens','at most'),duration(all.remaining_minutes))],
      [T('Alles fertig','All finished'),pre(all.at_latest,T('spätestens','at the latest'),when(all.end))]]),...timeline(q));
  $('chips').hidden=!q.items.length;
  for(const b of $('chips').children)b.setAttribute('aria-pressed',String(b.dataset.only===only));
  if(q.items.length)box.append(...groups(q));
  $('queuenote').textContent=T('Zeiten in der Zeitzone dieses Geräts, laufend neu berechnet. Wartende Tests sind direkt hintereinander gerechnet; Pausen dazwischen verschieben alles. Ein SPRT kann lange vor der Partiegrenze entscheiden. Vorbereitete und laufende Tests erscheinen von selbst','Times in the time zone of this device, recalculated all the time. Waiting tests are counted back to back; pauses in between move everything. An SPRT can decide long before the game limit. Prepared and running tests appear by themselves')+(q.changed?T(', von Hand ergänzte Einträge Stand ',', entries added by hand as of ')+when(q.changed):'')+'.';
}

// Runs older than three days are not in the state; they are fetched when chosen for a replay
const loaded={};
const allRuns=()=>{const all=new Map();for(const r of [...state.runs,shownRun,...Object.values(loaded)])if(r&&!all.has(r.id))all.set(r.id,r);return[...all.values()]};
async function need(id){
  if(!id||id==='lichess'||goSource(id)||allRuns().some(r=>r.id===id))return;
  const r=await fetch(api('run','id='+encodeURIComponent(id)));if(!r.ok)return;
  loaded[id]=await r.json();if($('source').value===id)games();
}
// Go matches: their finished games are fetched when chosen, and again when more have been played
const goLists={};
const goSource=id=>id==='ogs'?{id}:(state.go_sources??[]).find(s=>s.id===id);
async function goNeed(id){
  if(id==='ogs')return;  // the list is part of the state
  const played=state.go.find(r=>r.id===id)?.played??0,have=goLists[id];
  if(have&&have.played===played)return;
  goLists[id]={played,games:have?.games??[],size:have?.size};
  const r=await fetch(api('games','id='+encodeURIComponent(id)));if(!r.ok){delete goLists[id];return}
  const d=await r.json();goLists[id]={played,games:d.games,size:d.size};if($('source').value===id)games(!!game||!!$('pick').value); // a game asked for stays chosen
}
const list=()=>$('source').value==='ogs'?state.ogs_games??[]:goSource($('source').value)?goLists[$('source').value]?.games??[]:$('source').value==='lichess'?state.lichess:allRuns().find(r=>r.id===$('source').value)?.finished??[];
function sources(){
  const known=allRuns(),want=[...known.map(r=>[r.id,explain(r).title]),...(state.go_sources??[]).map(s=>[s.id,s.title]),...(state.ogs_games?.length?[['ogs','OGS']]:[]),...(state.sources??[]).filter(s=>!known.some(r=>r.id===s.id)).map(s=>[s.id,s.title]),...(state.has_bot?[['lichess',T('Lichess-Bot','Lichess bot')]]:[])],key=JSON.stringify(want);
  if(key!==listed){const old=$('source').value;$('source').replaceChildren(...want.map(([v,t])=>new Option(t,v)));if(want.some(w=>w[0]===old))$('source').value=old;listed=key}
  if(game)games(true);else games();
}
function games(keep){
  const sel=$('pick');
  if(keep===true&&document.activeElement===sel)return;
  const id=$('source').value,isGo=!!goSource(id);
  if(isGo){goNeed(id);if(!list().length){game=null;emptyGo(goLists[id]?.size)}}else need(id);
  const old=sel.value;
  sel.replaceChildren(new Option(T('– wählen –','– choose –'),''),...list().map(g=>asis(new Option(`${isGo?g.n:g.n+1}: ${isGo?g.black:g.white} – ${isGo?g.white:g.black} ${g.result??''}${g.opening?' · '+g.opening:''}`,g.n))));
  if(keep===true){if(old!==''&&!list().some(g=>String(g.n)===old))sel.add(new Option(`${T('Partie','Game')} ${isGo?old:+old+1}`,old));sel.value=old}else if(list().length){sel.value=list()[0].n;load()}
}
async function load(){
  if($('pick').value==='')return;
  const r=await fetch(api('game',`run=${encodeURIComponent($('source').value)}&n=${$('pick').value}`));
  if(!r.ok)return;
  game=await r.json();at=game.plies.length-1;show();
  if(game.analysis==='waiting')awaitRates(game);
}
// ME-869: look again until the win rates of the game on the screen are there
function awaitRates(shown){
  setTimeout(async()=>{
    if(game!==shown)return;
    const r=await fetch(api('game',`run=${encodeURIComponent($('source').value)}&n=${$('pick').value}`)).catch(()=>null),next=r?.ok&&await r.json();
    if(game!==shown)return;
    if(next?.analysis==='done'){game=next;showGo()}else awaitRates(shown);
  },10000);
}
function emptyGo(size){
  goBoard($('rboard'),Array(size>1&&size<=25?size:19).fill('.'.repeat(size>1&&size<=25?size:19)));
  frames(true);
  for(const n of ['rmoves','rpgn','rinfo'])$(n).replaceChildren();
  for(const n of ['rmaterial','ropening'])$(n).textContent='';
  for(const n of ['rerror','reval','rclock'])$(n).hidden=true;
  $('rtitle').hidden=false;
  $('rtitle').textContent=T('Noch keine beendete Partie.','No finished game yet.');
  for(const n of ['rtop','rbottom']){player($(n),n==='rtop'?'black':'white','',null,null);outcome($(n),'')}
}
// ME-1095: the head of a frame and the figures of the move. The curve of chess has a line per program,
// that of Go one line for Black
function frames(go){
  $('rtitle').hidden=true;
  $('revaltitle').textContent=go?T('Gewinnwahrscheinlichkeit','Win rate'):T('Bewertung','Score');
  $('revalnote').replaceChildren(...go?[]:[el('i',null,'w'),T('Weiß','White'),el('i',null,'b'),T('Schwarz','Black')]);
  $('revalnote').title=go?'':T('Die Linien zeigen die Bewertung beider Programme. Senkrechte Striche: um mehr als 1,5 Bauern uneins. Ein Klick springt zum Zug.','The lines show the score of both programs. Vertical strokes: they disagree by more than 1.5 pawns. A click jumps to the move.');
  $('rtimesnote').textContent=go?T('oben Schwarz, unten Weiß','Black above, White below'):T('oben Weiß, unten Schwarz','White above, Black below');
  $('rboard').setAttribute('aria-label',go?T('Go-Brett','Go board'):T('Schachbrett','Chessboard'));
}
function moveFacts(list){
  $('rinfo').replaceChildren(...list.map(([name,value])=>{const d=el('div');d.append(el('dt',name),el('dd',value??'–'));return d}));
}
// what stands beside a player: 1, 0 or ½ in chess; in Go how the winner won
function outcome(node,text,win){const e=node.children[3];e.textContent=text;e.classList.toggle('win',!!win)}
function chessOutcome(result,white){
  const [w,b]=String(result).split('-'),mine=white?w:b;
  return mine==='1/2'?['½']:mine==='1'||mine==='0'?[mine,mine==='1']:[''];
}
function goOutcome(result,colour){
  const r=String(result??''),[side,how]=r.split('+');
  if(/^(0|draw|jigo)$/i.test(r))return ['Jigo'];
  if(side!==colour)return [''];
  const by={R:T('Sieg durch Aufgabe','Wins by resignation'),T:T('Sieg durch Zeit','Wins on time')}[how?.[0]];
  const points=Number(how);
  return [by??(how&&!isNaN(points)?T(`Sieg mit ${num(points)}`,`Wins by ${num(points)}`):T('Sieg','Wins')),true];
}
function showGo(){
  const t=game.tags,p=game.plies[at],black=c=>c==='b'?T('Schwarz','Black'):T('Weiß','White');
  goBoard($('rboard'),p.board,p.last);frames(true);
  $('rclock').hidden=!game.plies.some(q=>q.time!=null);times($('rtimes'),game.plies,at);
  // ME-869: win rates computed afterwards, Black upwards
  const rates=game.plies.map((q,i)=>({ply:i,score:(q.winrate-50)*.12})).filter(q=>!isNaN(q.score));
  $('rcurve').toggleAttribute('hidden',!rates.length);if(rates.length)curve($('rcurve'),rates,game.plies.length-1,at,null,i=>{at=Math.max(0,Math.min(game.plies.length-1,i));showGo()});
  const own=game.analysis!=='done';  // GO-19: what the engines said while they played
  $('revalnote').textContent=rates.length?T('oben Schwarz, unten Weiß · ','Black above, White below · ')+(own?T('aus der Suche der Engines','from the search of the engines'):T('nachträglich berechnet','computed afterwards')):'';
  const waiting=!rates.length&&game.analysis==='waiting';
  $('rgonote').hidden=!waiting;$('rgonote').textContent=waiting?T('Wird berechnet, sobald kein Test läuft.','Computed as soon as no test runs.'):'';
  $('reval').hidden=!rates.length&&!waiting;
  $('rmaterial').textContent=T(`Gefangene Steine: Schwarz ${p.captured.b}, Weiß ${p.captured.w}`,`Stones captured: Black ${p.captured.b}, White ${p.captured.w}`);
  $('rpgn').replaceChildren();$('ropening').textContent='';$('rerror').hidden=true;
  player($('rtop'),'black',t.Black,null,null);player($('rbottom'),'white',t.White,null,null);
  outcome($('rtop'),...goOutcome(t.Result,'B'));outcome($('rbottom'),...goOutcome(t.Result,'W'));
  const move=m=>m==='pass'?T('passt','passes'):m;
  moveFacts([[T('Zug','Move'),at?`${at} · ${black(p.last.color)} ${move(p.last.move)}`:T('Anfangsstellung','Start position')],
    [T('Sieg Schwarz','Black wins'),p.winrate!=null?num(p.winrate,0)+' %':null],
    [T('Zugzeit','Move time'),p.time!=null?num(p.time,2)+' s':null],
    [T('Brett','Board'),`${game.size}×${game.size}`]]);
  // one item per move number, as in chess: number, Black, White
  moveList($('rmoves'),game.plies.map(q=>({san:q.last&&move(q.last.move)})),at,i=>{at=i;showGo()});
}
function show(){
  if(!game){board($('rboard'),START);return}
  if(game.go)return showGo();
  frames(false);
  const t=game.tags,p=game.plies[at];
  board($('rboard'),p.fen,p.lm);$('rmaterial').textContent=material(p.fen);
  $('rpgn').replaceChildren(pgnLink($('source').value,$('pick').value,T('PGN dieser Partie','PGN of this game')),pgnLink($('source').value,null,T('PGN aller Partien','PGN of all games')));
  const clockOf=c=>{for(let i=at;i>0;i--)if(game.plies[i].clock!=null&&(i%2===1)===(c==='w'))return game.plies[i].clock;return null};
  player($('rbottom'),'white',t.White,null,clockOf('w'));player($('rtop'),'black',t.Black,null,clockOf('b'));
  outcome($('rbottom'),...chessOutcome(t.Result,true));outcome($('rtop'),...chessOutcome(t.Result,false));
  $('ropening').textContent=[t.ECO,t.Opening].filter(Boolean).join(' ');
  moveFacts([[T('Zug','Move'),at?`${Math.ceil(at/2)}${at%2?'.':'…'} ${p.san}`:T('Anfangsstellung','Start position')],
    [T('Bewertung','Score'),score(p)],[T('Tiefe','Depth'),p.depth||null],[T('Zugzeit','Move time'),p.time!=null?num(p.time,2)+' s':null]]);
  $('rerror').textContent=game.error??'';$('rerror').hidden=!game.error;
  const points=game.plies.map((q,i)=>({...q,ply:i})).filter(q=>q.score!=null||q.mate!=null);
  $('reval').hidden=!points.length;$('rgonote').hidden=true;$('rcurve').removeAttribute('hidden');
  curve($('rcurve'),points,game.plies.length-1,at,game.plies[0].fen.split(' ')[1]!=='b',go);
  $('rclock').hidden=false;times($('rtimes'),game.plies,at);
  moveList($('rmoves'),game.plies,at,i=>{at=i;show()});
}
const go=i=>{if(game){at=Math.max(0,Math.min(game.plies.length-1,i));show()}};
$('first').onclick=()=>go(0);$('prev').onclick=()=>go(at-1);$('next').onclick=()=>go(at+1);$('last').onclick=()=>go(1e9);
$('loadarchive').onclick=loadArchive;
$('source').onchange=()=>{games();allGames()};$('pick').onchange=load;
document.addEventListener('keydown',e=>{if(e.target.tagName==='SELECT')return;if(e.key==='ArrowLeft')go(at-1);if(e.key==='ArrowRight')go(at+1)});

// ?game=<run>:<number> (from the game list of the dashboard) opens that game once
let asked=new URLSearchParams(location.search).get('game');
// ?test=<run> (from the log, ME-888) opens what that test has: the games of a Go match, else its figures
let test=new URLSearchParams(location.search).get('test');
// ?entry=<folder or title> (from the dashboard) marks that entry of the queue
let wanted=new URLSearchParams(location.search).get('entry');
function linked(){
  if(test){const id=test;test=null;openTest(id)}
  if(wanted!==null&&state.queue){const key=wanted;wanted=null;openEntry(key)}
  const m=asked?.match(/^(.*):(\d+)$/);asked=null;
  if(m)show_game(m[1],+m[2]);
}
async function refresh(){
  if(!document.hidden)try{
    const r=await fetch(api('state'),{cache:'no-store'});if(!r.ok)throw 0;
    state=Game.state(await r.json());got=Date.now();$('offline').hidden=true;Game.saved(r);
    // what stands above may grow or shrink: the section looked at stays where it is
    const middle=innerHeight/2,held=[...document.querySelectorAll('.view section')].find(e=>{const b=e.getBoundingClientRect();return b.height&&b.top<=middle&&b.bottom>middle});
    const was=held?.getBoundingClientRect().top;
    summary();home();bot();ogsBot();runs();progress();testsuites();versions();events();balance();machine();queue();sources();opponents();health();allGames();dense();linked();view();
    if(held&&scrollY>0){const moved=held.getBoundingClientRect().top-was;if(moved)scrollBy({top:moved,behavior:'instant'})}
  }catch(e){$('offline').hidden=false}
  setTimeout(refresh,3000);
}
board($('rboard'),START);
addEventListener('hashchange',()=>{linkToken();pairOffer();view();scrollTo(0,0)});linkToken();pairOffer();view();
refresh();setInterval(clocks,500);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-got>5000)fetch(api('state')).then(r=>r.json()).then(s=>{state=s;got=Date.now();bot()}).catch(()=>{})});
})();
// The header stays at the top on wide screens: what is scrolled to must not end up behind it
{const head=document.querySelector('header.top');new ResizeObserver(()=>{document.documentElement.style.scrollPaddingTop=getComputedStyle(head).position==='sticky'?head.offsetHeight+'px':''}).observe(head)}
