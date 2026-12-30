'use strict';
// Lost games of the Lichess bot (ME-823), in the view "Results". Its own file: watch.js keeps to itself.
(()=>{
const $=i=>document.getElementById(i);
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const LANG=document.documentElement.lang,T=(de,en)=>LANG==='de'?de:en;
const table=(head,rows)=>{
  const wrap=el('div',null,'scroll'),t=el('table'),h=el('tr');
  h.append(...head.map(x=>el('th',x)));t.append(h);
  for(const row of rows){const tr=el('tr');for(const c of row){const td=el('td');td.append(c??'–');tr.append(td)}t.append(tr)}
  wrap.append(t);return wrap;
};
const percent=v=>v==null?'–':v+' %';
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
function draw(d){
  const most=Math.max(1,...d.phases.map(x=>x[1]));
  const phases=card(T('Spielphase','Phase of the game'),d.phases.map(([name,k])=>[name,'',k/most*100,String(k),d.turned?Math.round(100*k/d.turned)+' %':'']));
  const clocks=card(T('Restzeit beim Kippzug','Time left at the turning move'),d.clocks.map(([name,k,share,all])=>
    [name,T(`${k} ${k===1?'Verlust':'Verluste'} · aller Züge ${percent(all)}`,`${k} ${k===1?'loss':'losses'} · of all moves ${percent(all)}`),share,percent(share),'']));
  const opening=(title,list)=>card(title,list.map(([name,g,l,p])=>[name,T(`${g} Partien · ${l} verloren`,`${g} games · ${l} lost`),p,percent(p),'']),true);
  const openings=opening(T('Eröffnungen mit den meisten Verlusten (Balken: Punkte)','Openings with the most losses (bar: score)'),d.openings.slice(0,5));
  const more=el('details');
  if(d.openings.length>5)more.append(el('summary',T(`Weitere Eröffnungen (${d.openings.length-5})`,`More openings (${d.openings.length-5})`)),cards([opening(T('Weitere','More'),d.openings.slice(5))]));
  const rows=d.rows.map(r=>{
    const link=el('a',r.ply?`${r.move}. ${r.san}`:T('ansehen','replay'));
    link.href=`?lang=${LANG}&game=lichess:${r.n}#games`;
    return [r.date,r.opponent,r.tc,r.opening,r.phase,r.clock==null?null:Math.round(r.clock)+' s',link];
  });
  const list=el('details');
  list.append(el('summary',T('Alle verlorenen Partien','All lost games')),table([T('Datum','Date'),T('Gegner','Opponent'),T('Bedenkzeit','Time control'),T('Eröffnung','Opening'),T('Phase','Phase'),T('Restzeit','Time left'),T('Kippzug','Turning move')],rows));
  const epd=el('a',T('Stellungen als EPD laden','Download the positions as EPD'));epd.href='api/losses.epd';
  const p=el('p');p.append(epd);
  $('losses').replaceChildren(
    el('p',[T(`${d.losses} von ${d.games} Partien verloren. Bei ${d.turned} davon zeigt die eigene Bewertung, wo sie gekippt sind.`,`${d.losses} of ${d.games} games lost. In ${d.turned} of them the bot's own score shows where they turned.`),
      d.early?T(`${d.early} standen schon beim ersten bewerteten Zug schlecht.`,`${d.early} were already bad at the first scored move.`):'',
      d.sudden?T(`${d.sudden} kamen ohne Vorwarnung.`,`${d.sudden} came without warning.`):''].filter(Boolean).join(' ')),
    cards([phases,clocks,openings]),...(d.openings.length>5?[more]:[]),list,p,
    el('p',T(`Kippzug: der letzte eigene Zug, bevor die Bewertung dauerhaft auf −${String(d.lost_from).replace('.',',')} Bauern oder darunter fiel. Er muss nicht der Fehler sein. Eröffnung bis Zug 15, Endspiel ab höchstens 6 Figuren außer Königen und Bauern.`,
             `Turning move: the last own move before the score stayed at −${d.lost_from} pawns or below. It need not be the mistake. Opening up to move 15, endgame from at most 6 pieces other than kings and pawns.`),'tiny'));
}
let shown='';
async function load(){
  if(!document.hidden&&location.hash==='#results')try{
    const r=await fetch(`api/losses?lang=${LANG}`);if(!r.ok)throw 0;
    const text=await r.text();
    if(text!==shown){shown=text;const d=JSON.parse(text);$('lossessec').hidden=!d.losses;if(d.losses)draw(d)}
  }catch(e){}
}
addEventListener('hashchange',load);document.addEventListener('visibilitychange',load);load();setInterval(load,60000);
})();
