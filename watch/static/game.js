'use strict';
// ME-866: chess or Go, one switch in the header for all pages. It is there only if there is something of
// both; then every page shows the chosen game only.
const Game=(()=>{
  // The page script sets <html lang> after this file has loaded
  const T=(de,en)=>document.documentElement.lang==='de'?de:en;
  let chosen='chess';try{if(localStorage.getItem('game')==='go')chosen='go'}catch(e){}
  let bar=null;
  function choose(id){
    if(id===chosen)return;
    try{localStorage.setItem('game',id)}catch(e){}
    // A game to replay or a tournament named in the address belongs to the other game
    const u=new URL(location.href);u.searchParams.delete('game');if(u.pathname.endsWith('tournament'))u.hash='';
    history.replaceState(null,'',u);location.reload();
  }
  // The game to show; '' while there is only one, then everything is shown
  function of(present){
    const both=!!present?.chess&&!!present?.go;
    if(both&&!bar){
      bar=document.createElement('span');bar.className='gamesel';bar.setAttribute('role','group');bar.setAttribute('aria-label',T('Spiel','Game'));
      for(const [id,name] of [['chess',T('Schach','Chess')],['go','Go']]){
        const b=bar.appendChild(document.createElement('button'));b.type='button';b.textContent=name;b.dataset.game=id;
        b.setAttribute('aria-pressed',String(id===chosen));b.onclick=()=>choose(id);
      }
      document.querySelector('header.top .langsel').before(bar);
    }
    if(bar)bar.hidden=!both;
    // Written only when it changes: a write with the same value counts as a change for those who watch it (ME-957)
    const shown=both?chosen:undefined;
    if(document.body.dataset.game!==shown){if(shown)document.body.dataset.game=shown;else delete document.body.dataset.game}
    return both?chosen:'';
  }
  // The state of the server without what belongs to the other game
  function state(s){
    const game=of(s.present);if(!game)return s;
    // Whether a test of the other game runs now: the queue says so, as its list does not show it
    const runs=x=>(x??[]).filter(r=>r.running);
    const goSearch=new Set((s.bayes??[]).filter(b=>b.go).map(b=>b.id));
    const busy=game==='chess'?!!(runs(s.go).length||runs(s.tuning).some(t=>t.go)||(s.optimizing??[]).some(o=>goSearch.has(o.id)))
      :!!(runs(s.runs).length||runs(s.tuning).some(t=>!t.go)||(s.optimizing??[]).some(o=>!goSearch.has(o.id)));
    const go=game==='go',mine=x=>!!x.go===go;
    const goSearches=new Set((s.bayes??[]).filter(b=>b.go).map(b=>b.id));
    const out={...s,other:busy?(go?'chess':'go'):null,tuning:(s.tuning??[]).filter(mine),bayes:(s.bayes??[]).filter(mine),
      optimizing:(s.optimizing??[]).filter(o=>goSearches.has(o.id)===go),
      events:(s.events??[]).filter(e=>(e.game==='go')===go),queue:queue(s.queue,go)};
    Object.assign(out,go?{go_only:true,runs:[],lichess:[],bot:null,has_bot:false,sources:[],progress:[],ratings:null,epd:[],balance:null,versions:[],health:[],opponents:[],strength:s.go_strength??null}
      :{go_only:false,go:[],go_last:[],go_sources:[],go_week:[],go_board:null,ogs:null,ogs_games:[],ogs_record:null});
    return out;
  }
  // The queue of one game, with its own sum; start and end of a test stay as the computer will run it
  function queue(q,go){
    if(!q)return q;
    const items=q.items.filter(i=>(i.game==='go')===go);
    if(!items.length)return null;
    const open=items.filter(i=>!i.state.includes('erledigt')),sum=k=>open.reduce((a,i)=>a+(i[k]??0),0);
    const unknown=open.filter(i=>i.remaining_minutes==null).length;
    return{...q,items,total:{items:open.length,unknown,remaining_minutes:sum('remaining_minutes'),total_minutes:sum('total_minutes'),
      end:unknown||!open.length?null:Math.max(...open.map(i=>i.end??0))||null,at_latest:open.some(i=>i.at_latest),estimate:open.some(i=>i.estimate)}};
  }
  // ME-1071: after a restart the server answers with what it showed last until the games are read again
  function saved(response){
    const at=+response.headers.get('X-BenchLab-Saved'),note=document.getElementById('saved');
    if(at){
      const when=new Date(at*1000).toLocaleString(T('de-DE','en-GB'),{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
      note.textContent=T('Stand von '+when+'. Der Testrechner liest die Partien neu ein.','As of '+when+'. The test computer is reading the games again.');
    }
    note.hidden=!at;
  }
  return{of,state,choose,saved};
})();
// Komi and rules of a Go game in the language of the page
const goTerms=(komi,rules)=>{const de=document.documentElement.lang==='de',names={chinese:de?'Chinesisch':'Chinese',japanese:de?'Japanisch':'Japanese',korean:de?'Koreanisch':'Korean',aga:'AGA','new-zealand':de?'Neuseeländisch':'New Zealand','tromp-taylor':'Tromp-Taylor'};
  return`Komi ${komi==null?'–':Number(komi).toLocaleString(de?'de-DE':'en-GB')} · ${names[rules]??rules??'–'}`};
