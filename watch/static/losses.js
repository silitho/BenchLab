'use strict';
// Lost games and thrown advantages of the Lichess bot (ME-823, ME-832), in the view "Results". Its own file: watch.js keeps to itself.
(()=>{
const $=i=>document.getElementById(i);
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
const LANG=document.documentElement.lang,T=(de,en)=>LANG==='de'?de:en;
const table=(head,rows)=>{
  const wrap=el('div',null,'scroll'),t=el('table'),h=el('tr');
  h.append(...head.map(x=>el('th',x)));t.append(h);
  const line=row=>{const tr=el('tr');for(const c of row){const td=el('td');td.append(c??'–');tr.append(td)}return tr};
  const nav=Parts.paged(t,'bot '+head.join('|'),rows,line,[h]);wrap.append(t);
  if(!nav)return wrap;
  const both=el('div',null,'paging');both.append(wrap,nav);return both;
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
const replay=r=>{
  const link=el('a',r.ply?`${r.move}. ${r.san}`:T('ansehen','replay'));
  link.href=`?lang=${LANG}&game=lichess:${r.n}#games`;
  return link;
};
const seconds=r=>r.clock==null?null:Math.round(r.clock)+' s';
const clockCard=(title,clocks,one,many)=>card(title,clocks.map(([name,k,share,all])=>
  [name,`${k} ${k===1?one:many} · ${T('aller Züge','of all moves')} ${percent(all)}`,share,percent(share),'']));
const phaseCard=(list,total)=>{
  const most=Math.max(1,...list.map(x=>x[1]));
  return card(T('Spielphase','Phase of the game'),list.map(([name,k])=>[name,'',k/most*100,String(k),total?Math.round(100*k/total)+' %':'']));
};
// Card of openings: the first five, the others folded
const openingCards=(cardsBefore,list,make)=>{
  // the openings have the longest lines: a row of their own, so that no card leaves a gap below another
  const first=make(list.slice(0,5),false);first.classList.add('wide');
  const out=[cards([...cardsBefore,first])];
  if(list.length>5){const more=el('details');more.className='toggle';more.append(el('summary',T(`Weitere Eröffnungen (${list.length-5})`,`More openings (${list.length-5})`)),cards([make(list.slice(5),true)]));out.push(more)}
  return out;
};
const folded=(title,head,rows)=>{const list=el('details');list.className='toggle';list.append(el('summary',title),table(head,rows));return list};
// The turning move of the analysis done again (ME-838)
const deeper=x=>{
  if(!x)return null;
  if(!x.ply)return T('nicht gefunden','not found');
  const cell=el('span',`${x.move}${x.white?'.':'...'} ${x.san}`);
  if(x.best&&x.best!==x.san)cell.append(el('small',T(` besser: ${x.best}`,` better: ${x.best}`)));
  return cell;
};
const HEAD=()=>[T('Datum','Date'),T('Gegner','Opponent'),T('Bedenkzeit','Time control'),T('Eröffnung','Opening'),T('Phase','Phase'),T('Restzeit','Time left')];
function slips(d){
  const t=d.thrown,gone=t.drawn+t.lost,plus=String(t.won_from).replace('.',T(',','.'));
  const rows=t.rows.map(r=>[r.date,r.opponent,r.tc,r.opening,r.phase,seconds(r),r.result,replay(r)]);
  return[
    el('p',T(`In ${t.reached} Partien stand der Bot nach eigener Bewertung bei mindestens +${plus}. Davon hat er ${t.won} gewonnen, ${t.drawn} remis gehalten und ${t.lost} verloren.`,
             `In ${t.reached} games the bot's own score reached +${plus}. It won ${t.won} of them, drew ${t.drawn} and lost ${t.lost}.`)+
      (t.still?' '+T(`Bei ${t.still} sah er den Vorteil bis zu seinem letzten Zug.`,`In ${t.still} it still saw the advantage at its last move.`):'')),
    el('p',T(`Gezählt ab einer eigenen Bewertung von +${plus} Bauern an einem Zug. Phase und Restzeit gelten für den letzten Zug mit diesem Vorteil.`,
             `Counted from an own score of +${plus} pawns at one move. Phase and time left are those of the last move with that advantage.`),'tiny explain'),
    ...(gone?[...openingCards([phaseCard(t.phases,gone),clockCard(T('Restzeit, als der Vorteil wegging','Time left when the advantage went'),t.clocks,T('Partie','game'),T('Partien','games'))],t.openings,
        (list,more)=>card(more?T('Weitere','More'):T('Eröffnungen (Balken: Anteil nicht gewonnen)','Openings (bar: share not won)'),list.map(([name,g,k])=>[name,T(`${g} mit Vorteil · ${k} nicht gewonnen`,`${g} ahead · ${k} not won`),100*k/g,Math.round(100*k/g)+' %','']))),
      folded(T('Alle verschenkten Partien','All thrown games'),[...HEAD(),T('Ausgang','Result'),T('Letzter Zug mit Vorteil','Last move ahead')],rows)]:[])];
}
function draw(d){
  const phases=phaseCard(d.phases,d.turned);
  const clocks=clockCard(T('Restzeit beim Kippzug','Time left at the turning move'),d.clocks,T('Verlust','loss'),T('Verluste','losses'));
  const openings=openingCards([phases,clocks],d.openings,(list,more)=>card(more?T('Weitere','More'):T('Eröffnungen mit den meisten Verlusten (Balken: Punkte)','Openings with the most losses (bar: score)'),
    list.map(([name,g,l,p,w,x])=>[name,T(`${g} Partien · ${w} gewonnen, ${x} remis, ${l} verloren`,`${g} games · ${w} won, ${x} drawn, ${l} lost`),p,percent(p),'']),true));
  const list=folded(T('Alle verlorenen Partien','All lost games'),[...HEAD(),T('Kippzug','Turning move'),...(d.analysed?[T('Nachgerechnet','Analysed again')]:[])],
    d.rows.map(r=>[r.date,r.opponent,r.tc,r.opening,r.phase,seconds(r),replay(r),...(d.analysed?[deeper(r.deep)]:[])]));
  const epd=el('a',T('Stellungen als EPD laden','Download the positions as EPD'));epd.href='api/losses.epd';
  const p=el('p',null,'epd');p.append(epd);
  $('thrownsec').hidden=!d.thrown.reached;
  if(d.thrown.reached)$('thrown').replaceChildren(...slips(d));
  $('lostsec').hidden=!d.losses;
  if(d.losses)$('losses').replaceChildren(
    el('p',[T(`${d.losses} von ${d.games} Partien verloren, ${d.wins} gewonnen und ${d.draws} remis. Bei ${d.turned} Verlusten zeigt die eigene Bewertung, wo sie gekippt sind.`,`${d.losses} of ${d.games} games lost, ${d.wins} won and ${d.draws} drawn. In ${d.turned} of the losses the bot's own score shows where they turned.`),
      d.early?T(`${d.early} standen schon beim ersten bewerteten Zug schlecht.`,`${d.early} were already bad at the first scored move.`):'',
      d.sudden?T(`${d.sudden} kamen ohne Vorwarnung.`,`${d.sudden} came without warning.`):'',
      d.analysed?T(`${d.analysed} sind nachgerechnet; bei ${d.agree} nennt die Nachrechnung denselben Kippzug.`,`${d.analysed} are analysed again; in ${d.agree} the analysis names the same turning move.`):''].filter(Boolean).join(' ')),
    el('p',T(`Kippzug: der letzte eigene Zug, bevor die Bewertung dauerhaft auf −${String(d.lost_from).replace('.',',')} Bauern oder darunter fiel. Er muss nicht der Fehler sein. Eröffnung bis Zug 15, Endspiel ab höchstens 6 Figuren außer Königen und Bauern.`,
             `Turning move: the last own move before the score stayed at −${d.lost_from} pawns or below. It need not be the mistake. Opening up to move 15, endgame from at most 6 pieces other than kings and pawns.`),'tiny explain'),
    ...openings,list,p);
}
let shown='';
async function load(){
  if(!document.hidden&&location.hash==='#results')try{
    const r=await fetch(`api/losses?lang=${LANG}`);if(!r.ok)throw 0;
    const text=await r.text();
    if(text!==shown){shown=text;const d=JSON.parse(text);const any=!!(d.losses||d.thrown?.reached);$('lossessec').hidden=!any;if(any)draw(d)}
  }catch(e){}
}
addEventListener('hashchange',load);document.addEventListener('visibilitychange',load);load();setInterval(load,60000);
})();
