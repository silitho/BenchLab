'use strict';
// What the spectator page and the dashboard both show, once: table, curve, engine, rating list, SPRT figures,
// game list and test computer. The page says its language with Parts.use before it draws anything.
const Parts=(()=>{
let LANG='en';
const T=(de,en)=>LANG==='de'?de:en,locale=()=>T('de-DE','en-GB');
const asis=e=>(e.setAttribute('translate','no'),e);
const el=(tag,cls,...kids)=>{const e=document.createElement(tag);if(cls)e.className=cls;e.append(...kids.filter(k=>k!=null&&k!==false).map(k=>k instanceof Node?k:String(k)));return e};
const kp=text=>asis(el('span','',text??'–'));
const num=(v,d=1)=>v==null?'–':v.toLocaleString(locale(),{minimumFractionDigits:d,maximumFractionDigits:d});
const signed=(v,d=1)=>v==null?'–':(v>0?'+':'')+num(v||0,d);
const tone=v=>v==null?'':v<0?'down':'up';
const day=t=>new Date(t*1000).toLocaleDateString(locale(),{day:'2-digit',month:'2-digit'});
const nps=v=>v==null?'–':v>=1e6?num(v/1e6,2)+T(' Mio.',' M'):num(v/1e3,0)+T(' Tsd.',' k');
const testName=r=>r.title??r.id.split('/').pop();
const testLink=id=>id?`./?lang=${LANG}&test=${encodeURIComponent(id)}#results`:null;
// ME-1083: a name that leads to its test or queue entry, in the look of the other links
const queueHref=key=>`./?lang=${LANG}&entry=${encodeURIComponent(key??'')}#queue`;
function named(text,href){if(!href)return text;const a=document.createElement('a');a.className='tl';a.href=href;a.textContent=text;return a}
const card=(title,note,...kids)=>el('section','card',el('h2','',title),note&&el('p','dim',note),...kids);
const tile=(label,value,note,cls,extra)=>el('section','card tile',el('span','label',label),el('span','big '+(cls??'')+(String(value).length>11?' long':''),value),extra,el('p','dim',note));

// One table for everything. Names are bold, Elo is green or orange, a share gets a small bar; with more
// than four columns a phone shows each row as a block (ME-1063)
const NAMES=['Test','Lauf','Match','Name','Programm','Program','Engine','Gegner','Opponent','Eröffnung','Opening'];
const ELO=['Elo','Elo (95 %)','Elo zur vorigen','Elo to the one before','Summe','Sum'];
function cell(c,label){
  const e=el('td',NAMES.includes(label)?'wide':'',c??'–');e.dataset.label=label;
  const text=typeof c==='string'?c:'';
  // A long text in any other column wraps, so that it does not squeeze the name (ME-1070); a name breaks at "_" first
  if(!NAMES.includes(label)&&(c?.textContent??text).length>20)e.classList.add('long');
  if(NAMES.includes(label)&&text.includes('_'))e.replaceChildren(...text.split('_').flatMap((part,i)=>i?['_',el('wbr'),part]:[part]));
  if(ELO.includes(label)&&/^[+−-]/.test(text))e.classList.add(text[0]==='+'?'up':'down');
  const share=text.match(/^(\d+(?:[.,]\d+)?) %$/);
  if(share){const fill=el('i');fill.style.width=Math.min(100,parseFloat(share[1].replace(',','.')))+'%';e.replaceChildren(el('span','share',el('span','track',fill),text))}
  return e;
}
// ME-1078: a long list shows one page at a time. One choice of rows a page for every list, kept in the browser
const SIZES=[5,10,25,50,100,0];
const keptSize=()=>{try{const kept=localStorage.getItem('pagesize');if(kept!==null&&SIZES.includes(+kept))return +kept}catch(e){}return null};
let chosenSize=null;const turned=new Map(); // the page of each list, kept when the page draws again
const size=(preset=10)=>chosenSize??keptSize()??preset; // without a choice each list has its preset
// "Per page", the same under every long list: all numbers side by side (ME-1080)
function chooser(current,pick){
  const row=el('span','sizes',...SIZES.map(n=>{const b=el('button','',n?String(n):T('Alle','All'));b.type='button';b.value=n;b.onclick=()=>pick(n);return b}));
  row.setAttribute('role','group');row.setAttribute('aria-label',T('Zeilen je Seite','Rows per page'));
  const box=el('span','persize',el('span','dim',T('Je Seite','Per page')),row);
  box.draw=()=>{for(const b of row.children)b.setAttribute('aria-pressed',String(+b.value===current()))};
  box.draw();return box;
}
// the choice for all lists built with paged; the caller draws itself again
const choose=n=>{chosenSize=n;turned.clear();try{localStorage.setItem('pagesize',n)}catch(e){}for(const other of document.querySelectorAll('.pager'))other.draw()};
// Fills box with the page of items (after `keep`) and gives back the bar to turn the pages, or null for a short list
function paged(box,key,items,make=x=>x,keep=[]){
  const nav=el('div','pager'),back=el('button','',T('‹ Zurück','‹ Back')),next=el('button','',T('Weiter ›','Next ›')),where=el('span',''),per=chooser(()=>size(),choose);
  back.type=next.type='button';nav.append(back,where,next,per);
  nav.draw=()=>{
    const each=size()||Math.max(1,items.length),pages=Math.max(1,Math.ceil(items.length/each)),page=Math.min(turned.get(key)??0,pages-1);
    box.replaceChildren(...keep,...items.slice(page*each,(page+1)*each).map(make));
    where.textContent=T(`Seite ${page+1} von ${pages}`,`Page ${page+1} of ${pages}`);
    back.hidden=next.hidden=where.hidden=pages<2;back.disabled=!page;next.disabled=page>=pages-1;per.draw();
  };
  const turn=step=>{turned.set(key,Math.max(0,(turned.get(key)??0)+step));nav.draw();if(box.getBoundingClientRect().top<0)box.scrollIntoView()};
  back.onclick=()=>turn(-1);next.onclick=()=>turn(1);
  nav.draw();
  return items.length>Math.min(size()||10,10)?nav:null;
}

// make(item) gives the cells of a row; without it the items are the rows. key names the list, so that its page is kept
function table(head,rows,key,make=r=>r){
  const full=head.every(h=>typeof h==='string'&&h);
  const grid=el('table',head.length>4&&full?'stack':''),top=el('tr',head.every(h=>h==='')?'nohead':'',...head.map(h=>el('th','',h)));
  const row=r=>el('tr','',...make(r).map((c,i)=>cell(c,String(head[i].textContent??head[i]))));
  const box=el('div','scroll',grid);
  if(!full){grid.append(top,...rows.map(row));return box}  // conditions and crosstable stay whole
  const nav=paged(grid,key??head.join('|'),rows,row,[top]);
  return nav?el('div','paging',box,nav):box;
}

const SVG='http://www.w3.org/2000/svg';
const node=(name,attrs)=>{const e=document.createElementNS(SVG,name);for(const k in attrs)e.setAttribute(k,attrs[k]);return e};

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
function chart(points,{cls='',rules=[],dots=false,digits=1,height=220,from,to,label,second=[],names,band=false,scatter=[],href,key}={}){
  if(!points.length)return el('p','dim',T('Noch keine Werte.','No values yet.'));
  const ys=points.flatMap(p=>[p.y-(p.error??0),p.y+(p.error??0)]).concat(second.map(p=>p.y),scatter.map(p=>p.y),rules.map(r=>r[0]));
  let lo=Math.min(...ys),hi=Math.max(...ys);const pad=(hi-lo||1)*.12;lo-=pad;hi+=pad;
  const x0=Math.min(points[0].x,second[0]?.x??Infinity),x1=Math.max(points[points.length-1].x,second[second.length-1]?.x??-Infinity),x=v=>x1===x0?50:(v-x0)/(x1-x0)*100,y=v=>100-(v-lo)/(hi-lo)*100;
  const box=el('div','chart '+cls),svg=node('svg',{viewBox:'0 0 100 100',preserveAspectRatio:'none','aria-hidden':'true'});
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

// WATCH-76: the LLR on its way to one of the two bounds. Each side of zero has its colour, the zone beyond
// a bound is tinted, both axes carry values and the latest value stands at the latest point.
function llrChart(curve,{lower,upper,href,key}){
  const points=curve.map(([x,y])=>({x,y,tip:[T('Partie ','Game ')+num(x,0),'LLR '+num(y,2)]})),last=points[points.length-1];
  const ys=points.map(p=>p.y),hi=Math.max(upper,...ys)*1.19,lo=Math.min(lower,...ys)*1.19;
  // games axis from 0 with at most six steps of 1, 2 or 5 times a power of ten
  const raw=Math.max(1,last.x/6),mag=10**Math.floor(Math.log10(raw)),step=[1,2,5,10].map(f=>f*mag).find(v=>v>=raw),end=Math.max(1,Math.ceil(last.x/step))*step;
  const x=v=>v/end*100,y=v=>(hi-v)/(hi-lo)*100,side=v=>v<0?'down':'up';
  const box=el('div','chart llr-curve'),svg=node('svg',{viewBox:'0 0 100 100',preserveAspectRatio:'none','aria-hidden':'true'});
  box.setAttribute('role','group');
  box.setAttribute('aria-label',`LLR ${T('letzter Wert','latest value')} ${num(last.y,2)}`);
  const line=(v,cls)=>node('line',{x1:0,x2:100,y1:y(v),y2:y(v),class:cls});
  svg.append(node('rect',{x:0,y:0,width:100,height:y(upper),class:'zone up'}),node('rect',{x:0,y:y(lower),width:100,height:100-y(lower),class:'zone down'}),
    line(upper/2,'grid'),line(lower/2,'grid'),line(upper,'bound up'),line(lower,'bound down'),line(0,'zero'),node('line',{x1:0,x2:100,y1:100,y2:100,class:'axis'}));
  const path=points.map(p=>`${x(p.x).toFixed(2)},${y(p.y).toFixed(2)}`).join(' ');
  // one inner picture above zero and one below: each cuts the curve off at the zero line
  for(const [cls,top,height] of [['up',0,y(0)],['down',y(0),100-y(0)]]){
    const half=node('svg',{x:0,y:top,width:100,height,viewBox:`0 ${top} 100 ${height}`,preserveAspectRatio:'none',class:'half '+cls});
    half.append(node('polygon',{points:`${x(points[0].x)},${y(0)} ${path} ${x(last.x)},${y(0)}`}),node('polyline',{points:path}));
    svg.append(half);
  }
  box.append(svg);
  const label=(cls,text,left,top)=>{const s=el('span',cls,text);if(left!=null)s.style.left=left+'%';if(top!=null)s.style.top=top+'%';box.append(s);return s};
  for(const v of [upper,upper/2,0,lower/2,lower])label('yl'+(v===upper?' up':v===lower?' down':''),v?signed(v,2):'0',null,y(v));
  for(let g=0;g<=end;g+=step)label('xl',num(g,0),x(g));
  label('xname',T('Partien','Games'));
  label('zname up',T('▲ angenommen','▲ accepted'),null,y(upper));
  label('zname down',T('▼ abgelehnt','▼ rejected'),null,y(lower));
  const dot=el('i',side(last.y));dot.style.left=x(last.x)+'%';dot.style.top=y(last.y)+'%';box.append(dot);
  const now=label('now '+side(last.y),'',x(last.x),y(last.y));now.dataset.v=signed(last.y,2);now.style.setProperty('--x',-x(last.x)+'%');
  hover(box,points,x,y,key??'LLR',p=>p.tip,()=>href??null);
  const bound=last.y<0?lower:upper,share=num(Math.min(100,Math.abs(last.y/bound)*100),0);
  const how=Math.abs(last.y)>=Math.abs(bound)?(last.y<0?T('Grenze zur Ablehnung erreicht','Bound of rejection reached'):T('Grenze zur Annahme erreicht','Bound of acceptance reached'))
    :last.y<0?T(`${share} % des Wegs zur Ablehnung`,`${share} % of the way to rejection`):T(`${share} % des Wegs zur Annahme`,`${share} % of the way to acceptance`);
  return el('div','llrbox',el('div','llrhead',el('h3','',T('LLR-Verlauf bis zur Grenze','LLR on its way to a bound')),
    el('span','',T('Partie ','Game ')+num(last.x,0)+' · ',el('b',side(last.y),how))),box);
}

// FR-20: what the LLR is made of
function pairBars(penta){
  const max=Math.max(1,...penta),names=T(['0 Punkte','½ Punkt','1 Punkt','1½ Punkte','2 Punkte'],['0 points','½ point','1 point','1½ points','2 points']);
  return el('div','bars pairs',...penta.flatMap((v,i)=>{const fill=el('i',i<2?'down':i>2?'up':'');fill.style.width=v/max*100+'%';return[el('span','',names[i]),el('span','track',fill),el('span','',num(v,0))]}));
}
// WATCH-71: the game pairs as a block of their own, with the engine whose points they are
const pairs=(penta,who)=>{
  if(!penta?.some(v=>v))return null;
  const n=num(penta.reduce((a,v)=>a+v,0),0);
  return el('div','sec',el('p','sechead',T('Partiepaare','Game pairs'),el('small','',T(`${n} Paare`,`${n} pairs`)+(who?T(` · Punkte für „${who}“`,` · points of "${who}"`):''))),pairBars(penta));
};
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
const goBoth=board=>bothGames((board?.matches??[]).map(r=>({...r,win:r.black,cut:r.resigned})),{timed:T('beide Engines, alle Go-Läufe','both engines, all Go matches'),
  win:T('Schwarz gewinnt','Black wins'),cut:T('Aufgegeben','Resigned'),how:T('Anteil der Partien','share of the games'),title:T('Partien je Lauf','Games per match'),name:T('Lauf','Match')});
const chessBoth=rows=>bothGames(rows.filter(r=>r.games&&r.length!=null).map(r=>({...r,title:testName(r),win:r.white,cut:r.adjudicated})),
  {timed:T('nur die geprüfte Fassung','the version under test only'),win:T('Weiß gewinnt','White wins'),cut:T('Vorzeitig gewertet','Adjudicated'),
    how:T('Anteil der Partien','share of the games'),title:T('Partien je Test','Games per test'),name:'Test'});

// FR-27
const noRating=()=>card(T('Rangliste','Rating list'),T('Die Rangliste braucht Ordo (--ordo) und Partien zwischen mindestens zwei Programmen. Sie wird höchstens alle 10 Minuten neu berechnet.','The rating list needs Ordo (--ordo) and games between at least two programs. It is computed at most every 10 minutes.'));
function ratingCard(r,go){
  const values=r.players.flatMap(p=>[p.rating-(p.error??0),p.rating+(p.error??0)]),lo=Math.min(...values),span=Math.max(...values)-lo||1,at=v=>(v-lo)/span*100;
  return[card(T('Rangliste mit Fehlerbalken','Rating list with error bars'),T(`„${r.anchor}“ ist auf 0 gesetzt. Weiß holt ${num(r.white_score)} % der Punkte, Remisquote ${num(r.draw_ratio)} %.`,`"${r.anchor}" is set to 0. White scores ${num(r.white_score)} %, draw ratio ${num(r.draw_ratio)} %.`),
    el('div','moves',...r.players.flatMap(p=>{const bar=el('i','range'),dot=el('em');bar.style.left=at(p.rating-(p.error??0))+'%';bar.style.width=(2*(p.error??0))/span*100+'%';dot.style.left=at(p.rating)+'%';
      return[asis(el('span','',p.name)),el('span','track',bar,dot),el('span','',signed(p.rating,0))]})),
    table(T(['Platz','Programm','Elo','± (95 %)','Partien','Punkte','CFS zum nächsten'],['Rank','Program','Elo','± (95 %)','Games','Score','CFS over the next']),
      r.players.map((p,i)=>[i+1,kp(p.name),signed(p.rating,0),p.error!=null?num(p.error,0):p.name===r.anchor?T('Bezugspunkt','anchor'):'–',num(p.games,0),num(p.percent)+' %',p.cfs==null?'–':p.cfs+' %'])),
    el('p','dim',T('CFS: Wahrscheinlichkeit, dass der Platz wirklich vor dem nächsten liegt (Näherung aus den Fehlerbalken). Unter 95 % ist die Reihenfolge nicht gesichert.','CFS: chance that this rank really is ahead of the next one (approximated from the error bars). Below 95 % the order is not certain.')))];
}


// The figures of a test, SPRT or not: the bar to a bound, the tiles, the game pairs and the LLR curve
function llrBar(llr,lower,upper){
  const bar=el('div','bar llrbar'),fill=el('i'),bound=(llr??0)>=0?upper:lower,share=Math.min(1,Math.abs((llr??0)/bound))*50;
  fill.style.left=((llr??0)>=0?50:50-share)+'%';fill.style.width=share+'%';bar.append(fill,el('b'));
  bar.setAttribute('role','img');bar.setAttribute('aria-label',T(`${num(share*2,0)} Prozent des Wegs zur ${bound>0?'Annahme':'Ablehnung'}`,`${num(share*2,0)} percent of the way to ${bound>0?'acceptance':'rejection'}`));
  return bar;
}
function figures(d){
  const p=d.sprt,tiles=[
    p&&tile('LLR',num(d.llr),`${T('Grenzen','Bounds')} ${num(p.lower,2)} / ${num(p.upper,2)}`),
    tile(T('Partien','Games'),num(d.games,0)+(d.total?' / '+num(d.total,0):''),d.wdl?`${d.wdl.map(n=>num(n,0)).join(' / ')} ${T('(S / R / N)','(W / D / L)').replaceAll(' ','\u00a0')}`:''),
    d.elo!==undefined&&tile('Elo',signed(d.elo),[d.error==null?'':`± ${num(d.error)} (95 %)`,d.los==null?'':`LOS\u00a0${num(d.los)}\u00a0%`].filter(Boolean).join(' · '),tone(d.elo)),
    d.nelo!=null&&tile('nElo',signed(d.nelo),`± ${num(d.nerror)} (95 %)`,tone(d.nelo)),
    d.time!=null&&tile(d.timeLabel,d.time,d.timeNote??'')].filter(Boolean);
  if(p&&tiles[0])tiles[0].querySelector('.big').textContent=num(d.llr,2);
  return[p&&llrBar(d.llr,p.lower,p.upper),el('div','tiles kpi',...tiles),
    pairs(d.penta,d.who),
    d.foot?el('p','dim',d.foot):null,
    p&&d.curve?.length>1?llrChart(d.curve,{lower:p.lower,upper:p.upper,href:d.href,key:d.key}):null].filter(Boolean);
}

// The test computer
function bars(rows){
  const max=Math.max(1,...rows.map(c=>c.percent));
  return el('div','bars cpu',...rows.flatMap(c=>{const fill=el('i','');fill.style.width=c.percent/max*100+'%';return[el('span','',c.what),el('span','track',fill),el('span','',num(c.percent,0)+' %')]}));
}
const facts=list=>el('dl','nums',...list.map(([k,v])=>el('div','',el('dt','',k),el('dd','',v??T('offen','open')))));
function machine(m){
  const gb=v=>num(v/2**30),cores=m.cores.fast?T(`${m.cores.fast} schnelle + ${m.cores.slow} sparsame`,`${m.cores.fast} fast + ${m.cores.slow} efficient`):m.cores.all;
  return[facts([[T('Auslastung (1 / 5 / 15 min)','Load (1 / 5 / 15 min)'),m.load.map(x=>num(x)).join(' / ')],[T('Kerne','Cores'),cores],[T('Arbeitsspeicher','Memory'),m.memory.used?`${gb(m.memory.used)} ${T('von','of')} ${gb(m.memory.total)} GB`:T('nicht verfügbar','not available')]]),
    el('h3','',T('Rechenzeit (100 % = ein Kern)','CPU time (100 % = one core)')),m.cpu?bars(m.cpu):el('p','dim',T('Wird in einigen Sekunden gemessen.','Measured in a few seconds.')),
    m.cpu&&m.cpu_seconds?el('p','dim',T(`Mittel der letzten ${m.cpu_seconds} Sekunden.`,`Mean of the last ${m.cpu_seconds} seconds.`)):null].filter(Boolean);
}

// The results of the Go matches against other programs, each pairing seen from one side: the same cards and
// table as in chess, with the engine in the place of the version
// seen from the engine named first in its oldest match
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
const goResults=board=>goPairs(board?.opponents??[]).flat().map(o=>({...o,version:o.engine})).sort((a,b)=>a.date-b.date);

// The games of one test: which to show and their table
const RESULTS=()=>[['',T('alle','all')],['win',T('gewonnen','won')],['draw',T('remis','drawn')],['loss',T('verloren','lost')]];
function filterGames(games,who,result,how){
  const outcome=g=>g.result==='1/2-1/2'?'draw':(g.result==='1-0')===(g.white===who)?'win':'loss';
  return games.filter(g=>(g.white===who||g.black===who)&&(!result||outcome(g)===result)&&(!how||g.how===how));
}
const count=n=>el('p','dim',T(`${num(n,0)} Partien`,`${num(n,0)} games`));
// number(game) gives the link or button that opens the replay; the newest game stands first.
// who is the engine from whose side the results are coloured (ME-1082)
const link=e=>{e.classList.add('nr');return e};
function piece(colour,name,who){const s=el('span','pn',el('i',colour),asis(el(name===who?'b':'span','',name??'–')));return s}
function result(g,who){
  const text=String(g.result??'–').replace(/1\/2/g,'½');
  const side=who&&(g.white===who?'1-0':g.black===who?'0-1':null);
  return el('span','res'+(!side?'':g.result===side?' won':g.result==='1-0'||g.result==='0-1'?' lost':''),text);
}
const games_=t=>{t.querySelector('table').classList.add('glist');return t};
function gameList(games,names,number,key='games',who){
  const nm=n=>names?.[n]??n,most=Math.max(1,...games.map(g=>+g.moves||0));
  const length=m=>{const fill=el('i','');fill.style.width=(+m||0)/most*100+'%';return el('span','len',el('span','track',fill),el('span','',m??'–'))};
  const note=who?[el('p','dim',T(`Farben beim Ergebnis aus Sicht von „${nm(who)}“: grün gewonnen, orange verloren, grau remis`,`Result colours as seen from "${nm(who)}": green won, orange lost, grey drawn`))]:[];
  return[count(games.length),...note,games_(table(T(['Nr.','Weiß','Schwarz','Ergebnis','Ende','Züge','Eröffnung'],['No.','White','Black','Result','Ending','Moves','Opening']),
    [...games].reverse(),key,g=>[link(number(g)),piece('w',nm(g.white),who&&nm(who)),piece('b',nm(g.black),who&&nm(who)),result(g,who),g.how,length(g.moves),g.opening]))];
}
const goGameList=(games,number,key='go games')=>[count(games.length),games_(table(T(['Nr.','Schwarz','Weiß','Ergebnis'],['No.','Black','White','Result']),
  [...games].reverse(),key,g=>[link(number(g)),piece('b',g.black),piece('w',g.white),result(g)]))];

// ---- the engine's health, written with el(tag,text,class) ----
const engine=(()=>{
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const kp=text=>asis(el('span',text??'–'));
const shortDay=day;
// Speed and depth compare only under the same conditions: each set of them has its own colour (ME-1053)
const HUES=6;
function condName(c){
  if(!c)return T('Bedingungen unbekannt','conditions unknown');
  const n=v=>v.toLocaleString(locale(),{maximumFractionDigits:3});
  if(c.size!==undefined){  // Go: board and clock
    const t=c.time,clock=!t?T('ohne Uhr','no clock'):t.system==='byoyomi'?`${n(t.main)} s + ${n(t.periods)}×${n(t.period)} s`:t.system==='fischer'?`${n(t.main)}+${n(t.increment)}`:
      !t.stones?`${n(t.main)} s`:t.main?`${n(t.main)} s + ${n(t.period)} s/${n(t.stones)}`:`${n(t.period)} s/${n(t.stones)} ${T('Züge','moves')}`;
    return `${c.size}×${c.size} · ${clock}`;
  }
  const limit=c.nodes?T(`${n(c.nodes)} Knoten je Zug`,`${n(c.nodes)} nodes per move`):c.depth?T(`Tiefe ${c.depth}`,`depth ${c.depth}`):c.move?T(`${n(c.move)} s je Zug`,`${n(c.move)} s per move`):c.base?`${n(c.base)}+${n(c.inc)}`:T('ohne Uhr','no clock');
  return[limit,c.threads>1?`${c.threads} Threads`:'',...(c.options??[]).filter(o=>!o.startsWith('Hash=')),c.games===1?T('1 Partie','1 game at once'):T(`${c.games} Partien`,`${c.games} games at once`)].filter(x=>x).join(' · ');
}
const condKey=c=>c?JSON.stringify(c.size!==undefined?[c.size,c.time]:[c.base,c.inc,c.move,c.nodes,c.depth,c.threads,c.games,c.options]):null;
// [class of the colour per set of conditions, the sets shown in the legend]: the six used last, the rest grey
function condColours(rows){
  const recent=[...new Set([...rows].reverse().map(r=>condKey(r.cond)).filter(k=>k))].slice(0,HUES);
  const ordered=[...new Set(rows.map(r=>condKey(r.cond)))].filter(k=>recent.includes(k));
  return[k=>'c'+(ordered.includes(k)?ordered.indexOf(k)+1:0),ordered.map(k=>[k,rows.find(r=>condKey(r.cond)===k).cond])];
}
// ME-1082: settings that every set of conditions shares are named once, below the legend
function split(rows){
  const sets=[...new Map(rows.filter(r=>r.cond?.options).map(r=>[condKey(r.cond),r.cond])).values()];
  const plain=o=>!o.startsWith('Hash=');
  const common=sets.length<2?[]:sets[0].options.filter(o=>plain(o)&&sets.every(c=>c.options.includes(o)));
  return[rows.map(r=>r.cond?.options?{...r,cond:{...r.cond,options:r.cond.options.filter(o=>plain(o)&&!common.includes(o))}}:r),common];
}
function condLegend(rows,colour,sets,common){
  if(!sets.length)return[];
  const chess=sets[0][1].size===undefined,limit=c=>condName({...c,threads:1,options:[],games:0}).split(' · ')[0];
  const nps=c=>(c.options??[]).find(o=>o.startsWith('NpsLimit='))?.slice(9),more=c=>(c.options??[]).filter(o=>!o.startsWith('NpsLimit='));
  const brake=chess&&sets.some(([,c])=>nps(c)),threads=chess&&sets.some(([,c])=>c.threads>1),extra=chess&&sets.some(([,c])=>more(c).length);
  const columns=[[T('Farbe','Colour'),([k])=>swatch(colour(k),'')],
    ...chess?[[T('Bedenkzeit','Time control'),([,c])=>el('b',limit(c))]]:[[T('Brett','Board'),([,c])=>el('b',`${c.size}×${c.size}`)],[T('Bedenkzeit','Time control'),([,c])=>condName(c).split(' · ').slice(1).join(' · ')]],
    ...brake?[[T('Knotenbremse (NpsLimit)','Node speed limit (NpsLimit)'),([,c])=>nps(c)?num(+nps(c),0):'–']]:[],
    ...threads?[['Threads',([,c])=>String(c.threads??1)]]:[],
    ...extra?[[T('Weitere Einstellungen','Other settings'),([,c])=>more(c).join(' · ')||'–']]:[],
    ...chess?[[T('Partien gleichzeitig','Games at once'),([,c])=>String(c.games??'–')]]:[]];
  const lines=sets.map(set=>columns.map(([,of])=>of(set)));
  if(rows.some(r=>colour(condKey(r.cond))==='c0'))lines.push(columns.map((x,i)=>i===0?swatch('c0',''):i===1?el('b',T('andere','others')):''));
  const box=el('div',null,'hlegend');
  box.append(el('h3',T('Testbedingungen je Farbe','Test conditions by colour')),table(columns.map(x=>x[0]),lines));
  if(common.length)box.append(el('p',T('Bei allen gleich: ','The same for all: ')+common.join(', ')+'.','dim'));
  return[box];
}
// The test before row i with the same conditions and a value
function comparable(rows,i,key){
  const own=condKey(rows[i].cond);if(own==null)return null;
  for(let j=i-1;j>=0;j--)if(rows[j][key]!=null&&condKey(rows[j].cond)===own)return j;
  return null;
}
function sinceLast(rows,i,key){
  const j=rows[i][key]==null?null:comparable(rows,i,key);
  if(j==null||!rows[j][key])return null;
  const q=Math.round((rows[i][key]-rows[j][key])/rows[j][key]*100);
  return[el('em',(q>=2?'▲ ':q<=-2?'▼ ':'± ')+Math.abs(q)+' %',q>=2?'plus':q<=-2?'minus':null),j];
}
const swatch=(cls,text)=>{const e=el('span',null,'cond');e.append(el('i',null,cls),el('span',text));return e};
const niceStep=max=>{const raw=max/4,base=10**Math.floor(Math.log10(raw));return[1,2,2.5,5,10].map(m=>m*base).find(s=>s>=raw)};
// go: the rows are Go matches; plain: more or less is neither good nor bad
function healthChart(rows,colour,key,title,unit,digits,{scale=1,go=false,plain=false}={}){
  const nr=i=>(go?T('Lauf ','Match '):'Test ')+(i+1);
  const card=el('section',null,'hcard');card.append(el('h3',title));
  const have=rows.map((r,i)=>i).filter(i=>rows[i][key]!=null);
  if(!have.length){card.append(el('p',T('Noch keine Messwerte.','No measurements yet.'),'tiny'));return card}
  const last=have[have.length-1],value=i=>num(rows[i][key]/scale,digits);
  const big=el('p',null,'hbig');big.append(el('b',value(last)),el('span',unit));
  const note=el('p',null,'hnote'),moved=sinceLast(rows,last,key);
  note.append(`${nr(last)} · ${condName(rows[last].cond)} · `);
  if(moved&&plain)moved[0].className='';
  if(moved)note.append(moved[0],go?T(` zu Lauf ${moved[1]+1}`,` on match ${moved[1]+1}`):T(` zu Test ${moved[1]+1}`,` on test ${moved[1]+1}`));
  else note.append(T('noch kein Vergleich','nothing to compare yet'));
  const max=Math.max(...have.map(i=>rows[i][key]/scale))||1,step=niceStep(max),top=Math.ceil(max/step)*step;
  const plot=el('div',null,'hplot'),bars=el('div',null,'hbars'),readout=el('p',null,'hread');
  for(let v=0;v<=top+step/2;v+=step){const line=el('div',null,'hgrid');line.style.bottom=v/top*100+'%';line.append(el('span',v.toLocaleString(locale(),{maximumFractionDigits:2})));plot.append(line)}
  const say=i=>readout.textContent=`${nr(i)} · ${shortDay(rows[i].date)} · ${testName(rows[i])} · ${value(i)} ${unit} · ${condName(rows[i].cond)}`;
  rows.forEach((r,i)=>{
    const slot=el('button',null,'hslot');slot.type='button';
    if(r[key]!=null){const bar=el('i',null,colour(condKey(r.cond)));bar.style.height=r[key]/scale/top*100+'%';slot.append(bar);
      slot.setAttribute('aria-label',`${nr(i)}: ${value(i)} ${unit}`);slot.onpointerenter=slot.onfocus=slot.onclick=()=>say(i)}
    else slot.disabled=true;
    bars.append(slot);
  });
  say(last);plot.append(bars);
  const ends=el('div',null,'ends hends');ends.append(el('span',nr(0)),el('span',nr(rows.length-1)));
  card.append(big,note,plot,ends,readout);return card;
}
function healthTable(rows,colour){
  const heads=T(['Test','Bedingungen','Knoten/s','Änderung','Tiefe','Änderung','Fehler'],['Test','Conditions','Nodes/s','Change','Depth','Change','Failures']);
  const most=key=>Math.max(...rows.map(r=>r[key]??0))||1,max={nps:most('nps'),depth:most('depth')};
  const wrap=el('div',null,'scroll hwrap'),t=el('table',null,'htable'),head=el('tr');
  for(const h of heads)head.append(el('th',h));
  t.append(head);
  const measure=(r,key,text)=>{
    if(r[key]==null)return el('span','–');
    const box=el('span',null,'meter'),track=el('span',null,'track'),fill=el('i',null,colour(condKey(r.cond)));
    fill.style.width=r[key]/max[key]*100+'%';track.append(fill);box.append(track,el('span',text));return box;
  };
  const failures=r=>{
    if(r.time==null)return el('span','–');
    const found=[[r.time,T(['Zeitverlust','Zeitverluste'],['time loss','time losses'])],[r.crash,T(['Absturz','Abstürze'],['crash','crashes'])],[r.stall,T(['Hänger','Hänger'],['hang','hangs'])],[r.illegal,T(['illegaler Zug','illegale Züge'],['illegal move','illegal moves'])]]
      .filter(([n])=>n).map(([n,words])=>`${n} ${words[n===1?0:1]}`);
    return el('span',found.length?found.join(', '):T('✓ fehlerfrei','✓ clean'),'pill '+(found.length?'bad':'ok'));
  };
  for(let i=rows.length-1;i>=0;i--){
    const r=rows[i],name=el('span',null,'tname'),sub=el('small',`Test ${i+1} · ${shortDay(r.date)}${r.version?' · ':''}`);
    if(r.version)sub.append(kp(r.version));
    name.append(asis(el('strong',testName(r))),sub);
    const cells=[name,swatch(colour(condKey(r.cond)),condName(r.cond)),measure(r,'nps',r.nps==null?'':num(r.nps/1e6,2)+T(' Mio.',' M')),sinceLast(rows,i,'nps')?.[0]??el('span','–'),
      measure(r,'depth',r.depth==null?'':num(r.depth)),sinceLast(rows,i,'depth')?.[0]??el('span','–'),failures(r)];
    const line=el('tr');
    cells.forEach((c,n)=>{const td=el('td');td.dataset.label=n===5?T('Änderung Tiefe','Change in depth'):n===3?T('Änderung Knoten/s','Change in nodes/s'):heads[n];td.append(c);line.append(td)});
    t.append(line);
  }
  wrap.append(t);return wrap;
}
// The engine's health: the same on both pages
function health(rows){
  if(!rows.length)return[el('p',T('Noch keine gespeicherten Tests.','No stored tests yet.'),'tiny')];
  const known=rows.filter(r=>r.time!=null),total=k=>known.length?num(known.reduce((a,r)=>a+(r[k]??0),0),0):null;
  const [shown,common]=split(rows),[colour,sets]=condColours(shown),legend=condLegend(shown,colour,sets,common);
  const grid=el('div',null,'hcharts');
  grid.append(healthChart(shown,colour,'nps',T('Knoten je Sekunde','Nodes per second'),T('Mio. Knoten/s','M nodes/s'),2,{scale:1e6}),healthChart(shown,colour,'depth',T('Suchtiefe je Zug','Search depth per move'),T('Halbzüge','plies'),1));
  const box=el('div');box.className='enginebox';
  box.append(facts([[T('Zeitverluste','Time losses'),total('time')],[T('Abstürze','Crashes'),total('crash')],[T('Hänger','Hangs'),total('stall')],[T('Illegale Züge','Illegal moves'),total('illegal')]]),...legend,grid,
    el('p',T('Tempo und Tiefe lassen sich nur unter gleichen Bedingungen vergleichen. „Änderung“ vergleicht mit dem letzten Test in derselben Farbe.','Speed and depth compare only under the same conditions. “Change” compares with the last test of the same colour.'),'tiny'),
    healthTable(shown,colour));
  return[box,...chessBoth(rows)];
}
// The Go matches like the chess tests (ME-1069): bars and a table of the first engine of every match
function goTable(rows,colour,search){
  const thousands=v=>v==null?'–':num(v/1e3,1)+T(' Tsd.',' k');
  const heads=[T('Lauf','Match'),T('Bedingungen','Conditions'),T('s je Zug','s per move'),T('Längster Zug','Longest move'),T('Züge','Moves'),
    ...search?[T('Simulationen/s','Simulations/s'),T('Besuche je Zug','Visits per move')]:[],T('Fehler','Failures')];
  const wrap=el('div',null,'scroll hwrap'),t=el('table',null,'htable gotable'),head=el('tr');
  for(const h of heads)head.append(el('th',h));
  t.append(head);
  const measure=(r,key,text)=>{
    if(r[key]==null)return el('span','–');
    const box=el('span',null,'meter'),track=el('span',null,'track'),fill=el('i',null,colour(condKey(r.cond)));
    fill.style.width=r[key]/(Math.max(...rows.map(x=>x[key]??0))||1)*100+'%';track.append(fill);box.append(track,el('span',text));return box;
  };
  for(let i=rows.length-1;i>=0;i--){
    const r=rows[i],name=el('span',null,'tname'),sub=el('small',`${T('Lauf','Match')} ${i+1} · ${shortDay(r.date)} · `);
    sub.append(kp(r.engine));name.append(asis(el('strong',testName(r))),sub);
    const found=[[r.time,T(['Zeitverlust','Zeitverluste'],['time loss','time losses'])],[r.failure,T(['Ausfall','Ausfälle'],['failure','failures'])]]
      .filter(([n])=>n).map(([n,words])=>`${n} ${words[n===1?0:1]}`);
    const cells=[name,swatch(colour(condKey(r.cond)),condName(r.cond)),measure(r,'seconds',num(r.seconds,2)+' s'),measure(r,'longest',num(r.longest,1)+' s'),
      measure(r,'length',num(r.length,0)),...search?[measure(r,'per_second',thousands(r.per_second)),measure(r,'visits',thousands(r.visits))]:[],
      el('span',found.length?found.join(', '):T('✓ fehlerfrei','✓ clean'),'pill '+(found.length?'bad':'ok'))];
    const line=el('tr');
    cells.forEach((c,n)=>{const td=el('td');td.dataset.label=heads[n];td.append(c);line.append(td)});
    t.append(line);
  }
  wrap.append(t);return wrap;
}
function go(board){
  const all=board?.engines??[],rows=all.filter(r=>r.first);
  if(!rows.length)return[];
  const total=k=>num(all.reduce((a,r)=>a+r[k],0),0),[colour,sets]=condColours(rows),legend=condLegend(rows,colour,sets,[]);
  const search=rows.some(r=>r.visits!=null),grid=el('div',null,'hcharts gocharts');
  const add=(key,title,unit,digits,more)=>grid.append(healthChart(rows,colour,key,title,unit,digits,{go:true,...more}));
  add('seconds',T('Zeit je Zug','Time per move'),'s',2,{plain:true});
  add('longest',T('Längster Zug','Longest move'),'s',1,{plain:true});
  add('length',T('Partielänge','Game length'),T('Züge','moves'),0,{plain:true});
  if(search){
    add('per_second',T('Simulationen je Sekunde','Simulations per second'),T('Tsd./s','k/s'),1,{scale:1e3});
    add('visits',T('Besuche je Zug','Visits per move'),T('Tsd.','k'),1,{scale:1e3});
  }
  const box=el('div');box.className='enginebox';
  box.append(facts([[T('Zeitverluste','Time losses'),total('time')],[T('Ausfälle','Failures'),total('failure')]]),...legend,grid,
    el('p',search?T('Gezeigt ist die erste Engine jedes Laufs („neu“). Simulationen sind aus den Besuchen gerechnet; bei weiterverwendetem Suchbaum ist das etwas zu hoch. Vergleichbar sind nur Läufe in derselben Farbe.',
        'Shown is the first engine of each match ("neu"). Simulations are worked out from the visits; with a reused search tree that is a little too high. Only matches of the same colour compare.')
      :T('Gezeigt ist die erste Engine jedes Laufs („neu“). Simulationen und Besuche erscheinen, sobald ein neueres sigo-match sie mitschreibt.',
        'Shown is the first engine of each match ("neu"). Simulations and visits appear once a newer sigo-match records them.'),'tiny'),
    goTable(rows,colour,search));
  return[box,...goBoth(board)];
}
return{health,go,condName};
})();

return{paged,chooser,choose,pageSize:size,use:l=>{LANG=l},table,chart,closeTips,testLink,queueHref,named,llrBar,figures,pairBars,rating:ratingCard,noRating,health:engine.health,goEngine:engine.go,goBoth,chessBoth,
  machine,filterGames,gameList,goGameList,results:RESULTS,count,goResults};
})();
