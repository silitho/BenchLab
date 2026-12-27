'use strict';
(()=>{
// Dashboards over the figures of the spectator page: overview, running SPRT, SPSA, engine, opponents.
const $=i=>document.getElementById(i);
const pick=v=>v==='de'||v==='en'?v:null;
let stored=null;try{stored=localStorage.getItem('lang')}catch(e){}
const LANG=pick(new URLSearchParams(location.search).get('lang'))??pick(stored)??pick(document.documentElement.dataset.default)??(navigator.language.toLowerCase().startsWith('de')?'de':'en');
const T=(de,en)=>LANG==='de'?de:en,LOCALE=T('de-DE','en-GB');
document.documentElement.lang=LANG;
$('lang').textContent=T('English','Deutsch');
$('lang').onclick=()=>{const other=T('en','de');try{localStorage.setItem('lang',other)}catch(e){}const u=new URL(location.href);u.searchParams.set('lang',other);location.replace(u)};
$('live').textContent=T('Zuschauerseite','Spectator page');$('live').href='./?lang='+LANG;
$('offline').textContent=T('Keine Verbindung zum Testrechner. Die Anzeige steht.','No connection to the test computer. The page has stopped updating.');

const el=(tag,cls,...kids)=>{const e=document.createElement(tag);if(cls)e.className=cls;e.append(...kids.filter(k=>k!=null&&k!==false).map(k=>k instanceof Node?k:String(k)));return e};
const num=(v,d=1)=>v==null?'–':v.toLocaleString(LOCALE,{minimumFractionDigits:d,maximumFractionDigits:d});
const signed=(v,d=1)=>v==null?'–':(v>0?'+':'')+num(v||0,d);
const tone=v=>v==null?'':v<0?'down':'up';
const day=t=>new Date(t*1000).toLocaleDateString(LOCALE,{day:'2-digit',month:'2-digit'});
const clock=t=>new Date(t*1000).toLocaleString(LOCALE,{weekday:'short',hour:'2-digit',minute:'2-digit'});
const duration=m=>m==null?null:m>=2880?num(m/1440,1)+T(' Tage',' days'):m>=90?num(m/60,1)+T(' Stunden',' hours'):num(m,0)+T(' Minuten',' minutes');
const nps=v=>v==null?'–':v>=1e6?num(v/1e6,2)+T(' Mio.',' M'):num(v/1e3,0)+T(' Tsd.',' k');
const card=(title,note,...kids)=>el('section','card',el('h2','',title),note&&el('p','dim',note),...kids);
const tile=(label,value,note,cls,extra)=>el('section','card',el('span','label',label),el('span','big '+(cls??''),value),extra,el('p','dim',note));
const table=(head,rows)=>el('div','scroll',el('table','',el('tr','',...head.map(h=>el('th','',h))),...rows.map(r=>el('tr','',...r.map(c=>el('td','',c??'–'))))));
const SVG='http://www.w3.org/2000/svg';
const node=(name,attrs)=>{const e=document.createElementNS(SVG,name);for(const k in attrs)e.setAttribute(k,attrs[k]);return e};

// A line chart. points: [{x, y, error?, cls?}], rules: [[y, label]] horizontal lines. dots: mark every point.
function chart(points,{rules=[],dots=false,digits=1,height=220,from,to,label}={}){
  if(!points.length)return el('p','dim',T('Noch keine Werte.','No values yet.'));
  const ys=points.flatMap(p=>[p.y-(p.error??0),p.y+(p.error??0)]).concat(rules.map(r=>r[0]));
  let lo=Math.min(...ys),hi=Math.max(...ys);const pad=(hi-lo||1)*.12;lo-=pad;hi+=pad;
  const x0=points[0].x,x1=points[points.length-1].x,x=v=>x1===x0?50:(v-x0)/(x1-x0)*100,y=v=>100-(v-lo)/(hi-lo)*100;
  const box=el('div','chart'),svg=node('svg',{viewBox:'0 0 100 100',preserveAspectRatio:'none','aria-hidden':'true'});
  box.style.setProperty('--h',height+'px');box.setAttribute('role','img');
  const last=points[points.length-1];
  box.setAttribute('aria-label',`${label??''} ${T('letzter Wert','latest value')} ${num(last.y,digits)}`);
  svg.append(node('line',{x1:0,x2:100,y1:100,y2:100}));
  for(const [v] of rules)svg.append(node('line',{x1:0,x2:100,y1:y(v),y2:y(v),class:v===0?'zero':'rule'}));
  for(const p of points)if(p.error!=null)svg.append(node('line',{x1:x(p.x),x2:x(p.x),y1:y(p.y-p.error),y2:y(p.y+p.error),class:'err'}));
  if(points.length>1)svg.append(node('polyline',{points:points.map(p=>`${x(p.x).toFixed(2)},${y(p.y).toFixed(2)}`).join(' ')}));
  box.append(svg);
  for(const [v,text] of rules)if(text){const s=el('span','',text);s.style.top=y(v)+'%';box.append(s)}
  for(const p of dots?points:[last]){const d=el('i',p.cls??'');d.style.left=x(p.x)+'%';d.style.top=y(p.y)+'%';box.append(d)}
  const wrap=el('div','',box);
  if(from!=null||to!=null)wrap.append(el('div','ends',el('span','',from??''),el('span','',to??'')));
  return wrap;
}

const testName=r=>r.title??r.id.split('/').pop();
const sprts=s=>s.runs.filter(r=>r.sprt);
const decided=r=>r.sprt.llr==null?null:r.sprt.llr>=r.sprt.upper?'accepted':r.sprt.llr<=r.sprt.lower?'rejected':null;
// Forecast from the drift of the LLR so far; the LLR is a random walk, so this is rough.
function forecast(run){
  const p=run.sprt,n=run.stats.games,llr=p.llr,rate=run.pace?.per_minute;
  if(!run.running||llr==null||decided(run))return null;
  if(n<200||Math.abs(llr)<0.3)return T('Restzeit noch nicht abschätzbar.','Time left cannot be estimated yet.');
  const total=Math.round(n*(llr>0?p.upper:p.lower)/llr),word=llr>0?T('Annahme','acceptance'):T('Ablehnung','rejection');
  if(run.total&&total>run.total)return T('Bis zur Partiegrenze ist keine Entscheidung zu erwarten.','No decision is expected up to the game limit.');
  return T(`${word} nach etwa ${num(total,0)} Partien`,`${word} after about ${num(total,0)} games`)+(rate?T(`, noch etwa ${duration(Math.round((total-n)/rate))}`,`, about ${duration(Math.round((total-n)/rate))} left`):'')+T(' (grob).',' (rough).');
}
function llrBar(run){
  const p=run.sprt,bar=el('div','bar'),fill=el('i'),bound=(p.llr??0)>=0?p.upper:p.lower,share=Math.min(1,Math.abs((p.llr??0)/bound))*50;
  fill.style.left=((p.llr??0)>=0?50:50-share)+'%';fill.style.width=share+'%';bar.append(fill,el('b'));
  bar.setAttribute('role','img');bar.setAttribute('aria-label',T(`${num(share*2,0)} Prozent des Wegs zur ${bound>0?'Annahme':'Ablehnung'}`,`${num(share*2,0)} percent of the way to ${bound>0?'acceptance':'rejection'}`));
  return bar;
}

function overview(s){
  const running=s.runs.filter(r=>r.running),run=sprts(s).find(r=>r.running),week=s.time-7*86400;
  const recent=s.progress.filter(r=>r.date>week),count=v=>recent.filter(r=>r.verdict===v).length;
  // Measured versions (history.py series) if there are any, otherwise the sum of the accepted tests.
  let sum=0;const measured=s.versions.length>1;
  const curve=measured?s.versions.map((v,i)=>({x:i,y:v.total,cls:i?tone(v.elo):'',name:v.label}))
    :s.progress.filter(r=>r.verdict==='angenommen').map((r,i)=>({x:i+1,y:sum+=r.elo,cls:'up',name:testName(r)}));
  if(!measured&&curve.length)curve.unshift({x:0,y:0,name:T('Start','Start')});
  const health=[...s.health].reverse().filter(h=>h.nps);
  const tiles=el('div','tiles',
    run?tile(T('Läuft gerade · ','Running now · ')+testName(run),'LLR '+num(run.sprt.llr,2),`${num(run.stats.games,0)} ${T('Partien','games')} · ${signed(run.stats.elo)} ± ${num(run.stats.error)} Elo. ${forecast(run)??''}`,'',llrBar(run))
       :tile(T('Läuft gerade','Running now'),running.length?testName(running[0]):T('Nichts','Nothing'),running.length?`${num(running[0].stats.games,0)} ${T('Partien','games')}`:T('Kein Match aktiv.','No match is active.')),
    tile(measured?T('Stärke seit ','Strength since ')+s.versions[0].label:T('Angenommene Änderungen','Accepted changes'),curve.length?signed(curve[curve.length-1].y,0)+' Elo':'–',
      measured?T(`${s.versions.length-1} Versionen verglichen, davon ${s.versions.filter(v=>v.elo<0).length} schwächer`,`${s.versions.length-1} versions compared, ${s.versions.filter(v=>v.elo<0).length} of them weaker`):T('Summe der angenommenen SPRT-Tests, eine Obergrenze','Sum of the accepted SPRT tests, an upper limit'),curve.length?tone(curve[curve.length-1].y):''),
    tile(T('Tests in 7 Tagen','Tests in 7 days'),num(recent.length,0),T(`${count('angenommen')} angenommen · ${count('abgelehnt')} abgelehnt · ${count(null)} ohne Entscheidung`,`${count('angenommen')} accepted · ${count('abgelehnt')} rejected · ${count(null)} undecided`)),
    tile(T('Rechentempo','Speed'),health.length?nps(health[0].nps):'–',T('Knoten je Sekunde im letzten Test','Nodes per second in the latest test')));
  const events=[...s.progress].reverse().filter(r=>r.verdict).slice(0,8).map(r=>{
    const good=r.verdict==='angenommen';
    return el('li','',el('span','sign'+(good?'':' down'),good?'↑':'↓'),el('div','',el('b','',testName(r)),
      el('small','',`${day(r.date)} · ${good?T('angenommen','accepted'):T('abgelehnt','rejected')} · ${signed(r.elo)} Elo · ${num(r.games,0)} ${T('Partien','games')}`)));
  });
  const open=(s.queue?.items??[]).filter(q=>!q.state.includes('erledigt')&&q.state!=='läuft').slice(0,6);
  return[tiles,el('div','cols',
    el('section','card wide',el('h2','',measured?T('Elo je Version','Elo per version'):T('Summe der angenommenen Änderungen','Sum of accepted changes')),
      chart(curve,{rules:[[0,'']],dots:true,digits:0,height:280,from:curve[0]?.name,to:curve[curve.length-1]?.name,label:'Elo'}),
      measured&&table(T(['Version','Elo zur vorigen','± (95 %)','Summe'],['Version','Elo to the one before','± (95 %)','Sum']),[...s.versions].reverse().map(v=>[v.label,v.games?signed(v.elo,0):'–',v.games?num(v.error,0):'–',signed(v.total,0)]))),
    el('section','card narrow',el('h2','',T('Gewinne und Rückschritte','Gains and setbacks')),events.length?el('ol','events',...events):el('p','dim',T('Noch kein entschiedener Test.','No decided test yet.')))),
    card(T('Als Nächstes in der Warteschlange','Next in the queue'),null,open.length?el('div','queue',...open.map(q=>el('div','',el('b','',q.title),el('p','dim',q.end?T('fertig etwa ','done about ')+clock(q.end):''))))
      :el('p','dim',T('Die Warteschlange ist leer.','The queue is empty.')))];
}

function sprtBoard(s){
  const list=sprts(s);
  if(!list.length)return[card(T('Laufender SPRT','Running SPRT'),T('Zurzeit läuft kein SPRT und keiner ist kürzlich beendet.','No SPRT is running or recently finished.'))];
  return list.map(run=>{
    const p=run.sprt,st=run.stats,done=decided(run),curve=run.history.llr.map(([x,y])=>({x,y}));
    return el('section','card',el('h2','',testName(run)),
      el('p','dim',`${run.running?T('läuft','running'):T('beendet oder angehalten','ended or stopped')} · ${done==='accepted'?T('angenommen','accepted'):done==='rejected'?T('abgelehnt','rejected'):T('noch ohne Entscheidung','not decided')} · [${p.elo0}, ${p.elo1}] nElo`),
      llrBar(run),
      el('div','tiles',tile('LLR',num(p.llr,2),`${T('Grenzen','Bounds')} ${num(p.lower,2)} / ${num(p.upper,2)}`),
        tile(T('Partien','Games'),num(st.games,0),`${st.wins} / ${st.draws} / ${st.losses} ${T('(S / R / N)','(W / D / L)')}`),
        tile('Elo',signed(st.elo),`± ${num(st.error)} (95 %)`,tone(st.elo)),
        tile(T('Restzeit (Partiegrenze)','Time left (game limit)'),duration(run.pace?.remaining_minutes)??'–',forecast(run)??(run.pace?.per_minute?num(run.pace.per_minute)+T(' Partien je Minute',' games per minute'):''))),
      el('h3','',T('LLR-Verlauf bis zur Grenze','LLR on its way to a bound')),
      chart(curve,{rules:[[p.upper,T('angenommen','accepted')],[0,''],[p.lower,T('abgelehnt','rejected')]],digits:2,height:260,
        from:curve.length>1?T('Partie ','Game ')+curve[0].x:'',to:curve.length?T('Partie ','Game ')+curve[curve.length-1].x:'',label:'LLR'}));
  });
}

function spsaBoard(s){
  if(!s.tuning.length)return[card('SPSA',T('Keine Abstimmung gefunden. Die Kurven erscheinen, wenn die Ausgabe von spsa.py in einer .log-, .txt- oder .out-Datei im Testordner landet.','No tuning found. The curves appear when the output of spsa.py goes into a .log, .txt or .out file in the test folder.'))];
  return s.tuning.map(t=>el('section','card',el('h2','',t.id.split('/').pop()),
    el('p','dim',`${t.running?T('läuft','running'):T('beendet oder angehalten','ended or stopped')} · ${T('Runde','iteration')} ${num(t.iteration,0)} / ${num(t.total,0)}${t.remaining_minutes!=null?T(' · noch etwa ',' · about ')+duration(t.remaining_minutes)+T('',' left'):''}`),
    el('div','tiles',...t.params.map(p=>{
      // Settled: how far the value still moved in the last fifth of the run, compared with its whole way.
      const all=p.points.map(q=>q[1]),tail=all.slice(-Math.max(2,Math.ceil(all.length/5))),move=Math.max(...tail)-Math.min(...tail),range=Math.max(...all)-Math.min(...all);
      return el('section','card',el('span','label',p.name),el('span','big',num(p.now,0)),
        el('p','dim',`${T('Start','Start')} ${num(p.start,0)} · ${all.length<5?T('zu wenige Werte','too few values'):range&&move<=range*.15?T('pendelt sich ein','settling'):T('bewegt sich noch','still moving')}`),
        chart(p.points.map(([x,y])=>({x,y})),{rules:[[p.start,'']],digits:0,height:110,label:p.name}));
    }))));
}

function engineBoard(s){
  const rows=s.health;
  if(!rows.length)return[card(T('Engine-Zustand','Engine health'),T('Noch keine gespeicherten Tests.','No stored tests yet.'))];
  const series=(key,title,digits,scale=1)=>{
    const points=rows.map((r,i)=>({x:i,y:r[key]==null?null:r[key]/scale})).filter(p=>p.y!=null);
    return el('section','card',el('h2','',title),chart(points,{dots:points.length<40,digits,height:170,from:day(rows[0].date),to:day(rows[rows.length-1].date),label:title}));
  };
  const failures=r=>r.time==null?null:r.time+r.crash+r.stall+r.illegal;
  const known=rows.filter(r=>failures(r)!=null),bad=known.filter(r=>failures(r)>0),total=k=>known.reduce((a,r)=>a+r[k],0);
  return[el('div','tiles',tile(T('Zeitverluste','Time losses'),known.length?num(total('time'),0):'–',T(`in ${known.length} Tests mit Protokoll`,`in ${known.length} tests with a log`),total('time')?'down':''),
      tile(T('Abstürze und Hänger','Crashes and hangs'),known.length?num(total('crash')+total('stall'),0):'–',T(`Fehler in ${bad.length} ${bad.length===1?'Test':'Tests'}`,`failures in ${bad.length} ${bad.length===1?'test':'tests'}`),total('crash')+total('stall')?'down':''),
      tile(T('Illegale Züge','Illegal moves'),known.length?num(total('illegal'),0):'–',T('nur die geprüfte Fassung','the version under test only'),total('illegal')?'down':'')),
    el('div','tiles',series('nps',T('Knoten je Sekunde (Millionen)','Nodes per second (millions)'),2,1e6),series('depth',T('Suchtiefe je Zug','Search depth per move'),1)),
    card(T('Je Test','Per test'),T('Tempo und Tiefe sind nur bei gleicher Bedenkzeit, gleichem Rechner und gleicher Zahl gleichzeitiger Partien vergleichbar.','Speed and depth compare only with the same time control, computer and number of games at once.'),
      table(T(['Datum','Test','Version','Knoten/s','Tiefe','Zeit','Absturz','Hänger','Illegal'],['Date','Test','Version','Nodes/s','Depth','Time','Crash','Hang','Illegal']),
        [...rows].reverse().map(r=>[day(r.date),testName(r),r.version,nps(r.nps),num(r.depth),r.time,r.crash,r.stall,r.illegal])))];
}

function opponentBoard(s){
  if(!s.opponents.length)return[card(T('Gegnervergleich','Opponents'),T('Noch kein Match gegen fremde Engines. Starte eines mit: sprt.py start --new … --opponent … --games 400','No match against other engines yet. Start one with: sprt.py start --new … --opponent … --games 400'))];
  const names=[...new Set(s.opponents.map(o=>o.opponent))].sort();
  return[el('div','tiles',...names.map(name=>{
      const rows=s.opponents.filter(o=>o.opponent===name),last=rows[rows.length-1];
      const points=rows.map((r,i)=>({x:i,y:r.elo,error:r.error,cls:tone(r.elo)})).filter(p=>p.y!=null);
      return el('section','card',el('h2','',name),el('span','big '+tone(last.elo),last.elo==null?num(last.score)+' %':signed(last.elo,0)+' Elo'),
        el('p','dim',`${last.version??testName(last)} · ${last.wins} / ${last.draws} / ${last.losses}`),
        chart(points,{rules:[[0,'']],dots:true,digits:0,height:150,from:day(rows[0].date),to:day(last.date),label:name}));
    })),
    card(T('Alle Ergebnisse','All results'),T('Elo aus Sicht der eigenen Engine gegen den Gegner. Der Bereich ist aus einzelnen Partien gerechnet.','Elo of your engine against the opponent. The range is calculated from single games.'),
      table(T(['Datum','Gegner','Version','Partien','S / R / N','Punkte','Elo','± (95 %)'],['Date','Opponent','Version','Games','W / D / L','Score','Elo','± (95 %)']),
        [...s.opponents].reverse().map(o=>[day(o.date),o.opponent,o.version,num(o.games,0),`${o.wins} / ${o.draws} / ${o.losses}`,num(o.score)+' %',signed(o.elo,0),num(o.error,0)])))];
}

const TABS=[['overview',T('Übersicht','Overview'),overview],['sprt','SPRT',sprtBoard],['spsa','SPSA',spsaBoard],['engine','Engine',engineBoard],['opponents',T('Gegner','Opponents'),opponentBoard]];
let state=null,shown='';
function show(){
  const tab=TABS.find(t=>'#'+t[0]===location.hash)??TABS[0];
  for(const a of $('tabs').children)a.setAttribute('aria-current',a.hash==='#'+tab[0]?'page':'false');
  const on=$('tabs').querySelector('[aria-current=page]'),nav=$('tabs');
  nav.scrollLeft=Math.max(0,on.offsetLeft+on.offsetWidth-nav.clientWidth+16);
  if(!state)return;
  const {time,machine,bot,lichess,...rest}=state,key=tab[0]+JSON.stringify(rest);
  if(key===shown)return;shown=key;
  $('main').replaceChildren(...tab[2](state));
}
for(const [id,name] of TABS){const a=el('a','',name);a.href='#'+id;$('tabs').append(a)}
addEventListener('hashchange',()=>{show();scrollTo(0,0)});
async function refresh(){
  if(!document.hidden)try{
    const r=await fetch('api/state?lang='+LANG,{cache:'no-store'});if(!r.ok)throw 0;
    state=await r.json();$('offline').hidden=true;show();
  }catch(e){$('offline').hidden=false}
  setTimeout(refresh,5000);
}
show();refresh();
})();
