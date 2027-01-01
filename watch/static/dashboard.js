'use strict';
(()=>{
// Dashboards over the figures of the spectator page: overview, running SPRT, SPSA, engine, opponents.
const $=i=>document.getElementById(i);
const pick=v=>v==='de'||v==='en'?v:null;
let stored=null;try{stored=localStorage.getItem('lang')}catch(e){}
const LANG=pick(new URLSearchParams(location.search).get('lang'))??pick(stored)??pick(document.documentElement.dataset.default)??(navigator.language.toLowerCase().startsWith('de')?'de':'en');
const T=(de,en)=>LANG==='de'?de:en,LOCALE=T('de-DE','en-GB');
document.documentElement.lang=LANG;
// Names, moves and program output stay as they are when the browser translates the page
const asis=e=>(e.setAttribute('translate','no'),e);
$('tour').textContent=T('Turniere','Tournaments');$('tour').href='tournament?lang='+LANG;
$('live').textContent=T('Zuschauerseite','Spectator page');$('live').href='./?lang='+LANG;
$('offline').textContent=T('Keine Verbindung zum Testrechner. Die Anzeige steht.','No connection to the test computer. The page has stopped updating.');

const el=(tag,cls,...kids)=>{const e=document.createElement(tag);if(cls)e.className=cls;e.append(...kids.filter(k=>k!=null&&k!==false).map(k=>k instanceof Node?k:String(k)));return e};
const kp=text=>asis(el('span','',text??'–'));
const num=(v,d=1)=>v==null?'–':v.toLocaleString(LOCALE,{minimumFractionDigits:d,maximumFractionDigits:d});
const signed=(v,d=1)=>v==null?'–':(v>0?'+':'')+num(v||0,d);
const tone=v=>v==null?'':v<0?'down':'up';
const day=t=>new Date(t*1000).toLocaleDateString(LOCALE,{day:'2-digit',month:'2-digit'});
const clock=t=>{const d=new Date(t*1000),part=T(['nachts','vormittags','nachmittags','abends'],['night','morning','afternoon','evening'])[Math.floor(d.getHours()/6)],far=t*1000-Date.now()>864e5;
  return d.toLocaleString(LOCALE,{weekday:'short',day:'2-digit',month:'2-digit',...far?{}:{hour:'2-digit',minute:'2-digit'}})+(far?', '+part:'')};
// Durations read the same everywhere: days, hours and minutes; hours and minutes without a whole day
const duration=m=>{if(m==null)return null;m=Math.round(m);const d=Math.floor(m/1440),h=Math.floor(m/60)%24,r=m%60;
  return [d?d+' '+(d===1?T('Tag','day'):T('Tage','days')):'',d||h?h+T(' Std.',' h'):'',r+T(' Min.',' min')].filter(Boolean).join(' ')};
const nps=v=>v==null?'–':v>=1e6?num(v/1e6,2)+T(' Mio.',' M'):num(v/1e3,0)+T(' Tsd.',' k');
const card=(title,note,...kids)=>el('section','card',el('h2','',title),note&&el('p','dim',note),...kids);
const none=(title,note)=>{const c=card(title,note);c.className='card none';return c};
// A long value (the name of a run) is set smaller, so that it does not make the whole row tall
const tile=(label,value,note,cls,extra)=>el('section','card',el('span','label',label),el('span','big '+(cls??'')+(String(value).length>16?' long':''),value),extra,el('p','dim',note));
// Tables with many named columns become one block per row on a phone (class "stack")
const NAMES=['Test','Lauf','Match','Name','Programm','Program','Engine','Gegner','Opponent'];
const cell=(c,label)=>{const e=el('td',NAMES.includes(label)?'wide':'',c??'–');e.dataset.label=label;return e};
const table=(head,rows)=>el('div','scroll',el('table',head.length>4&&head.every(h=>typeof h==='string'&&h)?'stack':'',el('tr','',...head.map(h=>el('th','',h))),...rows.map(r=>el('tr','',...r.map((c,i)=>cell(c,String(head[i].textContent??head[i])))))));
const SVG='http://www.w3.org/2000/svg';
const node=(name,attrs)=>{const e=document.createElementNS(SVG,name);for(const k in attrs)e.setAttribute(k,attrs[k]);return e};

const testLink=id=>id?`./?lang=${LANG}&test=${encodeURIComponent(id)}#results`:null;
// The tooltip that is open, so that it is still there after the page has drawn its figures again
const held={key:null,i:0};
const closeTips=()=>{held.key=null;for(const n of document.querySelectorAll('.chart .tip,.chart .mark'))n.hidden=true};
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.chart'))closeTips()});
// ME-930: pointing at a chart shows the nearest value; a click leads to its test
function hover(box,points,x,y,key,lines,link){
  const mark=el('b','mark'),tip=el('div','tip');let at=-1,touch=false;
  mark.hidden=tip.hidden=true;tip.setAttribute('aria-live','polite');box.append(mark,tip);box.tabIndex=0;
  const put=i=>{
    at=i;held.key=key;held.i=i;
    const p=points[i],left=x(p.x),href=link(p),a=href&&el('a','',T('Test öffnen ›','Open the test ›'));
    if(a)a.href=href;
    mark.style.left=left+'%';tip.style.left=left+'%';tip.style.top=y(p.y)+'%';tip.style.setProperty('--x',-left+'%');
    tip.replaceChildren(...lines(p,i).map((t,n)=>el(n?'div':'b','',t)),...a?[a]:[]);
    mark.hidden=tip.hidden=false;box.classList.toggle('linked',!!href);
  };
  const nearest=e=>{const r=box.getBoundingClientRect(),to=(e.clientX-r.left)/r.width*100;
    let best=0;points.forEach((p,i)=>{if(Math.abs(x(p.x)-to)<Math.abs(x(points[best].x)-to))best=i});return best};
  box.onpointerdown=e=>{touch=e.pointerType==='touch'};
  box.onpointermove=e=>{if(!e.target.closest('.tip'))put(nearest(e))};
  // A finger "leaves" when it is lifted; the tooltip stays until something else is tapped
  box.onpointerleave=e=>{if(e.pointerType!=='touch')closeTips()};
  box.onclick=e=>{if(e.target.closest('.tip'))return;const i=nearest(e);put(i);const href=link(points[i]);if(href&&!touch)location.href=href};
  box.onfocus=()=>{if(at<0)put(points.length-1)};
  box.onkeydown=e=>{
    const step={ArrowLeft:-1,ArrowRight:1}[e.key];
    if(step){e.preventDefault();put(Math.max(0,Math.min(points.length-1,(at<0?points.length-1:at+step))))}
    else if(e.key==='Escape')closeTips();
    else if(e.key==='Enter'&&at>=0&&e.target===box&&link(points[at]))location.href=link(points[at]);
  };
  if(held.key===key&&points[held.i])put(held.i);
}

// A line chart. points: [{x, y, error?, cls?, tip?, href?}], rules: [[y, label]] horizontal lines. dots: mark every point.
// Tooltip: tip is its lines, the first one the heading; href (of the point or the chart) is where a click leads.
function chart(points,{rules=[],dots=false,digits=1,height=220,from,to,label,second=[],names,band=false,scatter=[],href,key}={}){
  if(!points.length)return el('p','dim',T('Noch keine Werte.','No values yet.'));
  const ys=points.flatMap(p=>[p.y-(p.error??0),p.y+(p.error??0)]).concat(second.map(p=>p.y),scatter.map(p=>p.y),rules.map(r=>r[0]));
  let lo=Math.min(...ys),hi=Math.max(...ys);const pad=(hi-lo||1)*.12;lo-=pad;hi+=pad;
  const x0=Math.min(points[0].x,second[0]?.x??Infinity),x1=Math.max(points[points.length-1].x,second[second.length-1]?.x??-Infinity),x=v=>x1===x0?50:(v-x0)/(x1-x0)*100,y=v=>100-(v-lo)/(hi-lo)*100;
  const box=el('div','chart'),svg=node('svg',{viewBox:'0 0 100 100',preserveAspectRatio:'none','aria-hidden':'true'});
  box.style.setProperty('--h',height+'px');box.setAttribute('role','group');
  const last=points[points.length-1];
  box.setAttribute('aria-label',`${label??''} ${T('letzter Wert','latest value')} ${num(last.y,digits)}`);
  svg.append(node('line',{x1:0,x2:100,y1:100,y2:100}));
  for(const [v] of rules)svg.append(node('line',{x1:0,x2:100,y1:y(v),y2:y(v),class:v===0?'zero':'rule'}));
  const path=list=>list.map(p=>`${x(p.x).toFixed(2)},${y(p.y).toFixed(2)}`).join(' ');
  if(band)svg.append(node('polygon',{points:path(points.map(p=>({x:p.x,y:p.y+p.error})).concat([...points].reverse().map(p=>({x:p.x,y:p.y-p.error}))))}));
  else for(const p of points)if(p.error!=null)svg.append(node('line',{x1:x(p.x),x2:x(p.x),y1:y(p.y-p.error),y2:y(p.y+p.error),class:'err'}));
  if(points.length>1)svg.append(node('polyline',{points:path(points)}));
  if(second.length>1)svg.append(node('polyline',{points:path(second),class:'second'}));
  box.append(svg);
  for(const p of scatter){const d=el('i','tried');d.style.left=x(p.x)+'%';d.style.top=y(p.y)+'%';box.append(d)}
  for(const [v,text] of rules)if(text){const s=el('span','',text);s.style.top=y(v)+'%';box.append(s)}
  for(const p of dots?points:[last]){const d=el('i',p.cls??'');d.style.left=x(p.x)+'%';d.style.top=y(p.y)+'%';box.append(d)}
  const value=v=>num(v,digits);
  hover(box,points,x,y,key??label??'',p=>p.tip??[p.name??String(p.label??value(p.x)),value(p.y)+(p.error!=null?' ± '+value(p.error):'')],p=>p.href??href??null);
  const wrap=el('div','',box);
  if(names)wrap.append(el('div','legend',el('span','one',kp(names[0])),el('span','two',kp(names[1]))));
  if(from!=null||to!=null)wrap.append(el('div','ends',el('span','',from??''),el('span','',to??'')));
  return wrap;
}

const testName=r=>r.title??r.id.split('/').pop();
// Tooltip of one match against another program
const matchTip=r=>({href:testLink(r.id),tip:[r.title??r.version??(r.id?testName(r):''),`${signed(r.elo,0)} ± ${num(r.error,0)} Elo`,`${day(r.date)} · ${num(r.games,0)} ${T('Partien','games')} · ${r.wins} / ${r.draws} / ${r.losses}`]});
const sprts=s=>s.runs.filter(r=>r.sprt);
const decided=r=>r.sprt.llr==null?null:r.sprt.llr>=r.sprt.upper?'accepted':r.sprt.llr<=r.sprt.lower?'rejected':null;
// Forecast from the drift of the LLR so far; the LLR is a random walk, so this is rough.
function forecast(run){
  const p=run.sprt,n=run.stats.games,llr=p.llr,rate=run.pace?.per_minute;
  if(!run.running||llr==null||decided(run))return null;
  if(n<200||Math.abs(llr)<0.3)return T('Wann der Test entscheidet, ist noch nicht abschätzbar.','When the test will decide cannot be estimated yet.');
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

function cpuBars(rows){
  const max=Math.max(1,...rows.map(c=>c.percent));
  return el('div','bars',...rows.flatMap(c=>{const fill=el('i','');fill.style.width=c.percent/max*100+'%';return[el('span','',c.what),el('span','track',fill),el('span','',num(c.percent,0)+' %')]}));
}
function machineCard(m){
  if(!m)return null;
  const gb=v=>num(v/2**30),cores=m.cores.fast?T(`${m.cores.fast} schnelle + ${m.cores.slow} sparsame`,`${m.cores.fast} fast + ${m.cores.slow} efficient`):m.cores.all;
  return card(T('Der Testrechner','The test computer'),m.measuring?T('Gerade läuft eine Tempomessung.','A speed measurement is running.'):null,
    table([T('Last 1/5/15 min','Load 1/5/15 min'),T('Kerne','Cores'),'RAM'],
      [[m.load.map(x=>num(x)).join(' / '),cores,m.memory.used?`${gb(m.memory.used)} ${T('von','of')} ${gb(m.memory.total)} GB`:T('nicht verfügbar','not available')]]),
    el('h3','',T('Rechenzeit (100 % = ein Kern)','CPU time (100 % = one core)')),m.cpu?cpuBars(m.cpu):el('p','dim',T('Wird in einigen Sekunden gemessen.','Measured in a few seconds.')));
}
// What runs without being a match: a Bayesian optimization or an SPSA tuning
function searchTile(s){
  const b=(s.optimizing??[]).find(o=>!s.bayes.find(x=>x.id===o.id)?.go),t=(s.tuning??[]).find(x=>x.running);
  if(b){const name=s.bayes.find(x=>x.id===b.id)?.title??b.id.split('/').pop();
    return tile(T('Läuft gerade · ','Running now · ')+name,T('Bayes-Optimierung','Bayesian optimization'),
      T(`${num(b.iteration,0)} von ${num(b.total,0)} Runden · ${num(b.games,0)} von ${num(b.total_games,0)} Partien`,`${num(b.iteration,0)} of ${num(b.total,0)} iterations · ${num(b.games,0)} of ${num(b.total_games,0)} games`))}
  if(t)return tile(T('Läuft gerade','Running now'),T('SPSA-Abstimmung','SPSA tuning'),T(`Iteration ${num(t.iteration,0)} von ${num(t.total,0)}`,`Iteration ${num(t.iteration,0)} of ${num(t.total,0)}`));
  return null;
}
function overview(s){
  const running=s.runs.filter(r=>r.running),run=sprts(s).find(r=>r.running),week=s.time-7*86400;
  const recent=s.progress.filter(r=>r.date>week),count=v=>recent.filter(r=>r.verdict===v).length;
  // Measured versions (history.py series) if there are any, otherwise the sum of the accepted tests.
  // The errors of separate measurements add up as squares: that is the band of a sum.
  let sum=0,square=0;const measured=s.versions.length>1,band=e=>Math.sqrt(square+=(e??0)**2);
  const curve=measured?s.versions.map((v,i)=>{const error=band(i?v.error:0),release=v.release?T('Release ','Release ')+v.release:null;
      return{x:i,y:v.total,error,name:v.label,cls:(i?tone(v.elo):'')+(v.release?' release':''),href:testLink(v.id),
        tip:[v.label,release,i&&v.games?T('Zur vorigen: ','To the one before: ')+`${signed(v.elo,0)} ± ${num(v.error,0)} Elo`:null,T('Summe: ','Sum: ')+`${signed(v.total,0)} ± ${num(error,0)} Elo`,v.games?`${num(v.games,0)} ${T('Partien','games')}`:null].filter(Boolean)}})
    :s.progress.filter(r=>r.verdict==='angenommen').map((r,i)=>{sum+=r.elo;const error=band(r.error);
      return{x:i+1,y:sum,error,cls:'up',name:testName(r),href:testLink(r.id),
        tip:[testName(r),`${signed(r.elo)} ± ${num(r.error)} Elo · ${num(r.games,0)} ${T('Partien','games')}`,T('Summe: ','Sum: ')+`${signed(sum,0)} ± ${num(error,0)} Elo`,day(r.date)]}});
  if(!measured&&curve.length)curve.unshift({x:0,y:0,error:0,name:T('Start','Start')});
  const health=[...s.health].reverse().filter(h=>h.nps);
  const now=s.strength;
  const tiles=el('div','tiles kpi',
    tile(now?T('Aktuelle Elo · ','Current Elo · ')+(now.version??''):T('Aktuelle Elo','Current Elo'),now?`${num(now.elo,0)} ± ${num(now.error,0)}`:'–',
      now?T('gegen ','against ')+now.opponents.map(o=>o.name.includes(' @ ')?o.name:`${o.name} @ ${o.rating}`).join(', ')+` · ${num(now.games,0)} ${T('Partien','games')}${now.tc?' · '+now.tc:''} · ${T('gemessen','measured')} ${day(now.date)}`
        :T('Noch kein Match gegen eine Engine mit bekannter Wertung.','No match against an engine of known rating yet.')),
    run?tile(T('Läuft gerade · ','Running now · ')+testName(run),'LLR '+num(run.sprt.llr,2),`${num(run.stats.games,0)} ${T('Partien','games')} · ${signed(run.stats.elo)} ± ${num(run.stats.error)} Elo. ${forecast(run)??''}`,'',llrBar(run))
       :!running.length&&searchTile(s)||tile(T('Läuft gerade','Running now'),running.length?testName(running[0]):T('Nichts','Nothing'),running.length?`${num(running[0].stats.games,0)} ${T('Partien','games')}`:T('Kein Match aktiv.','No match is active.')),
    tile(measured?T('Stärke seit ','Strength since ')+s.versions[0].label:T('Angenommene Änderungen','Accepted changes'),curve.length?signed(curve[curve.length-1].y,0)+' Elo':'–',
      measured?T(`${s.versions.length-1} Versionen verglichen, davon ${s.versions.filter(v=>v.elo<0).length} schwächer`,`${s.versions.length-1} versions compared, ${s.versions.filter(v=>v.elo<0).length} of them weaker`):T('Summe der angenommenen SPRT-Tests, eine Obergrenze','Sum of the accepted SPRT tests, an upper limit'),curve.length?tone(curve[curve.length-1].y):''),
    tile(T('Tests in 7 Tagen','Tests in 7 days'),num(recent.length,0),T(`${count('angenommen')} angenommen · ${count('abgelehnt')} abgelehnt · ${count(null)} ohne Entscheidung`,`${count('angenommen')} accepted · ${count('abgelehnt')} rejected · ${count(null)} undecided`)),
    tile(T('Rechentempo','Speed'),health.length?nps(health[0].nps):'–',T('Knoten je Sekunde im letzten Test','Nodes per second in the latest test')));
  const events=[...s.progress].reverse().filter(r=>r.verdict).slice(0,MOST).map(r=>{
    const good=r.verdict==='angenommen';
    return el('li','',el('span','sign'+(good?'':' down'),good?'↑':'↓'),el('div','',el('b','',testName(r)),
      el('small','',`${day(r.date)} · ${good?T('angenommen','accepted'):T('abgelehnt','rejected')} · ${signed(r.elo)} Elo · ${num(r.games,0)} ${T('Partien','games')}`)));
  });
  // ME-1058: the queue and the test computer stand beside the list, so that no large area stays empty
  return[tiles,el('div','cols',
    el('div','main',el('section','card wide',el('h2','',measured?T('Elo je Version','Elo per version'):T('Summe der angenommenen Änderungen','Sum of accepted changes')),
      measured&&versionSwitch(),
      chart(measured&&perStep?curve.map((p,i)=>({...p,y:i?s.versions[i].elo??0:0,error:i?s.versions[i].error??0:0})):curve,
        {rules:[[0,'']],dots:true,band:!(measured&&perStep),digits:0,height:280,from:curve[0]?.name,to:curve[curve.length-1]?.name,label:'Elo'}),
      curve.length>1&&el('p','dim',(measured&&perStep?T('Je Version der Abstand zur vorigen, mit 95-%-Bereich.','Per version the difference to the one before, with its 95 % range.')
        :T('Das Band ist der 95-%-Bereich der Summe; er wächst mit jedem Schritt.','The band is the 95 % range of the sum; it grows with every step.'))
        +(s.versions.some(v=>v.release)&&measured?T(' Große Ringe: Releases.',' Large rings: releases.'):'')),
      measured&&table(T(['Version','Elo zur vorigen','± (95 %)','Summe'],['Version','Elo to the one before','± (95 %)','Sum']),[...s.versions].reverse().map(v=>[v.release?el('b','',v.release===v.label?v.label:`${v.label} (${v.release})`):v.label,v.games?signed(v.elo,0):'–',v.games?num(v.error,0):'–',signed(v.total,0)]))),
      queueCard(s),...(s.bisect??[]).map(bisectCard),machineCard(s.machine)),
    el('section','card side',el('h2','',T('Gewinne und Rückschritte','Gains and setbacks')),events.length?el('ol','events',...events):el('p','dim',T('Noch kein entschiedener Test.','No decided test yet.'))))];
}
// The list of gains and setbacks shows 8 tests; beside the left column as many as fit next to it
const LEAST=8,MOST=40;
function fitEvents(){
  const side=$('main').querySelector('.cols>.side'),items=side?[...side.querySelectorAll('.events li')]:[];
  if(!items.length)return;
  const left=side.previousElementSibling,beside=side.offsetLeft>left.offsetLeft;
  side.style.alignSelf=left.style.alignSelf='start';
  items.forEach((li,i)=>li.hidden=i>=LEAST);
  if(beside)for(const li of items.slice(LEAST)){li.hidden=false;if(side.offsetHeight>left.offsetHeight){li.hidden=true;break}}
  side.style.alignSelf=left.style.alignSelf='';
}
let fitWidth=innerWidth;
addEventListener('resize',()=>{if(innerWidth!==fitWidth){fitWidth=innerWidth;fitEvents()}});
// ME-931: the curve shows the sum since the first version or the step of each version
let perStep=false;
function versionSwitch(){
  return el('div','buttons switch',...[[false,T('Summe','Sum')],[true,T('Je Version','Per version')]].map(([step,text])=>{
    const b=el('button','btn',text);b.type='button';b.setAttribute('aria-pressed',String(perStep===step));
    b.onclick=()=>{perStep=step;shown='';show()};return b}));
}
// ME-932: the search for the commit that made the engine weaker (history.py bisect)
function bisectCard(b){
  const words={good:T('gut','good'),bad:T('schlecht','bad'),open:T('noch offen','still open'),testing:T('wird geprüft','being tested'),culprit:T('erster schlechter Commit','first bad commit')};
  const dots=b.commits.map(c=>{const d=el('i',c.status+(c.tested?' tested':''));d.title=`${c.sha.slice(0,7)} ${c.subject}: ${words[c.status]}${c.tested?T(' (geprüft)',' (tested)'):''}`;return d});
  const track=el('div','track-commits',...dots);track.setAttribute('role','img');
  track.setAttribute('aria-label',T(`${b.commits.length} Commits, ${b.left} noch offen`,`${b.commits.length} commits, ${b.left} still open`));
  const found=b.commits.find(c=>c.status==='culprit');
  const state=found?T('Gefunden','Found'):b.running?T('läuft','running'):T('angehalten','stopped');
  const tested=b.commits.filter(c=>c.tested||c.status==='testing'||c.status==='culprit');
  return el('section','card bisect',el('h2','',T('Rückschritt-Suche','Regression search')),
    el('p','dim',`${state} · ${T('gut','good')}: ${b.good} · ${T('schlecht','bad')}: ${b.bad} · ${num(b.commits.length,0)} Commits · ${num(b.tested,0)} ${T('geprüft','tested')}${found?'':` · ${num(b.left,0)} ${T('noch offen','still open')}`}`),
    found&&el('p','strong',T('Erster schlechter Commit: ','First bad commit: '),asis(el('span','',`${found.sha.slice(0,12)} ${found.subject}`))),
    track,
    el('div','keys',...['good','bad','open','testing','culprit'].map(k=>el('small','',el('i',k),words[k]))),
    tested.length?table(['Commit',T('Beschreibung','Description'),T('Ergebnis','Result')],[...tested].reverse().map(c=>[kp(c.sha.slice(0,7)),kp(c.subject),words[c.status]])):null);
}

function queueCard(s){
  const open=(s.queue?.items??[]).filter(q=>!q.state.includes('erledigt')&&q.state!=='läuft').slice(0,6);
  return card(T('Als Nächstes in der Warteschlange','Next in the queue'),null,open.length?el('div','queue',...open.map(q=>el('div','',el('b','',q.title),el('p','dim',q.end?T('fertig etwa ','done about ')+clock(q.end):''))))
    :el('p','dim',T('Die Warteschlange ist leer.','The queue is empty.')));
}
// Go has its own figures, apart from those of chess
function goTiles(s){
  const live=s.go.filter(r=>r.running),r=live[0],count=v=>s.go_week.filter(x=>x===v).length;
  const now=s.strength;
  return el('div','tiles kpi',
      tile(now?T('Aktuelle Elo · ','Current Elo · ')+now.version:T('Aktuelle Elo','Current Elo'),
        now?`${now.against?signed(now.elo,0):num(now.elo,0)} ± ${num(now.error,0)}`:'–',
        !now?T('Noch kein Lauf mit 40 Partien gegen ein anderes Programm.','No match of 40 games against another program yet.')
          :(now.against?T('Abstand zu ','difference to ')+now.against
            :T('gegen ','against ')+now.opponents.map(o=>`${o.name} @ ${o.rating}`).join(', '))
          +` · ${num(now.games,0)} ${T('Partien','games')} · ${T('gemessen','measured')} ${day(now.date)}`),
      r?tile(T('Läuft gerade · ','Running now · ')+r.title,r.duel&&!r.no_sprt?'LLR '+num(r.duel.llr,2):num(r.played,0)+' '+T('Partien','games'),
          `${num(r.played,0)}${r.total?' / '+num(r.total,0):''} ${T('Partien','games')}${r.duel?` · ${signed(r.duel.elo)} ± ${num(r.duel.margin)} Elo`:''}${live.length>1?T(` · dazu ${live.length-1} weitere`,` · and ${live.length-1} more`):''}`)
       :tile(T('Läuft gerade','Running now'),T('Nichts','Nothing'),T('Kein Match aktiv.','No match is active.')),
      tile(T('Tests in 7 Tagen','Tests in 7 days'),num(s.go_week.length,0),T(`${count('H1')} angenommen · ${count('H0')} abgelehnt · ${s.go_week.length-count('H1')-count('H0')} ohne Entscheidung`,`${count('H1')} accepted · ${count('H0')} rejected · ${s.go_week.length-count('H1')-count('H0')} undecided`)));
}
function goOverview(s){
  return s.go_only||s.go_board?[goTiles(s),machineCard(s.machine),...(s.queue?[queueCard(s)]:[])]:[];
}

// SPRT of sigo-match: the figures of its "stats" events
function goSprt(s){
  return s.go.filter(r=>r.sprt).map(r=>{
    const p=r.sprt,d=r.duel??{},llr=d.llr,curve=r.curve.map(([x,y])=>({x,y}));
    const done=r.verdict==='H1'?T('angenommen','accepted'):r.verdict==='H0'?T('abgelehnt','rejected'):T('noch ohne Entscheidung','not decided');
    return el('section','card',el('h2','',kp(r.title)),
      el('p','dim',`Go ${r.size??'?'}×${r.size??'?'} · ${r.running?T('läuft','running'):T('beendet oder angehalten','ended or stopped')} · ${done} · [${p.elo0}, ${p.elo1}] Elo`),
      llrBar({sprt:{llr,lower:p.lower,upper:p.upper}}),
      el('div','tiles',tile('LLR',num(llr,2),`${T('Grenzen','Bounds')} ${num(p.lower,2)} / ${num(p.upper,2)}`),
        tile(T('Partien','Games'),num(r.played,0)+(r.total?' / '+num(r.total,0):''),d.games?`${d.wins} / ${d.draws} / ${d.losses} ${T('(S / R / N)','(W / D / L)')}`:''),
        tile('Elo',signed(d.elo,0),d.margin==null?'':`± ${num(d.margin,0)} (95 %) · LOS ${d.los==null?'–':num(100*d.los)+' %'}`,tone(d.elo))),
      pairs(d.pairs),
      el('h3','',T('LLR-Verlauf bis zur Grenze','LLR on its way to a bound')),
      chart(curve.map(c=>({...c,tip:[T('Partie ','Game ')+num(c.x,0),'LLR '+num(c.y,2)]})),{href:testLink(r.id),key:'llr '+r.id,rules:[[p.upper,T('angenommen','accepted')],[0,''],[p.lower,T('abgelehnt','rejected')]],digits:2,height:260,
        from:curve.length>1?T('Partie ','Game ')+curve[0].x:'',to:curve.length?T('Partie ','Game ')+curve[curve.length-1].x:'',label:'LLR'}));
  });
}
// Figures that both games have. rows: one per test or match, newest last; win is the first mover's share
// (White in chess, Black in Go), cut the games ended early.
function bothGames(rows,words){
  if(!rows.length)return[];
  const mean=key=>{const part=rows.filter(r=>r[key]!=null),n=part.reduce((a,r)=>a+r.games,0);return n?part.reduce((a,r)=>a+r[key]*r.games,0)/n:null};
  const percent=v=>v==null?'–':num(v)+' %',draws=mean('draws');
  return[el('div','tiles',tile(T('Zeit je Zug','Time per move'),mean('seconds')==null?'–':num(mean('seconds'),2)+' s',words.timed),
      tile(T('Partielänge','Game length'),mean('length')==null?'–':num(mean('length'),0),T('Züge im Mittel','moves on average')),
      tile(words.win,percent(mean('win')),T(`Remis ${percent(draws)}`,`draws ${percent(draws)}`)),
      tile(words.cut,percent(mean('cut')),words.how)),
    card(words.title,null,table([T('Datum','Date'),words.name,T('Partien','Games'),T('s je Zug','s per move'),T('Züge','Moves'),words.win,T('Remis','Draws'),words.cut],
      [...rows].reverse().map(r=>[day(r.date),kp(r.title),num(r.games,0),num(r.seconds,2),num(r.length,0),percent(r.win),percent(r.draws),percent(r.cut)])))];
}
const goBoth=s=>bothGames((s.go_board?.matches??[]).map(r=>({...r,win:r.black,cut:r.resigned})),{timed:T('beide Engines, alle Go-Läufe','both engines, all Go matches'),
  win:T('Schwarz gewinnt','Black wins'),cut:T('Aufgegeben','Resigned'),how:T('Anteil der Partien','share of the games'),title:T('Partien je Lauf','Games per match'),name:T('Lauf','Match')});
const chessBoth=rows=>bothGames(rows.filter(r=>r.games&&r.length!=null).map(r=>({...r,title:testName(r),win:r.white,cut:r.adjudicated})),
  {timed:T('nur die geprüfte Fassung','the version under test only'),win:T('Weiß gewinnt','White wins'),cut:T('Vorzeitig gewertet','Adjudicated'),
    how:T('Anteil der Partien','share of the games'),title:T('Partien je Test','Games per test'),name:'Test'});

function goEngine(s){
  const rows=s.go_board?.engines??[];
  if(!rows.length)return[];
  const total=k=>rows.reduce((a,r)=>a+r[k],0);
  return[el('div','tiles',tile(T('Zeitverluste','Time losses'),num(total('time'),0),T('in allen Go-Läufen','in all Go matches'),total('time')?'down':''),
      tile(T('Ausfälle','Failures'),num(total('failure'),0),T('Absturz, kein oder unerlaubter Zug','crash, no move or illegal move'),total('failure')?'down':'')),
    card(T('Je Lauf und Engine','Per match and engine'),T('Zeit je Zug wie von sigo-match gemessen.','Time per move as sigo-match measured it.'),
      table(T(['Datum','Lauf','Engine','Partien','s je Zug','längster Zug (s)','Zeit','Ausfall'],['Date','Match','Engine','Games','s per move','longest move (s)','Time','Failure']),
        [...rows].reverse().map(r=>[day(r.date),kp(r.title),kp(r.engine),num(r.games,0),num(r.seconds,2),num(r.longest,2),r.time,r.failure]))),
    ...goBoth(s)];
}
// One card per pairing, seen from the engine named first in its oldest match
function goPairs(rows){
  const pairs=new Map();
  for(const o of rows){
    const key=JSON.stringify([o.engine,o.opponent].sort());
    if(!pairs.has(key))pairs.set(key,[]);
    const list=pairs.get(key),same=!list.length||list[0].engine===o.engine;
    list.push(same?o:{...o,engine:o.opponent,opponent:o.engine,wins:o.losses,losses:o.wins,score:100-o.score,elo:o.elo==null?null:-o.elo});
  }
  return[...pairs.values()].sort((a,b)=>(a[0].engine+a[0].opponent).localeCompare(b[0].engine+b[0].opponent));
}
function goOpponents(s){
  const rows=s.go_board?.opponents??[];
  if(!rows.length)return[];
  const groups=goPairs(rows).map(list=>[`${list[0].engine} – ${list[0].opponent}`,list]);
  return[oppSorter(groups.length),el('div','tiles',...sortOpponents(groups).map(([name,list])=>{
      const first=list[0],last=list[list.length-1];
      const points=list.map((r,i)=>({x:i,y:r.elo,error:r.error,cls:tone(r.elo),...matchTip(r)})).filter(p=>p.y!=null);
      return el('section','card',el('h2','',kp(name)),el('span','big '+tone(last.elo),last.elo==null?num(last.score)+' %':signed(last.elo,0)+' Elo'),
        el('p','dim',`${last.title} · ${last.wins} / ${last.draws} / ${last.losses}`),
        chart(points,{rules:[[0,'']],dots:true,digits:0,height:150,from:day(first.date),to:day(last.date),label:name}));
    })),
    card(T('Alle Ergebnisse','All results'),T('Aus Sicht der Engine gegen den Gegner. Tests von „neu“ gegen „alt“ stehen unter SPRT.','Seen from the engine against the opponent. Tests of "neu" against "alt" are in the SPRT view.'),
    table(T(['Datum','Lauf','Engine','Gegner','Partien','S / R / N','Punkte','Elo','± (95 %)'],['Date','Match','Engine','Opponent','Games','W / D / L','Score','Elo','± (95 %)']),
      [...rows].reverse().map(o=>[day(o.date),kp(o.title),kp(o.engine),kp(o.opponent),num(o.games,0),`${o.wins} / ${o.draws} / ${o.losses}`,num(o.score)+' %',signed(o.elo,0),num(o.error,0)])))];
}
const goRating=s=>s.go_board?.ratings?ratingCard(s.go_board.ratings,true):[];

function sprtBoard(s){
  const list=sprts(s);
  if(s.go_only)return[];
  if(!list.length)return[none('SPRT',T('Zurzeit läuft kein SPRT und keiner ist kürzlich beendet.','No SPRT is running or recently finished.'))];
  return list.map(run=>{
    const p=run.sprt,st=run.stats,done=decided(run),curve=run.history.llr.map(([x,y])=>({x,y}));
    return el('section','card',el('h2','',run.title?testName(run):kp(testName(run))),
      el('p','dim',`${run.running?T('läuft','running'):done?T('beendet','finished'):T('beendet oder angehalten','ended or stopped')} · ${done==='accepted'?T('angenommen','accepted'):done==='rejected'?T('abgelehnt','rejected'):T('noch ohne Entscheidung','not decided')} · [${p.elo0}, ${p.elo1}] nElo`),
      llrBar(run),
      el('div','tiles',tile('LLR',num(p.llr,2),`${T('Grenzen','Bounds')} ${num(p.lower,2)} / ${num(p.upper,2)}`),
        tile(T('Partien','Games'),num(st.games,0),`${st.wins} / ${st.draws} / ${st.losses} ${T('(S / R / N)','(W / D / L)')}`),
        tile('Elo',signed(st.elo),`± ${num(st.error)} (95 %)`,tone(st.elo)),
        tile(T('Höchstens bis zur Partiegrenze','At most up to the game limit'),duration(run.pace?.remaining_minutes)??'–',forecast(run)??(run.pace?.per_minute?num(run.pace.per_minute)+T(' Partien je Minute',' games per minute'):''))),
      pentanomial(st),
      el('h3','',T('LLR-Verlauf bis zur Grenze','LLR on its way to a bound')),
      chart(curve.map(c=>({...c,tip:[T('Partie ','Game ')+num(c.x,0),'LLR '+num(c.y,2)]})),{href:testLink(run.id),key:'llr '+run.id,rules:[[p.upper,T('angenommen','accepted')],[0,''],[p.lower,T('abgelehnt','rejected')]],digits:2,height:260,
        from:curve.length>1?T('Partie ','Game ')+curve[0].x:'',to:curve.length?T('Partie ','Game ')+curve[curve.length-1].x:'',label:'LLR'}),
      ...perMove(run));
  });
}

// FR-20: what the LLR is made of
function pairBars(penta){
  const max=Math.max(1,...penta),names=T(['0 Punkte','½ Punkt','1 Punkt','1½ Punkte','2 Punkte'],['0 points','½ point','1 point','1½ points','2 points']);
  return el('div','bars',...penta.flatMap((v,i)=>{const fill=el('i',i<2?'down':i>2?'up':'');fill.style.width=v/max*100+'%';return[el('span','',names[i]),el('span','track',fill),el('span','',num(v,0))]}));
}
const pairs=penta=>penta?.some(v=>v)?el('div','',el('h3','',T(`Partiepaare (${num(penta.reduce((a,v)=>a+v,0),0)})`,`Game pairs (${num(penta.reduce((a,v)=>a+v,0),0)})`)),pairBars(penta)):null;
function pentanomial(st){
  if(!st.pairs)return null;
  return el('div','',el('h3','',T(`Partiepaare (${num(st.pairs,0)})`,`Game pairs (${num(st.pairs,0)})`)),pairBars(st.penta),
    el('p','dim',`${T('Ausgeglichene Paare','Balanced pairs')} ${num(100*st.penta[2]/st.pairs)} % · LOS ${st.los==null?'–':num(st.los)+' %'} · nElo ${st.nelo==null?'–':signed(st.nelo)+' ± '+num(st.nelo_error)} · ${T('Remisquote','draw ratio')} ${num(st.draw_ratio)} %`));
}
// FR-22: time, depth and nodes by move number, one line per program
function perMove(run){
  const rows=Object.entries(run.per_move??{}).filter(([,v])=>v.length>1).sort(([a],[b])=>(b===run.engines[0])-(a===run.engines[0])).slice(0,2);
  if(!rows.length)return[];
  const one=(title,index,digits,scale=1)=>{
    const [a,b]=rows.map(([,v])=>v.filter(r=>r[index]!=null).map(r=>({x:r[0],y:r[index]/scale})));
    if(!a.length)return null;
    const other=new Map((b??[]).map(p=>[p.x,p.y])),tipped=a.map(p=>({...p,tip:[T('Zug ','Move ')+p.x,`${rows[0][0]}: ${num(p.y,digits)}`,other.has(p.x)?`${rows[1][0]}: ${num(other.get(p.x),digits)}`:null].filter(Boolean)}));
    return el('section','card',el('h3','',title),chart(tipped,{href:testLink(run.id),key:title+run.id,second:b,names:b&&rows.map(r=>r[0]),digits,height:150,from:T('Zug ','Move ')+a[0].x,to:T('Zug ','Move ')+a[a.length-1].x,label:title}));
  };
  return[el('h3','',T('Je Zugnummer','By move number')),el('div','tiles',one(T('Zeit je Zug (s)','Time per move (s)'),1,2),one(T('Suchtiefe','Search depth'),2,1),one(T('Knoten je Zug (Tausend)','Nodes per move (thousands)'),3,0,1000))];
}

// FR-23 and FR-24: every game of one test, with filters; crosstable for several engines
const picked={run:'',engine:'',result:'',how:''},fetched={};
function gamesBoard(s){
  if(s.go_only)return[];
  const tests=[...s.runs.map(r=>[r.id,testName(r),r.stats.games]),...s.sources.filter(t=>!s.runs.some(r=>r.id===t.id)).map(t=>[t.id,t.title])];
  if(!tests.length)return[none(T('Partien','Games'),T('Noch kein Test mit Partien.','No test with games yet.'))];
  if(!tests.some(t=>t[0]===picked.run))Object.assign(picked,{run:tests[0][0],engine:'',how:''});
  const run=s.runs.find(r=>r.id===picked.run)??fetched[picked.run]?.summary,list=el('div',''),cross=el('div','');
  const select=(label,key,options,change)=>{const e=el('select','',...options.map(([v,t])=>{const o=el('option','',t);o.value=v;return key==='engine'?asis(o):o}));e.value=picked[key];e.setAttribute('aria-label',label);
    e.onchange=()=>{picked[key]=e.value;change()};return el('label','',el('span','label',label),e)};
  const filters=el('div','filters');
  const draw=()=>{
    const games=fetched[picked.run]?.games;
    if(!games){list.replaceChildren(el('p','dim',T('Lade …','Loading …')));return}
    const real=fetched[picked.run].summary.names??{},nm=n=>real[n]??n;
    const names=[...new Set(games.flatMap(g=>[g.white,g.black]))].sort();
    if(!names.includes(picked.engine))picked.engine=names.includes('new')?'new':names[0]??'';
    const outcome=g=>g.result==='1/2-1/2'?'draw':(g.result==='1-0')===(g.white===picked.engine)?'win':'loss';
    const rows=games.filter(g=>(g.white===picked.engine||g.black===picked.engine)&&(!picked.result||outcome(g)===picked.result)&&(!picked.how||g.how===picked.how));
    filters.replaceChildren(testSelect,
      select(T('Sicht von','Seen from'),'engine',names.map(n=>[n,nm(n)]),draw),
      select(T('Ergebnis','Result'),'result',[['',T('alle','all')],['win',T('gewonnen','won')],['draw',T('remis','drawn')],['loss',T('verloren','lost')]],draw),
      select(T('Ende','Ending'),'how',[['',T('alle','all')],...[...new Set(games.map(g=>g.how))].sort().map(h=>[h,h])],draw));
    const shown=rows.slice(-200).reverse();
    list.replaceChildren(el('p','dim',T(`${num(rows.length,0)} Partien`,`${num(rows.length,0)} games`)+(rows.length>200?T(', die letzten 200',', the latest 200'):'')),
      table(T(['Nr.','Weiß','Schwarz','Ergebnis','Ende','Züge','Eröffnung'],['No.','White','Black','Result','Ending','Moves','Opening']),shown.map(g=>{
        const a=el('a','',String(g.n+1));a.href=`./?lang=${LANG}&game=${encodeURIComponent(picked.run+':'+g.n)}`;
        return[a,kp(nm(g.white)),kp(nm(g.black)),g.result,g.how,g.moves,g.opening]})));
  };
  const load=async()=>{
    const id=picked.run,known=s.runs.find(r=>r.id===id);
    try{
      const [games,summary]=await Promise.all([fetch(`api/games?lang=${LANG}&id=${encodeURIComponent(id)}`).then(r=>r.json()),
        known??fetch(`api/run?lang=${LANG}&id=${encodeURIComponent(id)}`).then(r=>r.json())]);
      const first=!fetched[id];fetched[id]={games:games.games,summary};
      if(id===picked.run){draw();if(first&&!known)crossTable(cross,summary)}
    }catch(e){list.replaceChildren(el('p','dim',T('Die Partien konnten nicht geladen werden.','The games could not be loaded.')))}
  };
  const testSelect=select('Test','run',tests.map(t=>[t[0],t[1]]),()=>{picked.engine=picked.how='';shown='';show()});
  filters.append(testSelect);
  crossTable(cross,run);draw();load();
  return[el('section','card',el('h2','',T('Partienliste','Games')),filters,list),cross];
}
function crossTable(box,run){
  const c=run?.cross;
  if(!c){box.replaceChildren();return}
  const cell=v=>{if(!v)return'–';const n=v[0]+v[1]+v[2];return`${num(v[0]+v[1]/2)} / ${num(n,0)} (${v[0]}-${v[1]}-${v[2]})`};
  const nm=n=>run.names?.[n]??n;
  const courses=Object.entries(c.course).map(([name,points])=>el('section','card',el('h3','',T('gegen ','against '),kp(nm(name))),
    chart(points.map(([x,y])=>({x,y,tip:[T('Partie ','Game ')+x,num(y)+' %']})),{href:testLink(run.id),key:'course '+run.id+name,rules:[[50,'50 %']],digits:1,height:130,from:T('Partie 1','Game 1'),to:T('Partie ','Game ')+points[points.length-1][0],label:name})));
  box.replaceChildren(el('section','card',el('h2','',T('Kreuztabelle','Crosstable')),el('p','dim',T('Punkte der Zeile gegen die Spalte, in Klammern Siege, Remis, Niederlagen.','Points of the row against the column, in brackets wins, draws, losses.')),
    table(['',...c.engines.map(n=>kp(nm(n)))],c.engines.map((name,i)=>[kp(nm(name)),...c.cells[i].map(cell)])),
    el('h3','',T(`Punkteverlauf von „${run.engines[0]}“ in %`,`Score of "${run.engines[0]}" over time in %`)),el('div','tiles',...courses)));
}

// The finished games of a Go match, newest match first; a number opens the replay on a Go board
let goPicked='';
function goGames(s){
  const matches=s.go_sources??[];
  if(!matches.length)return[];
  if(!matches.some(m=>m.id===goPicked))goPicked=(s.go.find(r=>r.running)??s.go[0]??matches[matches.length-1]).id;
  const list=el('div',''),pick=el('select','',...matches.map(m=>{const o=el('option','',m.title);o.value=m.id;return asis(o)}));
  pick.value=goPicked;pick.setAttribute('aria-label',T('Go-Lauf','Go match'));pick.onchange=()=>{goPicked=pick.value;load()};
  const load=async()=>{
    const id=goPicked;
    try{
      const {games}=await fetch(`api/games?lang=${LANG}&id=${encodeURIComponent(id)}`).then(r=>r.json());
      if(id!==goPicked)return;
      const shown=games.slice(-200).reverse();
      list.replaceChildren(el('p','dim',T(`${num(games.length,0)} Partien`,`${num(games.length,0)} games`)+(games.length>200?T(', die letzten 200',', the latest 200'):'')),
        table(T(['Nr.','Schwarz','Weiß','Ergebnis'],['No.','Black','White','Result']),shown.map(g=>{
          const a=el('a','',String(g.n));a.href=`./?lang=${LANG}&game=${encodeURIComponent(id+':'+g.n)}`;
          return[a,kp(g.black),kp(g.white),g.result]})));
    }catch(e){list.replaceChildren(el('p','dim',T('Die Partien konnten nicht geladen werden.','The games could not be loaded.')))}
  };
  load();
  return[el('section','card',el('h2','',T('Partienliste','Games')),el('div','filters',el('label','',el('span','label',T('Lauf','Match')),pick)),list)];
}

// FR-25: how far every parameter has moved, in units of its step size
// Settings of Go are fractions, those of chess whole numbers
const fine=v=>v==null?'–':v.toLocaleString(LOCALE,{maximumFractionDigits:6});
function spsaOverview(t){
  const rows=t.params.map(p=>({p,move:p.step?(p.now-p.start)/p.step:p.start?100*(p.now-p.start)/Math.abs(p.start):p.now}))
    .sort((a,b)=>Math.abs(b.move)-Math.abs(a.move)),max=Math.max(1,...rows.map(r=>Math.abs(r.move))),stepped=rows.every(r=>r.p.step);
  const set=t.params.map(p=>`--set ${p.name}=${+p.now.toFixed(6)}`).join(' ');
  const values=t.go?set:t.params.map(p=>`setoption name ${p.name} value ${Math.round(p.now)}`).join('\n');
  const command=t.go?`sigo-match --new "sigo ${set}" --base "sigo"`:'python3 sprt/sprt.py start --new ENGINE --base ENGINE '+t.params.filter(p=>Math.round(p.now)!==Math.round(p.start)).map(p=>`--new-option ${p.name}=${Math.round(p.now)}`).join(' ')+' --name spsa-check';
  const copy=(label,text)=>{const b=el('button','btn',label);b.type='button';b.onclick=async()=>{
    // The clipboard is only there on localhost or https; otherwise the text is selected.
    const pre=b.parentNode.parentNode.querySelector(`pre[data-for="${label}"]`);pre.hidden=false;
    try{await navigator.clipboard.writeText(text);b.textContent=T('Kopiert','Copied')}catch(e){getSelection().selectAllChildren(pre)}};return b};
  const boxes=[[T('Werte kopieren','Copy the values'),values],[T('SPRT-Befehl kopieren','Copy the SPRT command'),command]];
  const pres=boxes.map(([label,text])=>{const pre=asis(el('pre','',text));pre.hidden=true;pre.dataset.for=label;return pre});
  return el('div','',el('h3','',stepped?T('Abweichung vom Start in Schrittweiten (c_end)','Distance from the start in step sizes (c_end)'):T('Abweichung vom Start in Prozent','Distance from the start in percent')),
    el('div','moves',...rows.flatMap((r,i)=>{const fill=el('i',(r.move<0?'down':'up')+(i<3?' strong':'')),half=Math.abs(r.move)/max*50;
      fill.style.left=(r.move<0?50-half:50)+'%';fill.style.width=half+'%';
      return[asis(el('span',i<3?'strong':'',r.p.name)),el('span','track',fill,el('b')),el('span','',signed(Math.round(r.move*10)/10||0,1))]})),
    el('p','dim',T('Ein Wert unter etwa einer Schrittweite kann auch nur Zufall sein. Der SPRT-Befehl prüft die neuen Werte; ','A value below about one step size may be chance. The SPRT command tests the new values; ')+(t.go?T('„sigo“ durch den Pfad ersetzen.','replace "sigo" with the path.'):T('ENGINE durch den Pfad ersetzen.','replace ENGINE with the path.'))),
    el('p','buttons',...boxes.map(([label,text])=>copy(label,text))),...pres);
}

const goSpsa=s=>tuningCards(s.tuning.filter(t=>t.go));
function spsaBoard(s){
  if(s.go_only)return[];
  const list=s.tuning.filter(t=>!t.go);
  if(!list.length)return[none('SPSA',T('Keine Abstimmung gefunden. Die Kurven erscheinen, wenn die Ausgabe von spsa.py in einer .log-, .txt- oder .out-Datei im Testordner landet.','No tuning found. The curves appear when the output of spsa.py goes into a .log, .txt or .out file in the test folder.'))];
  return tuningCards(list);
}
function tuningCards(list){
  return list.map(t=>el('section','card',el('h2','',kp(t.id.split('/').pop())),
    el('p','dim',`${t.running?T('läuft','running'):T('beendet oder angehalten','ended or stopped')} · ${T('Runde','iteration')} ${num(t.iteration,0)} / ${num(t.total,0)}${t.remaining_minutes!=null?T(' · noch etwa ',' · about ')+duration(t.remaining_minutes)+T('',' left'):''}`),
    spsaOverview(t),
    el('div','tiles',...t.params.map(p=>{
      // Settled: how far the value still moved in the last fifth of the run, compared with its whole way.
      const all=p.points.map(q=>q[1]),tail=all.slice(-Math.max(2,Math.ceil(all.length/5))),move=Math.max(...tail)-Math.min(...tail),range=Math.max(...all)-Math.min(...all);
      return el('section','card',asis(el('span','label',p.name)),el('span','big',t.go?fine(+p.now.toFixed(3)):num(p.now,0)),
        el('p','dim',`${T('Start','Start')} ${t.go?fine(p.start):num(p.start,0)} · ${all.length<5?T('zu wenige Werte','too few values'):range&&move<=range*.15?T('pendelt sich ein','settling'):T('bewegt sich noch','still moving')}`),
        chart(p.points.map(([x,y])=>({x,y})),{rules:[[p.start,'']],digits:t.go?3:0,height:110,label:p.name}));
    }))));
}

function engineBoard(s){
  const rows=s.health;
  if(s.go_only)return[];
  if(!rows.length)return[none(T('Engine-Zustand','Engine health'),T('Noch keine gespeicherten Tests.','No stored tests yet.'))];
  const series=(key,title,digits,scale=1)=>{
    const points=rows.map((r,i)=>({x:i,y:r[key]==null?null:r[key]/scale,href:testLink(r.id),tip:[testName(r),r[key]==null?'':`${title}: ${num(r[key]/scale,digits)}`,`${day(r.date)} · ${r.version??''} · ${num(r.games,0)} ${T('Partien','games')}`]})).filter(p=>p.y!=null);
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
        [...rows].reverse().map(r=>[day(r.date),testName(r),kp(r.version),nps(r.nps),num(r.depth),r.time,r.crash,r.stall,r.illegal]))),
    ...chessBoth(rows)];
}

// WATCH-53: the order of the opponent cards, the same choice as on the spectator page
const OPP_SORTS=[['name',T('Name','Name')],['strong',T('Stärkste zuerst','Strongest first')],['weak',T('Schwächste zuerst','Weakest first')],['recent',T('Neueste zuerst','Newest first')]];
let oppSort='name';
try{const kept=localStorage.getItem('oppsort');if(OPP_SORTS.some(s=>s[0]===kept))oppSort=kept}catch(e){}
// groups: [name, matches oldest first]; strong and weak go by the latest Elo, without one a group comes last
function sortOpponents(groups){
  const byName=groups.sort((a,b)=>a[0].localeCompare(b[0],LOCALE,{numeric:true}));
  if(oppSort==='name')return byName;
  const key=([,rows])=>{const last=rows[rows.length-1];return oppSort==='recent'?-last.date:oppSort==='strong'?last.elo??Infinity:-(last.elo??-Infinity)};
  return byName.sort((a,b)=>key(a)===key(b)?0:key(a)<key(b)?-1:1);
}
function oppSorter(count){
  if(count<2)return null;
  return el('div','buttons switch oppsort',el('span','label',T('Sortierung','Sort by')),...OPP_SORTS.map(([value,name])=>{
    const b=el('button','btn',name);b.type='button';b.value=value;b.setAttribute('aria-pressed',String(value===oppSort));
    b.onclick=()=>{oppSort=value;try{localStorage.setItem('oppsort',value)}catch(e){}shown='';show()};return b}));
}
function opponentBoard(s){
  if(s.go_only)return[];
  if(!s.opponents.length)return[none(T('Gegnervergleich','Opponents'),T('Noch kein Match gegen fremde Engines. Starte eines mit: sprt.py start --new … --opponent … --games 400','No match against other engines yet. Start one with: sprt.py start --new … --opponent … --games 400'))];
  const groups=[...new Set(s.opponents.map(o=>o.opponent))].map(name=>[name,s.opponents.filter(o=>o.opponent===name)]);
  return[oppSorter(groups.length),el('div','tiles',...sortOpponents(groups).map(([name,rows])=>{
      const last=rows[rows.length-1];
      const points=rows.map((r,i)=>({x:i,y:r.elo,error:r.error,cls:tone(r.elo),...matchTip(r)})).filter(p=>p.y!=null);
      return el('section','card',el('h2','',kp(name)),el('span','big '+tone(last.elo),last.elo==null?num(last.score)+' %':signed(last.elo,0)+' Elo'),
        el('p','dim',`${last.version??testName(last)} · ${last.wins} / ${last.draws} / ${last.losses}`),
        chart(points,{rules:[[0,'']],dots:true,digits:0,height:150,from:day(rows[0].date),to:day(last.date),label:name}));
    })),
    card(T('Alle Ergebnisse','All results'),T('Elo aus Sicht der eigenen Engine gegen den Gegner. Der Bereich ist aus einzelnen Partien gerechnet.','Elo of your engine against the opponent. The range is calculated from single games.'),
      oppTable(s.opponents,{T,locale:LOCALE}))];
}

// FR-26
const goBayes=s=>bayesCards(s.bayes.filter(b=>b.go));
function bayesBoard(s){
  if(s.go_only)return[];
  const list=s.bayes.filter(b=>!b.go);
  if(!list.length)return[none(T('Bayes-Optimierung','Bayesian optimization'),T('Keine Zustandsdatei gefunden. spsa/bayes.py im Testordner mit --state bayes_….json starten.','No state file found. Run spsa/bayes.py in the test folder with --state bayes_….json.'))];
  return bayesCards(list);
}
// ME-827: how much each parameter moves the estimate, next to how uncertain the estimate is
function influence(b){
  const effects=b.params.map(p=>p.effect??0),top=Math.max(...effects,.01),doubt=Math.max(...b.params.flatMap(p=>p.line.map(l=>l[2])));
  return el('div','',el('h3','',T('Einfluss der Werte','Influence of the values')),
    el('div','moves',...[...b.params].sort((x,y)=>(y.effect??0)-(x.effect??0)).flatMap(p=>{const bar=el('i','range');bar.style.left='0';bar.style.width=(p.effect??0)/top*100+'%';
      return[asis(el('span','',p.name)),el('span','track',bar),el('span','',num(p.effect??0,1)+' %'+(p.share==null?'':` (${p.share} %)`))]})),
    el('p','dim',T(`Unterschied zwischen bestem und schlechtestem Wert in Punkteprozent, in Klammern der Anteil. Unsicherheit der Schätzung: bis ± ${num(doubt,1)} %.`,`Difference between the best and the worst value in score percent, in brackets the share. Uncertainty of the estimate: up to ± ${num(doubt,1)} %.`)+
      (Math.max(...effects)<doubt?T(' Kein Unterschied ist größer als die Unsicherheit.',' No difference is larger than the uncertainty.'):'')));
}
// BAYES-6: "?" behind the heading, and behind a value that has an explanation in the help file of the run
const own=help=>help?.[LANG]??help?.en??help?.de;
const bayesHelp=b=>Help.button('bayes:'+b.id,T('Was ist eine Bayes-Optimierung?','What is a Bayesian optimization?'),T('Bayes-Optimierung','Bayesian optimization'),[
  [T('Das Verfahren probiert in jeder Runde andere Werte aus und lässt damit Partien gegen die Startwerte spielen. Den nächsten Versuch wählt es dort, wo nach den bisherigen Ergebnissen am meisten zu holen ist.','In every iteration the method tries other values and lets them play games against the start values. It picks the next try where, by the results so far, there is most to gain.')],
  ...own(b.help)?[[own(b.help),'dim']]:[]]);
const paramHelp=(b,p)=>own(p.help)?Help.button('bayes:'+b.id+':'+p.name,T('Was ist '+p.name+'?','What is '+p.name+'?'),p.name,[[own(p.help)]]):null;
// a logarithmic range is drawn by factors
const along=(p,x)=>p.log?Math.log(x):x;
function bayesCards(list){
  return list.map(b=>el('section','card',el('h2','',b.title?b.title:kp(b.id),bayesHelp(b)),el('p','dim',T(`${b.iterations} Runden`,`${b.iterations} iterations`)),
    influence(b),
    el('div','tiles',...b.params.map(p=>el('section','card',asis(el('span','label',p.name)),paramHelp(b,p),el('span','big',p.choices?p.best:b.go||p.log?fine(p.best):num(p.best,0)),
      el('p','dim',`${T('Start','Start')} ${p.choices?p.start:b.go?fine(p.start):num(p.start,0)} · ${T('Wichtigkeit','importance')} ${p.share==null?'–':p.share+' %'}`),
      p.choices?asis(el('p','dim',p.choices.join(' · '))):'',
      chart(p.line.map(([x,y,error])=>({x:along(p,x),y,error})),{scatter:(p.tried??[]).map(([x,y])=>({x:along(p,x),y})),band:true,rules:[[50,'50 %']],digits:1,height:160,from:p.choices?p.choices[0]:fine(p.line[0][0]),to:p.choices?p.choices[p.choices.length-1]:fine(p.line[p.line.length-1][0]),label:p.name})))),
    el('p','dim',T('Geschätzte Punkte in % gegen die Startwerte, mit 95-%-Bereich. Jede Kurve ist ein Schnitt durch die besten Werte der anderen Parameter.','Estimated score in % against the start values, with the 95 % range. Each curve is a cut through the best values of the other parameters.')),
    el('p','dim',T('Die Punkte sind die gemessenen Runden. Sie streuen stark, weil jede nur wenige Partien hat.','The dots are the measured iterations. They scatter widely because each has only a few games.')),
    el('h3','',T('Verlauf der Suche','Course of the search')),
    chart(b.course.map(([x,y])=>({x,y})),{second:b.course.map(([x,,y])=>({x,y})),names:[T('Runde','Iteration'),T('bisher beste','best so far')],digits:1,height:160,rules:[[50,'']],label:T('Punkte','Score')})));
}

// FR-27
const noRating=()=>none(T('Rangliste','Rating list'),T('Die Rangliste braucht Ordo (--ordo) und Partien zwischen mindestens zwei Programmen. Sie wird höchstens alle 10 Minuten neu berechnet.','The rating list needs Ordo (--ordo) and games between at least two programs. It is computed at most every 10 minutes.'));
const ratingBoard=s=>s.go_only?[]:s.ratings?ratingCard(s.ratings):[noRating()];
function ratingCard(r,go){
  const values=r.players.flatMap(p=>[p.rating-(p.error??0),p.rating+(p.error??0)]),lo=Math.min(...values),span=Math.max(...values)-lo||1,at=v=>(v-lo)/span*100;
  return[card(T('Rangliste mit Fehlerbalken','Rating list with error bars'),T(`„${r.anchor}“ ist auf 0 gesetzt. Weiß holt ${num(r.white_score)} % der Punkte, Remisquote ${num(r.draw_ratio)} %.`,`"${r.anchor}" is set to 0. White scores ${num(r.white_score)} %, draw ratio ${num(r.draw_ratio)} %.`),
    el('div','moves',...r.players.flatMap(p=>{const bar=el('i','range'),dot=el('em');bar.style.left=at(p.rating-(p.error??0))+'%';bar.style.width=(2*(p.error??0))/span*100+'%';dot.style.left=at(p.rating)+'%';
      return[asis(el('span','',p.name)),el('span','track',bar,dot),el('span','',signed(p.rating,0))]})),
    table(T(['Platz','Programm','Elo','± (95 %)','Partien','Punkte','CFS zum nächsten'],['Rank','Program','Elo','± (95 %)','Games','Score','CFS over the next']),
      r.players.map((p,i)=>[i+1,kp(p.name),signed(p.rating,0),p.error==null?'–':num(p.error,0),num(p.games,0),num(p.percent)+' %',p.cfs==null?'–':p.cfs+' %'])),
    el('p','dim',T('CFS: Wahrscheinlichkeit, dass der Platz wirklich vor dem nächsten liegt (Näherung aus den Fehlerbalken). Unter 95 % ist die Reihenfolge nicht gesichert.','CFS: chance that this rank really is ahead of the next one (approximated from the error bars). Below 95 % the order is not certain.')))];
}

// Each view: what there is of chess and, below it and apart, what there is of Go.
const chessOverview=s=>s.go_only?[]:overview(s);
const TABS=[['overview',T('Übersicht','Overview'),chessOverview,goOverview],['sprt','SPRT',sprtBoard,goSprt],['spsa','SPSA',spsaBoard,goSpsa],['engine','Engine',engineBoard,goEngine],['opponents',T('Gegner','Opponents'),opponentBoard,goOpponents],['games',T('Partien','Games'),gamesBoard,goGames],['rating',T('Rangliste','Ratings'),ratingBoard,goRating],['bayes','Bayes',bayesBoard,goBayes]];
// The switch of the header (game.js) chooses the game; with one game only, what a view has of it
function view([id,label,chess,go],s){
  const own=chess(s),other=go?.(s)??[],game=Game.of(s.present);
  // an empty view is headed like its tab, whatever the game (PAGE-8)
  const empty=()=>[card(label,T('Hierzu gibt es noch keine Werte.','There are no figures for this yet.'))];
  if(game){const here=game==='go'?other:own;return here.length?here:empty()}
  if(!other.length)return own.length?own:empty();
  return own.filter(Boolean).some(c=>!c.classList.contains('none'))?own:other;
}
// PAGE-8: "?" behind the heading of every test of the views SPRT and SPSA, with content and without
const METHODS={sprt:['SPRT',
  T('Der SPRT-Test prüft, ob eine neue Version stärker ist als die alte. Beide spielen so lange gegeneinander, bis das Ergebnis eindeutig genug ist.','The SPRT test checks whether a new version is stronger than the old one. The two play each other until the result is clear enough.'),
  T('LLR: der Messwert. Erreicht er die obere Grenze, ist der Test bestanden, an der unteren ist er abgelehnt.','LLR: the measured value. At the upper bound the test has passed, at the lower one it is rejected.')],
spsa:['SPSA',
  T('Verfahren, um viele Werte gleichzeitig abzustimmen. In jeder Runde werden alle Werte ein wenig nach oben und unten verschoben, die beiden Fassungen spielen gegeneinander, und die Werte rücken zum Gewinner.','A method to tune many values at once. In every iteration all values are shifted a little up and down, the two versions play each other, and the values move towards the winner.'),
  T('Die Kurven zeigen, wohin sich jeder Wert im Lauf der Runden bewegt.','The curves show where each value moves over the iterations.')]};
// PAGE-9: "?" behind the figures LLR and Elo of a test
const FIGURES={LLR:[
  T('Log-Likelihood-Ratio: Sie sagt, welche Annahme besser zu den bisherigen Partien passt. Steigt sie, spricht mehr dafür, dass die neue Version stärker ist.','Log-likelihood ratio: it says which assumption fits the games so far better. The higher it gets, the more speaks for the new version being stronger.'),
  T('Erreicht sie die obere Grenze, ist der Test bestanden, an der unteren ist er abgelehnt.','At the upper bound the test has passed, at the lower one it is rejected.')],
Elo:[
  T('Die geschätzte Spielstärke der neuen Version im Vergleich zur alten: Ein Plus heißt stärker, ein Minus schwächer.','The estimated strength of the new version compared with the old one: plus means stronger, minus weaker.'),
  T('± ist die Unsicherheit: Mit 95 % Sicherheit liegt der wahre Wert in diesem Bereich.','± is the uncertainty: with 95 % confidence the true value lies within this range.')]};
const LOS=T('LOS ist die Wahrscheinlichkeit, dass die neue Version wirklich stärker ist.','LOS is the likelihood that the new version really is stronger.');
const ask=(key,name,paragraphs)=>Help.button(key,T('Was ist '+name+'?','What is '+name+'?'),name,paragraphs);
function methodHelp(id,cards){
  const about=METHODS[id];
  if(!about)return;
  for(const c of cards){
    const head=c.querySelector('h2');
    if(!head)continue;
    const key=id+':'+head.textContent;
    head.append(ask(key,about[0],[[about[1]],[about[2],'dim']]));
    if(id==='sprt')for(const label of c.querySelectorAll('.tiles .label')){
      const name=label.textContent,text=FIGURES[name];
      if(text)label.after(ask(key+':'+name,name,[[text[0]],[text[1],'dim'],...label.parentElement.textContent.includes('LOS ')?[[LOS,'dim']]:[]]));
    }
  }
}
let state=null,shown='';
function show(){
  const tab=TABS.find(t=>'#'+t[0]===location.hash)??TABS[0];
  for(const a of $('tabs').children)a.setAttribute('aria-current',a.hash==='#'+tab[0]?'page':'false');
  const on=$('tabs').querySelector('[aria-current=page]'),nav=$('tabs');
  nav.scrollLeft=Math.max(0,on.offsetLeft+on.offsetWidth-nav.clientWidth+16);
  if(!state)return;
  const {time,machine,bot,lichess,...rest}=state,key=tab[0]+(tab[0]==='overview'?JSON.stringify(machine):'')+(tab[0]==='games'?JSON.stringify([rest.runs.map(r=>[r.id,r.stats.games]),rest.go_sources,rest.go.map(r=>[r.id,r.played])]):JSON.stringify(rest));
  if(key===shown)return;shown=key;
  const cards=view(tab,state).filter(Boolean);
  methodHelp(tab[0],cards);
  $('main').replaceChildren(...cards);
  fitEvents();
  Help.reanchor();
}
for(const [id,name] of TABS){const a=el('a','',name);a.href='#'+id;$('tabs').append(a)}
addEventListener('hashchange',()=>{show();scrollTo(0,0)});
async function refresh(){
  if(!document.hidden)try{
    const r=await fetch('api/state?lang='+LANG,{cache:'no-store'});if(!r.ok)throw 0;
    state=Game.state(await r.json());$('offline').hidden=true;show();
  }catch(e){$('offline').hidden=false}
  setTimeout(refresh,5000);
}
show();refresh();
})();
