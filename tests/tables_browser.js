// ME-1070: a long entry in another column does not squeeze the name, and a phone breaks no word.
const path=require('path');
const {chromium}=require('playwright');
const STATIC=path.join(__dirname,'..','watch','static');
(async()=>{const browser=await chromium.launch();
  const columns=async width=>{
    const page=await browser.newPage({viewport:{width,height:700}});
    await page.setContent('<body></body>');
    await page.addStyleTag({path:path.join(STATIC,'common.css')});
    await page.addScriptTag({path:path.join(STATIC,'parts.js')});
    const found=await page.evaluate(()=>{
      document.body.append(Parts.table(['#','Date','Test','Version','Elo (95 %)','Games','Verdict'],[
        [1,'23.12.','nodeshare_20261223_105926','engine 0.3.81 with opening book and tablebases (a9e44b2)','+2,7 ± 18,5','510','angenommen']]));
      const cells=[...document.querySelectorAll('tr')[1].children];
      // a word that is broken covers more than one line box
      const broken=cells.filter(c=>c.textContent==='angenommen').some(c=>{const r=document.createRange();r.selectNodeContents(c);return r.getClientRects().length>1});
      return{test:cells[2].getBoundingClientRect().width,all:document.querySelector('table').getBoundingClientRect().width,broken};
    });
    await page.close();return found;
  };
  for(const width of [1133,744]){
    const {test,all}=await columns(width);
    if(test<all*.25)throw new Error(`name column ${test} of ${all} at ${width}`);
  }
  for(const width of [390,1133])if((await columns(width)).broken)throw new Error('word broken at '+width);
  await browser.close();console.log('ok');
})().catch(e=>{console.error(e.message);process.exit(1)});
