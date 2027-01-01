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

// One opponent as a card: Elo with its range, wins, draws and losses, version and own settings of its
// latest match. The page adds the course over several matches below
function oppCard(name,last,{T,locale}){
  const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null){e.textContent=text}return e};
  const asis=e=>(e.setAttribute('translate','no'),e);
  const num=(v,d=0)=>v.toLocaleString(locale,{minimumFractionDigits:d,maximumFractionDigits:d});
  const card=el('div','oppcard'),title=asis(el('h3',null,name)),result=el('p','oppelo '+(last.elo>0?'plus':last.elo<0?'minus':''));
  result.append(el('b',null,last.elo==null?num(last.score,1)+' %':(last.elo>0?'+':'')+num(last.elo||0)+' Elo'),el('span',null,last.error==null?'':'± '+num(last.error)));
  const counts=el('dl','wdl');
  for(const [label,value] of [[T('Siege','Wins'),last.wins],[T('Remis','Draws'),last.draws],[T('Niederl.','Losses'),last.losses]]){const cell=el('div');cell.append(el('dt',null,label),el('dd',null,String(value)));counts.append(cell)}
  const [version,note]=ownSettings(last.version??last.title,T);
  card.append(title,result,counts,asis(el('p','oppversion',version)));
  if(note)card.append(el('p','oppnote',note));
  return card;
}

// list: matches, oldest first; the table shows the newest first
function oppTable(list,{T,locale}){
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
  for(const o of [...list].reverse()){
    const name=el('span'),version=el('span'),elo=el('span'),[base,note]=ownSettings(o.version,T);
    name.append(asis(el('strong',null,o.opponent)),el('small',null,`${day(o.date)} · ${num(games(o))} ${games(o)===1?T('Partie','game'):T('Partien','games')}`));
    version.append(asis(el('span',null,base||'–')));if(note)version.append(asis(el('span','ot-tag',note)));
    elo.append(el('b','ot-elo '+verdict(o),o.elo==null?'–':signed(o.elo)),el('small',null,o.error==null?'':'± '+num(o.error)));
    const line=el('tr');
    [name,version,result(o),el('span',null,o.score==null?'–':num(o.score,1)+' %'),elo,range(o)].forEach((c,i)=>{
      const cell=el('td',['ot-name','ot-version','ot-result','ot-score r','ot-right r','ot-plot'][i]);cell.dataset.label=heads[i];cell.append(c);line.append(cell)});
    table.append(line);
  }
  wrap.append(table);return wrap;
}
