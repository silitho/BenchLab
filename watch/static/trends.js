'use strict';
// View "Results": every match with its Elo, the engine's openings and the bot's score (ME-824 to ME-826).
(()=>{
const $=i=>document.getElementById(i);
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const LANG=document.documentElement.lang,T=(de,en)=>LANG==='de'?de:en,LOCALE=T('de-DE','en-GB');
const num=(v,d=0)=>v.toLocaleString(LOCALE,{minimumFractionDigits:d,maximumFractionDigits:d});
const signed=v=>(v>0?'+':'')+num(v,1);
const day=t=>new Date(t*1000).toLocaleDateString(LOCALE,{day:'2-digit',month:'2-digit'});
const table=(head,rows)=>{
  const wrap=el('div',null,'scroll'),t=el('table',null,head.length>4?'stack':''),h=el('tr');
  h.append(...head.map(x=>el('th',x)));t.append(h);
  for(const row of rows){const tr=el('tr');for(const [i,c] of row.entries()){const td=el('td');td.append(c??'–');td.dataset.label=head[i];if(['Test','Eröffnung','Opening'].includes(head[i]))td.className='wide';tr.append(td)}t.append(tr)}
  wrap.append(t);return wrap;
};
const svg=(tag,attrs,text)=>{const e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const k in attrs)e.setAttribute(k,attrs[k]);if(text!=null)e.textContent=text;return e};
// One line per match: its number, the 95 % range and the Elo; the table below names them
function forest(rows,zero){
  const values=rows.flatMap(r=>[r.elo-r.error,r.elo+r.error]).concat(zero?[0]:[]),lo=Math.min(...values)-5,hi=Math.max(...values)+5;
  const W=600,L=30,R=8,x=v=>L+(v-lo)/(hi-lo)*(W-L-R),H=rows.length*18+22;
  const s=svg('svg',{viewBox:`0 0 ${W} ${H}`,class:'forest',role:'img','aria-label':T('Elo je Messung mit 95-%-Bereich','Elo per measurement with 95 % range')});
  if(zero){s.append(svg('line',{x1:x(0),x2:x(0),y1:0,y2:H-20,class:'axis'}),svg('text',{x:x(0),y:H-5,'text-anchor':'middle'},'0'))}
  s.append(svg('text',{x:L,y:H-5},num(lo)),svg('text',{x:W-R,y:H-5,'text-anchor':'end'},num(hi)));
  rows.forEach((r,i)=>{
    const y=i*18+10,g=svg('g',{class:r.verdict??''});
    g.append(svg('text',{x:0,y:y+4},String(i+1)),svg('line',{x1:x(r.elo-r.error),x2:x(r.elo+r.error),y1:y,y2:y}),svg('circle',{cx:x(r.elo),cy:y,r:4}));
    s.append(g);
  });
  return s;
}
const name=r=>r.title??r.id.split('/').pop();
function measures(d){
  const verdict={accepted:T('angenommen','accepted'),rejected:T('abgelehnt','rejected')};
  const parts=[];
  if(d.changes.length)parts.push(el('h3',T('Änderungen: neue gegen alte Version','Changes: new against old version')),
    el('p',T('Jede Zeile ist ein Match, auch die verworfenen. Die Messungen haben verschiedene Ausgangsstände, sie lassen sich nicht addieren. Grün: angenommen, rot: abgelehnt.',
             'Each line is one match, rejected ones too. The matches start from different versions, so they do not add up. Green: accepted, red: rejected.'),'tiny'),
    forest(d.changes,true),
    table(['#',T('Datum','Date'),'Test',T('Version','Version'),'Elo (95 %)',T('Partien','Games'),T('Ausgang','Verdict')],
      d.changes.map((r,i)=>[i+1,day(r.date),name(r)+(r.sides?` (${r.sides.join(T(' gegen ',' against '))})`:''),r.version,`${signed(r.elo)} ± ${num(r.error,1)}`,num(r.games),verdict[r.verdict]??null])));
  if(d.strength.length)parts.push(el('h3',T('Spielstärke gegen Engines mit bekannter Wertung','Strength against engines of known rating')),
    forest(d.strength,false),
    table(['#',T('Datum','Date'),'Test',T('Version','Version'),'Elo (95 %)',T('Partien','Games')],
      d.strength.map((r,i)=>[i+1,day(r.date),name(r),r.version,`${num(r.elo)} ± ${num(r.error)}`,num(r.games)])));
  return parts;
}
function openingScores(o){
  return[el('p',T(`${num(o.games)} Partien gegen andere Engines, auch auf Lichess, jede einmal gezählt. ${num(o.openings)} Eröffnungen, die häufigsten zuerst. Partien zweier eigener Versionen zählen nicht.`,
                  `${num(o.games)} games against other engines, those on Lichess included, each counted once. ${num(o.openings)} openings, the most frequent first. Games between two own versions do not count.`),'tiny'),
    table([T('Eröffnung','Opening'),T('Partien','Games'),T('Punkte (95 %)','Score (95 %)'),T('mit Weiß','as White'),T('mit Schwarz','as Black')],
      o.rows.map(([n,g,,,,p,e,w,b])=>[n,num(g),g<10?`${num(p)} %`:`${num(p)} ± ${num(e)} %`,w==null?null:w+' %',b==null?null:b+' %']))];
}
// A card of rows that all have the same three columns: name, bar, value
const card=(title,rows,mark)=>{
  const box=el('div',null,'card');box.append(el('h4',title));
  for(const [label,note,share,value,small] of rows){
    const row=el('div',null,'barrow'),name=el('span'),bar=el('span',null,mark?'bar half':'bar'),fill=el('i'),figure=el('span',value,'figure');
    name.append(el('b',label),el('small',note));fill.style.width=Math.max(0,Math.min(100,share??0))+'%';bar.append(fill);figure.append(el('small',small));
    row.append(name,bar,figure);box.append(row);
  }
  return box;
};
const cards=list=>{const grid=el('div',null,'cards');grid.append(...list);return grid};
const tiles=pairs=>{const dl=el('dl',null,'nums');for(const [term,value] of pairs){const d=el('div');d.append(el('dt',term),el('dd',value));dl.append(d)}return dl};
function botScores(b){
  const titles={colour:T('Farbe','Colour'),speed:T('Zeitklasse','Time control'),opponent:T('Gegnerwertung','Opponent rating'),exit:T('Bewertung beim Verlassen des Buchs','Score on leaving the book'),book:T('Züge aus dem Buch','Moves from the book')};
  const [n,w,d,l,p,e]=b.all;
  return[tiles([[T('Beendete Partien','Finished games'),num(n)],[T('Punkte (95 %)','Score (95 %)'),`${num(p,1)} ± ${num(e,1)} %`],
      [T('Siege / Remis / Niederlagen','Wins / draws / losses'),`${num(w)} / ${num(d)} / ${num(l)}`]]),
    cards(Object.entries(titles).filter(([k])=>b.groups[k].length).map(([k,title])=>card(title,b.groups[k].map(([label,g,w,d,l,p,e])=>
      [label,T(`${num(g)} Partien · ${num(w)} / ${num(d)} / ${num(l)}`,`${num(g)} games · ${num(w)} / ${num(d)} / ${num(l)}`),p,`${num(p,1)} %`,`± ${num(e,1)}`]),true))),
    el('p',T('Der Balken zeigt die Punkte, der Strich die Hälfte. Unter jedem Namen: Partien und Siege / Remis / Niederlagen. Welches Buch geladen war, steht nicht in den Partien; „Züge aus dem Buch“ sind eigene Züge ohne Bewertung am Anfang.',
             'The bar is the score, the stroke marks one half. Below each name: games and wins / draws / losses. The games do not say which book was loaded; "moves from the book" are own moves without a score at the start.'),'tiny')];
}
let shown='';
async function load(){
  if(!document.hidden&&location.hash==='#results')try{
    const r=await fetch(`api/trends?lang=${LANG}`);if(!r.ok)throw 0;
    const text=await r.text();
    if(text!==shown){
      shown=text;const d=JSON.parse(text);
      const fill=(section,box,parts)=>{$(section).hidden=!parts.length;$(box).replaceChildren(...parts)};
      fill('measuresec','measures',measures(d));
      fill('openingsec','openingscores',d.openings?openingScores(d.openings):[]);
      fill('botscoresec','botscores',d.bot?botScores(d.bot):[]);
    }
  }catch(e){}
}
addEventListener('hashchange',load);document.addEventListener('visibilitychange',load);load();setInterval(load,60000);
})();
