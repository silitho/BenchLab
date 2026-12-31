'use strict';
(()=>{
// The form "New tournament" (SPEC FORM). It is there only if the server takes it: with --allow-control,
// and for a browser on the test computer or with the token.
const $=i=>document.getElementById(i);
const pick=v=>v==='de'||v==='en'?v:null;
let stored=null;try{stored=localStorage.getItem('lang')}catch(e){}
const LANG=pick(new URLSearchParams(location.search).get('lang'))??pick(stored)??pick(document.documentElement.dataset.default)??(navigator.language.toLowerCase().startsWith('de')?'de':'en');
const T=(de,en)=>LANG==='de'?de:en;
let token='';try{token=localStorage.getItem('benchlab-token')??''}catch(e){}
const auth=()=>token?{'X-BenchLab-Token':token}:{};
const el=(tag,cls,...kids)=>{const e=document.createElement(tag);if(cls)e.className=cls;e.append(...kids.filter(k=>k!=null&&k!==false).map(k=>k instanceof Node?k:String(k)));return e};
const asis=e=>(e.setAttribute('translate','no'),e);
const field=(text,control,id)=>{if(id)control.id=id;return el('label','',el('span','label',text),control)};
const input=(value,type='text',attrs={})=>{const i=el('input');i.type=type;i.value=value;for(const [k,v] of Object.entries(attrs))i.setAttribute(k,v);return i};
const select=list=>el('select','',...list.map(([value,text])=>{const o=el('option','',text);o.value=value;return o}));
const check=(text,on)=>{const i=el('input');i.type='checkbox';i.checked=on;return [el('label','check',i,el('span','',text)),i]};

function build(o){
  const d=o.defaults,chosen=[],own={};
  const name=input('','text',{maxlength:'40',placeholder:'tournament',pattern:'[A-Za-z0-9._\\-]*'});
  const kind=select([['roundrobin',T('Rundenturnier','Round robin')],['gauntlet','Gauntlet'],['knockout',T('K.-o.','Knockout')],['swiss',T('Schweizer System','Swiss system')]]);
  const rounds=input('3','number',{min:'1'}),games=input('2','number',{min:'1',max:'1000'}),tc=input(d.tc),concurrency=input(d.concurrency,'number',{min:'1'}),
    threads=input(d.threads,'number',{min:'1'}),hash=input(d.hash,'number',{min:'1'});
  const openings=select([['',T('Standard-Eröffnungen','Standard openings')],...o.books.map(b=>[b,b])]),depth=input('16','number',{min:'1',max:'200'});
  const [resignBox,resign]=check(T('Aufgabe','Resign'),true),resignMoves=input(d.resign[0],'number',{min:'1'}),resignScore=input(d.resign[1],'number',{min:'1'});
  const [drawBox,draw]=check(T('Remis','Draw'),true),drawFrom=input(d.draw[0],'number',{min:'0'}),drawMoves=input(d.draw[1],'number',{min:'1'}),drawScore=input(d.draw[2],'number',{min:'0'});
  const [tbBox,tb]=check('Syzygy',false);
  const roundsField=field(T('Runden','Rounds'),rounds),depthField=field(T('Buchtiefe (Halbzüge)','Book depth (half moves)'),depth),gamesField=field('',games);
  const engineList=el('div','engines'),settings=el('div','owns'),summary=el('p','summary'),message=el('p','message');
  message.setAttribute('role','status');

  const settingsOf=engine=>{
    if(own[engine])return own[engine].box;
    const f={threads:input('','number',{min:'1'}),hash:input('','number',{min:'1'}),tc:input(''),nodes:input('','number',{min:'1'}),depth:input('','number',{min:'1'}),
      book:select([['',T('keins','none')],...o.books.map(b=>[b,b])])};
    const box=el('details','',el('summary','',asis(el('span','',engine)),el('b','first','')),el('div','filters',field('Threads',f.threads),field('Hash (MB)',f.hash),
      field(T('Bedenkzeit','Time control'),f.tc),field(T('Knoten je Zug','Nodes per move'),f.nodes),field(T('Suchtiefe','Depth'),f.depth),o.books.length?field(T('Eigenes Buch','Own book'),f.book):null));
    own[engine]={box,f};return box};
  const update=()=>{
    const n=chosen.length,k=kind.value,g=+games.value||0;
    roundsField.hidden=k!=='swiss';depthField.hidden=!openings.value;rounds.max=Math.max(1,n-1);
    gamesField.firstChild.textContent=k==='swiss'?T('Partien je Paarung','Games per pairing'):k==='knockout'?T('Partien je Match','Games per match'):T('Partien je Paarung','Games per pairing');
    settings.replaceChildren(...chosen.map((e,i)=>{const box=settingsOf(e);box.querySelector('.first').textContent=i?'':T(' – geprüfte Engine',' – engine under test');return box}));
    let text=T('3 bis 64 Engines wählen; die erste ist die geprüfte.','Choose 3 to 64 engines; the first one is the engine under test.');
    if(n>=3){
      let r=0,total=0;
      if(k==='swiss'){r=Math.min(+rounds.value||0,n-1);total=r*Math.floor(n/2)*g}
      else if(k==='knockout'){r=Math.ceil(Math.log2(n));total=(n-1)*g}
      else if(k==='gauntlet'){r=1;total=(n-1)*g}
      else{r=1;total=n*(n-1)/2*g}
      text=(k==='swiss'||k==='knockout'?T(`${r} Runden, `,`${r} rounds, `):'')+T(`${total} Partien`,`${total} games`)+(k==='knockout'?T(' (ohne Stechpartien)',' (without tie-breaks)'):'')+` · ${n} Engines`;
    }
    summary.textContent=text;
  };
  o.engines.forEach(engine=>{
    const [box,i]=check('',false);asis(box.lastChild).textContent=engine;
    i.onchange=()=>{if(i.checked)chosen.push(engine);else chosen.splice(chosen.indexOf(engine),1);update()};engineList.append(box)});
  kind.onchange=()=>{games.value=kind.value==='knockout'?4:2;update()};
  for(const c of [rounds,games,openings])c.oninput=update;

  const send=async start=>{
    const value=c=>c.value.trim();
    const data={start,name:value(name),kind:kind.value,rounds:value(rounds),games:value(games),tc:value(tc),concurrency:value(concurrency),threads:value(threads),hash:value(hash),
      openings:openings.value,depth:value(depth),resign:resign.checked?[value(resignMoves),value(resignScore)]:null,
      draw:draw.checked?[value(drawFrom),value(drawMoves),value(drawScore)]:null,tb:tb.checked,
      engines:chosen.map(e=>({name:e,...Object.fromEntries(Object.entries(own[e].f).map(([k,c])=>[k,value(c)]).filter(([,v])=>v))}))};
    buttons.forEach(b=>b.disabled=true);message.textContent=T('Wird vorbereitet … Das kann eine Weile dauern.','Preparing … this can take a while.');
    try{
      const r=await fetch('api/newtournament',{method:'POST',headers:{'Content-Type':'application/json',...auth()},body:JSON.stringify(data)});
      if(!r.ok){message.textContent=r.status===401?T('Das Token stimmt nicht.','The token is wrong.'):T('Fehlgeschlagen.','Failed.');return}
      const out=await r.json();
      if(!out.done){message.textContent=out.message[LANG];return}
      message.textContent=(start?T('Das Turnier läuft.','The tournament is running.'):T('Das Turnier steht in der Warteschlange unter „Tests“.','The tournament is waiting in the queue under "Tests".'))
        +(out.unscaled?' '+T('Der Rechner ist beschäftigt, die Bedenkzeit wird nicht an sein Tempo angepasst.','The computer is busy, so the time control is not scaled to its speed.'):'');
      if(start)location.hash=encodeURIComponent(out.run);
    }catch(e){message.textContent=T('Keine Verbindung zum Testrechner.','No connection to the test computer.')}
    finally{buttons.forEach(b=>b.disabled=false)}
  };
  const buttons=[[T('Jetzt starten','Start now'),true,'btn go'],[T('In die Warteschlange','Add to the queue'),false,'btn']].map(([text,start,cls])=>{const b=el('button',cls,text);b.type='button';b.onclick=()=>send(start);return b});

  const card=el('details','card newform',el('summary','',el('h2','',T('Neues Turnier','New tournament'))),
    el('div','filters',field('Name',name),field(T('Art','Kind'),kind),roundsField,gamesField,field(T('Bedenkzeit','Time control'),tc)),
    el('h3','','Engines'),o.engines.length?engineList:el('p','dim',T('Keine Engines gefunden. Ausführbare Programme in den Ordner engines/ des Testordners legen.','No engines found. Put executable programs into the folder engines/ of the test folder.')),
    settings,
    el('h3','',T('Partien','Games')),el('div','filters',field(T('Eröffnungen','Openings'),openings),depthField,field(T('Partien gleichzeitig','Games at the same time'),concurrency),field('Threads',threads),field('Hash (MB)',hash)),
    el('h3','',T('Abbruchregeln','Adjudication')),
    el('div','filters',resignBox,field(T('Züge','Moves'),resignMoves),field(T('ab Centipawn','Centipawns'),resignScore)),
    el('div','filters',drawBox,field(T('ab Zug','From move'),drawFrom),field(T('Züge','Moves'),drawMoves),field(T('bis Centipawn','Within centipawns'),drawScore)),
    o.tablebases?el('div','filters',tbBox):null,
    summary,el('div','buttons',...buttons),message);
  $('new').replaceChildren(card);update();
}

async function load(){
  try{
    const r=await fetch('api/newtournament',{cache:'no-store',headers:auth()});
    if(r.ok)build(await r.json());
  }catch(e){}
}
load();
})();
