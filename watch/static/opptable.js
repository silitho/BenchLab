'use strict';
// The results against other engines as one table, on the spectator page and on the dashboard (ME-1057)

// The version may carry the engine's own settings ("Name 1.2 UCI_LimitStrength=true UCI_Elo=1200"):
// [name, settings in words]
function ownSettings(text,T){
  const words=String(text??'').split(/\s+/),set=words.filter(x=>/^[^=]+=/.test(x)),base=words.filter(x=>!set.includes(x)).join(' ');
  const options=Object.fromEntries(set.map(x=>[x.slice(0,x.indexOf('=')),x.slice(x.indexOf('=')+1)]));
  const limited=options.UCI_LimitStrength==='true'&&options.UCI_Elo;
  if(limited){delete options.UCI_LimitStrength;delete options.UCI_Elo}
  const rest=Object.entries(options).map(([name,value])=>`${name} ${value}`).join(', ');
  return[base,[limited?T(`selbst auf UCI_Elo ${limited} begrenzt`,`limited itself to UCI_Elo ${limited}`):'',rest].filter(x=>x).join(' · ')];
}

// One opponent as a card (ME-1061): the latest match large, the change against the one before, and a line
// per match with its Elo and range on one scale. rows: the matches against it, oldest first; link: the page of a test
function oppCard(name,rows,{T,locale,link}){
  const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null){e.textContent=text}return e};
  const asis=e=>(e.setAttribute('translate','no'),e);
  const num=(v,d=0)=>v.toLocaleString(locale,{minimumFractionDigits:d,maximumFractionDigits:d});
  const signed=v=>{const r=Math.round(v);return(r>0?'+':r<0?'−':'')+num(Math.abs(r))};
  const day=t=>new Date(t*1000).toLocaleDateString(locale,{day:'2-digit',month:'2-digit'});
  // clearly stronger, clearly weaker, or level within the range of error
  const verdict=o=>o.elo==null||o.error==null?'even':o.elo-o.error>0?'plus':o.elo+o.error<0?'minus':'even';
  const version=o=>ownSettings(o.version??o.title,T)[0];
  // "Name 0.3.81" is 0.3.81 in the narrow places
  const short=o=>version(o).match(/\S*\d+\.\d+\S*$/)?.[0]??version(o);
  const last=rows[rows.length-1];
  // Only a match with the same settings of the own engine can be compared with (ME-1062)
  const settings=o=>ownSettings(o.version??o.title,T)[1],before=rows.slice(0,-1).reverse().find(o=>settings(o)===settings(last));
  const card=el('div','oppcard'),result=el('p','oppelo '+verdict(last));
  if(last.elo==null)result.append(el('b',null,num(last.score,1)+' %'));
  else result.append(el('b',null,signed(last.elo)),el('i',null,'Elo'),el('span',null,last.error==null?'':'± '+num(last.error)));
  card.append(asis(el('h3',null,name)),result);
  if(rows.length<2)card.append(el('span','opppill',T('erste Messung','first measurement')));
  else if(!before)card.append(el('span','opppill',T('neue Einstellungen','new settings')));
  else if(last.elo!=null&&before.elo!=null){
    const change=Math.round(last.elo)-Math.round(before.elo),since=short(before)&&short(before)!==short(last)?short(before):before===rows[rows.length-2]?T('dem letzten Test','the last test'):T('dem letzten gleichen Test','the last like test');
    card.append(el('span','opppill '+(change>0?'plus':change<0?'minus':''),`${change>0?'▲ ':change<0?'▼ ':'± '}${num(Math.abs(change))} ${T('seit','since')} ${since}`));
  }
  const bar=el('div','oppbar'),nums=el('p','oppnums');
  for(const [cls,n,letter] of [['w',last.wins,T('S','W')],['d',last.draws,T('R','D')],['l',last.losses,T('N','L')]]){
    const part=el('i',cls);part.style.flex=n+' 0 0';part.hidden=!n;bar.append(part);
    nums.append(el('b',cls,num(n)),' '+letter+' · ');
  }
  nums.append(asis(el('span',null,version(last))));card.append(bar,nums);
  // the engine's own settings, short; that the limit is off and the book is off need no long words
  const note=ownSettings(last.version??last.title,T)[1].split(/, | · /).filter(x=>x&&x!=='UCI_LimitStrength false')
    .map(x=>x==='OwnBook false'?T('ohne Buch','no book'):x).join(' · ');
  if(note)card.append(asis(el('p','oppnote',note)));
  // one scale per card, the same to both sides of zero
  const reach=Math.max(0,...rows.filter(o=>o.elo!=null).map(o=>Math.abs(o.elo)+(o.error??0)));
  const step=reach>200?100:50,end=Math.max(step,Math.ceil(reach/step)*step),at=v=>(v+end)/(2*end)*100;
  card.append(el('h4',null,T('Verlauf je Test','Course per test')));
  for(const o of [...rows].reverse()){
    const href=link?.(o),line=el(href?'a':'div','opprow '+verdict(o)),label=el('span'),axis=el('span','oppaxis'),zero=el('i','zero');
    if(href)line.href=href;
    line.title=`${o.title??version(o)} · ${day(o.date)} · ${num(o.wins+o.draws+o.losses)} ${T('Partien','games')}${o.error==null?'':' · ± '+num(o.error)}`;
    label.append(asis(el('b',null,short(o)||'–')),el('small',null,day(o.date)));
    zero.style.left=at(0)+'%';axis.append(zero);
    if(o.elo!=null){
      const range=el('i','range'),dot=el('i','dot'),from=o.elo-(o.error??0);
      range.style.left=at(from)+'%';range.style.width=at(o.elo+(o.error??0))-at(from)+'%';dot.style.left=at(o.elo)+'%';axis.append(range,dot);
    }
    line.append(label,axis,el('b','val',o.elo==null?'–':signed(o.elo)));card.append(line);
  }
  const foot=el('div','opprow scale'),axis=el('span','oppaxis');
  for(const v of [-end,0,end]){const mark=el('span',null,signed(v));mark.style.left=at(v)+'%';axis.append(mark)}
  foot.append(el('span'),axis,el('span'));card.append(foot);
  return card;
}

// list: matches, oldest first. Without order the table goes purely by date, newest first; with the names in the order of the
// cards it keeps the matches against one opponent together, newest first (WATCH-53)
function oppTable(list,{T,locale,order}){
  const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null){e.textContent=text}return e};
  // names and settings stay as they are when the browser translates the page
  const asis=e=>(e.setAttribute('translate','no'),e);
  const num=(v,d=0)=>v.toLocaleString(locale,{minimumFractionDigits:d,maximumFractionDigits:d});
  const signed=v=>(v>0?'+':v<0?'−':'')+num(Math.abs(v));
  const day=t=>new Date(t*1000).toLocaleDateString(locale,{day:'2-digit',month:'2-digit'});
  // clearly stronger, clearly weaker, or level within the range of error
  const verdict=o=>o.elo==null||o.error==null?'even':o.elo-o.error>0?'plus':o.elo+o.error<0?'minus':'even';
  // one scale for all rows, at least from −100 to +100, in whole hundreds
  const ends=list.filter(o=>o.elo!=null).flatMap(o=>[o.elo-(o.error??0),o.elo+(o.error??0)]);
  const low=Math.floor(Math.min(-100,...ends)/100)*100,high=Math.ceil(Math.max(100,...ends)/100)*100;
  const at=v=>(Math.max(low,Math.min(high,v))-low)/(high-low)*100;
  const games=o=>o.wins+o.draws+o.losses;
  const result=o=>{
    const box=el('span'),bar=el('span','ot-wdl'),words=el('span','ot-nums');
    const parts=[['w',o.wins,T('S','W')],['d',o.draws,T('R','D')],['l',o.losses,T('N','L')]];
    for(const [cls,n,letter] of parts){const part=el('i',cls);part.style.flex=n+' 0 0';part.hidden=!n;bar.append(part);
      const word=el('span',cls);word.append(el('b',null,num(n)),' '+letter);words.append(word)}
    box.append(bar,words);return box;
  };
  const range=o=>{
    const axis=el('span','ot-axis '+verdict(o)),zero=el('i','zero');zero.style.left=at(0)+'%';axis.append(zero);
    if(o.elo==null)return axis;
    const span=el('i','range'),dot=el('i','dot');
    span.style.left=at(o.elo-(o.error??0))+'%';span.style.width=at(o.elo+(o.error??0))-at(o.elo-(o.error??0))+'%';
    dot.style.left=at(o.elo)+'%';axis.append(span,dot);return axis;
  };
  const heads=T(['Gegner','Version','Siege · Remis · Niederlagen','Punkte','Elo','Elo mit 95-%-Bereich'],['Opponent','Version','Wins · draws · losses','Score','Elo','Elo with 95 % range']);
  const wrap=el('div','scroll ot'),table=el('table'),head=el('tr');
  heads.forEach((h,i)=>head.append(el('th',i===3||i===4?'r':null,h)));
  head.lastChild.append(el('span','ot-scale',`${signed(low)} · 0 · ${signed(high)}`));
  table.append(head);
  const rows=order?order.flatMap(n=>list.filter(o=>o.opponent===n).reverse()):[...list].sort((a,b)=>b.date-a.date);
  const make=o=>{
    const name=el('span'),version=el('span'),elo=el('span'),[base,note]=ownSettings(o.version,T);
    name.append(asis(el('strong',null,o.opponent)),el('small',null,`${day(o.date)} · ${num(games(o))} ${games(o)===1?T('Partie','game'):T('Partien','games')}`));
    version.append(asis(el('span',null,base||'–')));if(note)version.append(asis(el('span','ot-tag',note)));
    elo.append(el('b','ot-elo '+verdict(o),o.elo==null?'–':signed(o.elo)),el('small',null,o.error==null?'':'± '+num(o.error)));
    const line=el('tr');
    [name,version,result(o),el('span',null,o.score==null?'–':num(o.score,1)+' %'),elo,range(o)].forEach((c,i)=>{
      const cell=el('td',['ot-name','ot-version','ot-result','ot-score r','ot-right r','ot-plot'][i]);cell.dataset.label=heads[i];cell.append(c);line.append(cell)});
    return line;
  };
  wrap.append(table);
  // opptable.js also runs without parts.js (its tests)
  if(typeof Parts==='undefined'){table.append(...rows.map(make));return wrap}
  const nav=Parts.paged(table,'opponents '+(order?order.join('|'):'by date'),rows,make,[head]);
  if(!nav)return wrap;
  const both=el('div','paging');both.append(wrap,nav);return both;
}
