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
  // ME-1078: a long list shows one page, turns it and keeps the chosen number of lines
  const page=await browser.newPage();
  await page.route('http://lists.test/',r=>r.fulfill({contentType:'text/html',body:'<body></body>'}));
  const draw=async()=>{await page.goto('http://lists.test/');await page.addScriptTag({path:path.join(STATIC,'parts.js')});
    await page.evaluate(()=>document.body.append(Parts.table(['Name','Games'],Array.from({length:23},(_,i)=>['test '+(i+1),i]))))};
  const shown=()=>page.evaluate(()=>[...document.querySelectorAll('tr')].slice(1).map(r=>r.cells[0].textContent));
  const expect=(what,good)=>{if(!good)throw new Error(what)};
  await draw();expect('ten lines at first',(await shown()).length===10);
  await page.click('text=Next ›');await page.click('text=Next ›');
  expect('the last page',(await shown()).join()==='test 21,test 22,test 23');
  await page.click('.densesel>button');await page.click('.densemenu button[value="25"]');
  expect('25 lines chosen',(await shown()).length===23);
  await draw();expect('the choice is kept',(await shown()).length===23);
  await browser.close();console.log('ok');
})().catch(e=>{console.error(e.message);process.exit(1)});
