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
const input=(value,type='text',attrs={})=>{const i=el('input');i.type=type;i.value=value;for(const [k,v] of Object.entries(attrs))i.setAttribute(k,v);return i};
const select=list=>el('select','',...list.map(([value,text])=>{const o=el('option','',text);o.value=value;return o}));

// A stepper: the number field with a button on each side.
const stepper=(i,label)=>{
  const by=(dir)=>{const step=+i.step||1,min=i.min===''?0:+i.min,max=i.max===''?Infinity:+i.max;
    i.value=Math.min(max,Math.max(min,(+i.value||0)+dir*step));i.dispatchEvent(new Event('input',{bubbles:true}))};
  const button=(text,dir,what)=>{const b=el('button','',text);b.type='button';b.setAttribute('aria-label',`${label}: ${what}`);b.onclick=()=>by(dir);return b};
  i.setAttribute('aria-label',label);
  return el('div','fld',el('span','label',label),el('div','step',button('\u2212',-1,T('weniger','less')),i,button('+',1,T('mehr','more'))))};
const boxed=(label,control,unit)=>el('label','fld',el('span','label',label),el('span',control.tagName==='SELECT'?'in pick':'in',control,unit?el('u','',unit):null));
const ICONS={roundrobin:'M12 4a8 8 0 1 1-7.5 5.2M4 4v5h5',gauntlet:'M6 12h12M13 7l5 5-5 5M6 6v12',
  knockout:'M3 5h5v6H3M3 13h5v6H3M8 8h6v8H8M14 12h7',swiss:'M4 6h10M4 12h16M4 18h7M18 4l3 3-3 3'};
const icon=path=>{const ns='http://www.w3.org/2000/svg',s=document.createElementNS(ns,'svg'),p=document.createElementNS(ns,'path');
  s.setAttribute('viewBox','0 0 24 24');s.setAttribute('aria-hidden','true');p.setAttribute('d',path);s.append(p);return s};

// One form for both games (SPEC FORM-7); the switch on top is there if the test computer has Go engines
function build(all,game){
  const isGo=game==='go',o=isGo?all.go:all,d=o.defaults,rulesOf=all.defaults, // the adjudication fields are chess
    chosen=[],own={};
  let kind='roundrobin';
  const name=input('','text',{maxlength:'40',placeholder:'tournament',pattern:'[A-Za-z0-9._\\-]*'});
  const number=(value,attrs)=>input(value,'number',{inputmode:'numeric',...attrs});
  const size=select([['9','9×9'],['13','13×13'],['19','19×19']]),komi=number(String(d.komi??7.5),{step:'0.5',inputmode:'decimal'});
  const RULES={chinese:T('Chinesisch','Chinese'),japanese:T('Japanisch','Japanese'),korean:T('Koreanisch','Korean'),
    aga:'AGA','new-zealand':T('Neuseeländisch','New Zealand'),'tromp-taylor':'Tromp-Taylor'};
  const rules=isGo?select(Object.keys(o.rules??{chinese:7.5}).map(r=>[r,RULES[r]??r])):null;
  // the komi follows the rules unless somebody typed another one
  if(rules){let usual=o.rules?.[rules.value];rules.addEventListener('change',()=>{if(+komi.value===usual)komi.value=o.rules?.[rules.value];usual=o.rules?.[rules.value]})}
  const rounds=number('3',{min:'1'}),games=number('2',{min:'2',max:'1000',step:'2'}),tc=input(d.tc),concurrency=number(d.concurrency,{min:'1'}),
    threads=number(d.threads,{min:'1'}),hash=number(d.hash,{min:'1'});
  const openings=select([['',T('Standard-Eröffnungen','Standard openings')],...o.books.map(b=>[b,b])]),depth=number('16',{min:'1',max:'200'});
  const toggle=(text,on)=>{const i=input('','checkbox');i.className='sw';i.checked=on;i.setAttribute('aria-label',text);return i};
  const inline=(value,min,label)=>{const i=number(value,{min:String(min),'aria-label':label});i.className='inline';return i};
  const resign=toggle(T('Aufgabe','Resign'),true),resignMoves=inline(rulesOf.resign[0],1,T('Aufgabe: Züge','Resign: moves')),resignScore=inline(rulesOf.resign[1],1,T('Aufgabe: Centipawn','Resign: centipawns'));
  const draw=toggle(T('Remis','Draw'),true),drawFrom=inline(rulesOf.draw[0],0,T('Remis: ab Zug','Draw: from move')),drawMoves=inline(rulesOf.draw[1],1,T('Remis: Züge','Draw: moves')),drawScore=inline(rulesOf.draw[2],0,T('Remis: Centipawn','Draw: centipawns'));
  const tb=toggle('Syzygy',false);
  const rule=(box,title,...text)=>el('div','rule',box,el('div','',el('b','',title),el('p','',...text)));

  const gamesLabel=T('Partien je Paarung','Games per pairing');
  const gamesField=stepper(games,gamesLabel),roundsField=stepper(rounds,T('Runden','Rounds')),
    depthField=boxed(T('Buchtiefe','Book depth'),depth,T('Halbzüge','plies'));
  const openingsField=boxed(T('Eröffnungen','Openings'),openings);openingsField.classList.add('wide');
  const summary=el('div','sum'),message=el('p','message');
  message.setAttribute('role','status');summary.setAttribute('aria-live','polite');

  const settingsOf=engine=>{
    if(own[engine])return own[engine].box;
    if(isGo){ // the engine's own settings belong into its start script; only the clock is set here
      const f={tc:input('')};
      const box=el('details','',el('summary','',asis(el('span','',engine)),el('span','first','')),el('div','row',boxed(T('Bedenkzeit','Time control'),f.tc)));
      own[engine]={box,f};return box}
    const f={threads:number('',{min:'1'}),hash:number('',{min:'1'}),tc:input(''),nodes:number('',{min:'1'}),depth:number('',{min:'1'}),
      book:select([['',T('keins','none')],...o.books.map(b=>[b,b])])};
    const box=el('details','',el('summary','',asis(el('span','',engine)),el('span','first','')),el('div','row',boxed('Threads',f.threads),boxed('Hash',f.hash,'MB'),
      boxed(T('Bedenkzeit','Time control'),f.tc),boxed(T('Knoten je Zug','Nodes per move'),f.nodes),boxed(T('Suchtiefe','Depth'),f.depth),o.books.length?boxed(T('Eigenes Buch','Own book'),f.book):null));
    own[engine]={box,f};return box};

  const settings=el('div','owns');settings.hidden=true;settings.id='newowns';
  const more=el('button','more',T('Einstellungen je Engine','Settings per engine'));
  more.type='button';more.setAttribute('aria-controls','newowns');more.setAttribute('aria-expanded','false');
  more.onclick=()=>{settings.hidden=!settings.hidden;more.setAttribute('aria-expanded',String(!settings.hidden))};

  const engineList=el('div','engs'),chips=o.engines.map(engine=>{
    const mark=el('i','','+'),first=el('em','',T('geprüft','under test')),b=el('button','eng',mark,asis(el('span','',engine)),first);
    b.type='button';
    b.onclick=()=>{const i=chosen.indexOf(engine);if(i<0)chosen.push(engine);else chosen.splice(i,1);update()};
    engineList.append(b);return {engine,b,mark,first}});

  const tiles=[['roundrobin',T('Rundenturnier','Round robin'),T('jeder gegen jeden','everyone plays everyone')],['gauntlet','Gauntlet',T('eine gegen alle','one against all')],
    ['knockout',T('K.-o.','Knockout'),T('wer verliert, ist raus','the loser is out')],['swiss',T('Schweizer System','Swiss system'),T('gleiche Punkte treffen sich','equal scores meet')]]
    .map(([value,title,text])=>{const b=el('button','kind',icon(ICONS[value]),el('b','',title),el('small','',text));b.type='button';
      b.onclick=()=>{kind=value;const one=value==='swiss'&&!isGo;games.value=value==='knockout'?4:2;games.step=one?1:2;games.min=one?1:2;update()};
      return {value,b}});

  const figure=(value,text)=>el('div','',el('b','',value),el('span','',text));
  const update=()=>{
    const n=chosen.length,k=kind,g=+games.value||0;
    tiles.forEach(t=>t.b.setAttribute('aria-pressed',String(t.value===k)));
    roundsField.hidden=k!=='swiss';depthField.hidden=!openings.value;rounds.max=Math.max(1,n-1);
    const label=k==='knockout'?T('Partien je Match','Games per match'):gamesLabel;
    gamesField.firstChild.textContent=label;games.setAttribute('aria-label',label);
    chips.forEach(c=>{const i=chosen.indexOf(c.engine);c.b.setAttribute('aria-pressed',String(i>=0));c.mark.textContent=i<0?'+':String(i+1);c.first.hidden=i!==0});
    more.hidden=!n;if(!n){settings.hidden=true;more.setAttribute('aria-expanded','false')}
    settings.replaceChildren(...chosen.map((e,i)=>{const box=settingsOf(e);box.querySelector('.first').textContent=i?'':T(' – geprüfte Engine',' – engine under test');return box}));
    if(n<3){summary.replaceChildren(el('p','',T('3 bis 64 Engines wählen.','Choose 3 to 64 engines.')));return}
    let r=0,total=0;
    if(k==='swiss'){r=Math.min(+rounds.value||0,n-1);total=r*Math.floor(n/2)*g}
    else if(k==='knockout'){r=Math.ceil(Math.log2(n));total=(n-1)*g}
    else if(k==='gauntlet')total=(n-1)*g;
    else total=n*(n-1)/2*g;
    summary.replaceChildren(figure(n,'Engines'),...(r?[figure(r,r===1?T('Runde','Round'):T('Runden','Rounds'))]:[]),
      figure(total,k==='knockout'?T('Partien, ohne Stechen','Games without tie-breaks'):T('Partien','Games')));
  };
  for(const c of [rounds,games,openings])c.addEventListener('input',update);

  const send=async start=>{
    const value=c=>c.value.trim();
    const data={start,game,name:value(name),kind,rounds:value(rounds),games:value(games),tc:value(tc),concurrency:value(concurrency),
      openings:openings.value,depth:value(depth),
      ...isGo?{size:value(size),komi:value(komi),rules:rules.value}:{threads:value(threads),hash:value(hash),resign:resign.checked?[value(resignMoves),value(resignScore)]:null,
        draw:draw.checked?[value(drawFrom),value(drawMoves),value(drawScore)]:null,tb:tb.checked},
      engines:chosen.map(e=>({name:e,...Object.fromEntries(Object.entries(own[e].f).map(([k,c])=>[k,value(c)]).filter(([,v])=>v))}))};
    buttons.forEach(b=>b.disabled=true);message.textContent=T('Wird vorbereitet … Das kann eine Weile dauern.','Preparing … this can take a while.');
    try{
      const r=await fetch('api/newtournament',{method:'POST',headers:{'Content-Type':'application/json',...auth()},body:JSON.stringify(data)});
      if(!r.ok){message.textContent=r.status===401?T('Das Token stimmt nicht.','The token is wrong.'):T('Fehlgeschlagen.','Failed.');return}
      const out=await r.json();
      if(!out.done){message.textContent=out.message[LANG];return}
      message.textContent=(start?T('Das Turnier läuft.','The tournament is running.'):T('Das Turnier steht in der Warteschlange unter „Tests“.','The tournament is waiting in the queue under "Tests".'))
        +(out.unscaled?' '+T('Der Rechner ist beschäftigt, die Bedenkzeit wird nicht an sein Tempo angepasst.','The computer is busy, so the time control is not scaled to its speed.'):'');
      if(start){
        // the page shows one game at a time; go to the one of the new tournament
        let stored='chess';try{stored=localStorage.getItem('game')==='go'?'go':'chess';localStorage.setItem('game',game)}catch(e){}
        location.hash=encodeURIComponent(out.run);if(stored!==game)location.reload();
      }
    }catch(e){message.textContent=T('Keine Verbindung zum Testrechner.','No connection to the test computer.')}
    finally{buttons.forEach(b=>b.disabled=false)}
  };
  const buttons=[[T('In die Warteschlange','Add to the queue'),false,'btn queueit'],[T('Jetzt starten','Start now'),true,'btn go']].map(([text,start,cls])=>{const b=el('button',cls,text);b.type='button';b.onclick=()=>send(start);return b});

  const section=(n,title,...content)=>el('section','sec',el('h3','',el('i','',n),title),el('div','',...content));
  const games_=all.go?el('div','gamesel formgame',...[['chess',T('Schach','Chess')],['go','Go']].map(([id,text])=>{
    const b=el('button','',text);b.type='button';b.setAttribute('aria-pressed',String(id===game));b.onclick=()=>{if(id!==game){build(all,id);$('new').firstChild.open=true}};return b})):null;
  const time=boxed(T('Bedenkzeit','Time control'),tc,isGo?null:T('Sek.','sec'));
  const card=el('details','card newform',
    el('summary','',el('div','',el('h2','',T('Neues Turnier','New tournament')),el('p','',T('Art wählen, Engines antippen, starten.','Choose the kind, tap the engines, start.')))),
    el('div','namerow',games_,boxed('Name',name)),
    section(1,T('Turnierart','Kind'),el('div','kinds',...tiles.map(t=>t.b))),
    section(2,'Engines',...(o.engines.length?[engineList,el('div','hint',el('span','',T('Die Zahl ist die Reihenfolge. Nummer 1 ist die geprüfte Engine.','The number is the order. Number 1 is the engine under test.')),more),settings]
      :[el('p','dim',T('Keine Engines gefunden. Ausführbare Programme in den Ordner engines/chess/ des Testordners legen (Go: engines/go/).','No engines found. Put executable programs into the folder engines/chess/ of the test folder (Go: engines/go/).'))])),
    section(3,T('Partien','Games'),el('div','row',roundsField,gamesField,isGo?boxed(T('Brett','Board'),size):null,isGo?boxed('Komi',komi):null,time,openingsField,depthField,
      stepper(concurrency,T('Gleichzeitig','At the same time')),isGo?null:stepper(threads,'Threads'),isGo?null:boxed('Hash',hash,'MB')),
      isGo?el('p','dim',T('Bedenkzeit: st=Sekunden je Zug, Grundzeit+Zugabe, Grundzeit,Periode,Steine oder byoyomi:G,P,N.','Time control: st=seconds per move, main+increment, main,period,stones or byoyomi:G,P,N.')):null),
    isGo?section(4,T('Regeln','Rules'),el('div','row',boxed(T('Wertung','Scoring'),rules)),
      el('p','dim',T('Gezählt wird nach zweimal Passen, Aufgabe entscheidet die Engine. GTP überträgt die Regeln nicht: Ein Startskript liest sie aus der Variablen BENCHLAB_GO_RULES.','The game is counted after two passes, resigning is up to the engine. GTP does not pass the rules on: a start script reads them from the variable BENCHLAB_GO_RULES.')),
      o.ready?null:el('p','message',T('sigo-match wurde nicht gefunden: [paths] sigo_match in benchlab.ini eintragen.','sigo-match was not found: set [paths] sigo_match in benchlab.ini.')))
    :section(4,T('Abbruchregeln','Adjudication'),el('div','rules',
      rule(resign,T('Aufgabe','Resign'),T('nach ','after '),resignMoves,T(' Zügen ab ',' moves of at least '),resignScore,T(' Centipawn',' centipawns')),
      rule(draw,T('Remis','Draw'),T('ab Zug ','from move '),drawFrom,T(', wenn ',', when '),drawMoves,T(' Züge lang höchstens ',' moves stay within '),drawScore,T(' Centipawn',' centipawns')),
      o.tablebases?rule(tb,'Syzygy',T('Endspieltabellen entscheiden','endgame tables decide')):null)),
    el('div','foot',summary,el('div','buttons',...buttons),message));
  card.dataset.game=game;
  $('new').replaceChildren(card);update();
}

// A device without the token gets the way to pair it instead of the form.
function unpaired(){
  $('new').replaceChildren(el('section','card unpaired',el('h2','',T('Neues Turnier','New tournament')),
    el('p','',T('Dieses Gerät ist noch nicht gekoppelt. Auf dem Testrechner oder auf einem gekoppelten Gerät unter „Tests“ bei der Warteschlange „Gerät koppeln“ wählen und den Code mit diesem Gerät scannen.',
      'This device is not paired yet. On the test computer or on a paired device choose "Pair a device" at the queue under "Tests" and scan the code with this device.')),
    el('p','dim',T('Die Kopplung gilt nur für die Adresse, unter der die Seite dann geöffnet wird.','The pairing holds only for the address the page is then opened with.'))));
}

async function load(){
  try{
    const r=await fetch('api/newtournament',{cache:'no-store',headers:auth()});
    if(r.ok){const all=await r.json();let stored='';try{stored=localStorage.getItem('game')}catch(e){}
      build(all,all.go&&(stored==='go'||!all.engines.length)?'go':'chess')}else if(r.status===401)unpaired();
  }catch(e){}
}
load();
})();
