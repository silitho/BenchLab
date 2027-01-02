// SPEC WATCH-11: the spectator page in the browser, on the made-up test folder of watch_page_test.py.
const { spawn } = require('child_process');
const { chromium } = require('playwright');
const [helper, project, work] = process.argv.slice(2);
// Everything that is specific to this project's page
const TITLE = 'Good change', OFFLINE = /Keine Verbindung/;

const check = (name, ok, detail = '') => console.log(ok ? `PASS ${name}` : `FAIL ${name} | ${String(detail).slice(-1700)}`);

(async () => {
  const server = spawn('python3', ['-B', helper, project, work, '--serve'], { stdio: ['pipe', 'pipe', 'inherit'] });
  const base = await new Promise(done => server.stdout.once('data', d => done(String(d).trim())));
  const browser = await chromium.launch(), errors = [], hosts = new Set();
  try {
    const page = await (await browser.newContext({locale: 'de-DE',  viewport: { width: 1200, height: 900 } })).newPage();
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => hosts.add(new URL(r.url()).hostname));
    await page.goto(base);
    await page.locator('#finished details', { hasText: TITLE }).waitFor({ state: 'attached', timeout: 20000 });
    check('WATCH-13 six menu entries and the lists beside the running test', await page.locator('#views a').count() === 6 && await page.isVisible('#v-now #machinefold'));
    await page.waitForFunction(() => document.querySelectorAll('#v-now #machine .bars i').length > 0, null, { timeout: 20000 }).catch(() => {});
    check('WATCH-15 load bars in the Now view', await page.locator('#v-now #machine .bars i').count() > 0);
    check('WATCH-13 only one view shows', await page.isHidden('#v-results') && await page.isVisible('#v-now'));
    await page.click('#views a[href="#results"]');
    const done = page.locator('#finished details', { hasText: TITLE });
    check('WATCH-14 a finished test is one closed line', await done.locator('article').count() === 0);
    await done.locator('summary').first().click();
    const run = page.locator('#finished article', { hasText: TITLE });
    await run.waitFor({ timeout: 20000 });
    check('WATCH-11 match with title and number of games', /Partien\s*4/.test(await run.textContent()), await run.textContent());
    check('WATCH-11 every figure of the queue has its value', !/undefined/.test(await page.textContent('#queue')), await page.textContent('#queue'));
    check('WATCH-11 warning of a time forfeit', await page.locator('#summary .notice', { hasText: '⚠' }).count() > 0);
    check('WATCH-11 queue', await page.locator('#queue article', { hasText: 'By hand' }).count() === 1);
    await run.getByRole('button', { name: /beendete Partie/ }).click();
    check('WATCH-13 replay opens the games view', await page.isVisible('#v-games'));
    await page.waitForFunction(() => document.querySelectorAll('#rmoves li, #rmoves button').length > 0, null, { timeout: 20000 });
    check('WATCH-11 replay', await page.locator('#rboard use').count() === 32, await page.locator('#rboard use').count());
    await page.click('#first');
    check('WATCH-11 back to the start', /Anfangsstellung/.test(await page.textContent('#rinfo')));
    check('WATCH-19 chart of the time per move', await page.locator('#rtimes line').count() === 1);
    await page.click('#views a[href="#now"]');
    check('WATCH-01 the page asks only its own server', [...hosts].join() === '127.0.0.1', [...hosts]);
    check('WATCH-11 no script errors', errors.length === 0, errors);
    // WATCH-50 with WATCH-45: with chess and Go, the chosen page of the log stays when the page refreshes its figures
    const log = await (await browser.newContext({ locale: 'de-DE' })).newPage();
    log.on('pageerror', e => errors.push(e.message));
    await log.route('**/api/log*', r => r.fulfill({ json: { entries: Array.from({ length: 60 }, (_, i) => ({ time: 1e9 - i, kind: 'test', event: 'E' + i, test: 'T' + i })) } }));
    await log.route('**/api/state*', async r => { const res = await r.fetch(), json = await res.json(); json.present = { chess: true, go: true }; await r.fulfill({ response: res, json }); });
    await log.goto(base + '#log');
    await log.locator('.gamesel').waitFor({ state: 'attached', timeout: 20000 });
    await log.locator('#logpages:not([hidden])').waitFor({ timeout: 20000 });
    await log.click('#lognext');
    await log.click('#lognext');
    for (let i = 0; i < 2; i++) await log.waitForResponse(/api\/state/, { timeout: 30000 });
    await log.waitForTimeout(500);
    check('WATCH-50 the log stays on its page', /Seite 3 von 3/.test(await log.textContent('#logpage')), await log.textContent('#logpage'));
    await log.context().close();
    // WATCH-54: engine health compares speed and depth only under the same conditions
    for (const width of [1200, 390]) {
      const eng = await (await browser.newContext({ locale: 'de-DE', viewport: { width, height: 900 } })).newPage();
      eng.on('pageerror', e => errors.push(e.message));
      const slow = { base: 6, inc: 0.06, threads: 1, games: 8 }, fast = { base: 10, inc: 0.1, threads: 1, games: 1 };
      const row = (n, cond, nps, time) => ({ id: 'sprt/t' + n, title: 'Change ' + n, version: 'v' + n, date: 1e9 + n * 86400, games: 100, cond, nps, depth: 10 + n, time, crash: 0, stall: 0, illegal: 0 });
      await eng.route('**/api/state*', async r => { const res = await r.fetch(), json = await res.json(); json.health = [row(1, fast, 4e6, 0), row(2, slow, 5e5, 2), row(3, fast, 5e6, 0)]; await r.fulfill({ response: res, json }); });
      await eng.goto(base + '#results');
      await eng.click('#restabs [data-tab=engine]');
      await eng.locator('.htable').waitFor({ timeout: 20000 });
      const rows = await eng.locator('.htable tr').allTextContents();
      check('WATCH-54 newest first, change against the same conditions', /Change 3/.test(rows[1]) && /▲ 25 %/.test(rows[1]) && !/[▲▼±]/.test(rows[2]), rows.join(' / '));
      check('WATCH-54 failures in one column', /fehlerfrei/.test(rows[1]) && /2 Zeitverluste/.test(rows[2]), rows.join(' / '));
      const colours = await eng.locator('.hcharts .hcard').first().locator('.hslot i').evaluateAll(all => all.map(e => getComputedStyle(e).backgroundColor));
      check('WATCH-54 one colour per set of conditions', colours.length === 3 && colours[0] === colours[2] && colours[0] !== colours[1], colours);
      check('WATCH-54 legend and newest value', await eng.locator('.hlegend .cond').count() === 2 && await eng.locator('.hbig b').first().textContent() === '5,00');
      await eng.locator('.hslot').first().click();
      check('WATCH-54 a bar names its test', /Change 1 · 4,00/.test(await eng.locator('.hread').first().textContent()));
      check('WATCH-54 nothing wider than the screen', await eng.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.querySelector('.hwrap').scrollWidth <= document.querySelector('.hwrap').clientWidth + (innerWidth > 600 ? 400 : 0)), width);
      if (process.env.HSHOT) await eng.locator('section[data-tab=engine]').screenshot({ path: `${process.env.HSHOT}-${width}.png` });
      await eng.context().close();
    }
    // WATCH-51: tests a page, chosen by the reader
    const many = await (await browser.newContext({ locale: 'de-DE', viewport: { width: 1200, height: 900 } })).newPage();
    many.on('pageerror', e => errors.push(e.message));
    await many.route('**/api/archive*', async r => { const res = await r.fetch(), json = await res.json(); json.runs = Array.from({ length: 26 }, (_, i) => ({ ...json.runs[0], id: 'many-' + i, title: 'Many ' + i })); json.go = []; await r.fulfill({ response: res, json }); });
    const pages = async () => [await many.locator('#dense .drow').count(), await many.isVisible('#densepage') ? await many.textContent('#densepage') : ''].join(' ');
    const shows = async text => { await many.waitForFunction(t => [document.querySelectorAll('#dense .drow').length, document.querySelector('#densepage').hidden || document.querySelector('#densepages').hidden ? '' : document.querySelector('#densepage').textContent].join(' ') === t, text, { timeout: 20000 }).catch(() => {}); return await pages() === text; };
    await many.goto(base + '#queue');
    check('WATCH-51 ten tests a page are preset', await shows('10 Seite 1 von 3'), await pages());
    check('WATCH-51 the steps 5, 10, 25, 50, 100 and all', (await many.locator('#densesizes button').allTextContents()).join() === '5,10,25,50,100,Alle');
    check('WATCH-65 all steps in sight, the chosen one marked', await many.locator('#densesizes button:visible').count() === 6 && await many.getAttribute('#densesizes button[value="10"]', 'aria-pressed') === 'true');
    const spot = await many.evaluate(() => { const box = e => document.querySelector(e).getBoundingClientRect(); return { sizes: box('#densesizes').top, list: box('#dense').bottom, search: Math.round(box('#densesearch').right), rows: Math.round(box('#dense').right) }; });
    check('WATCH-65 the choice stands below the list', spot.sizes >= spot.list, JSON.stringify(spot));
    check('WATCH-65 the search field ends with the lines below', spot.search === spot.rows, JSON.stringify(spot));
    await many.click('#densenext');
    await many.click('#densesizes button[value="5"]');
    check('WATCH-51 the pages follow the choice, from the first page', await shows('5 Seite 1 von 6'), await pages());
    await many.click('#densesizes button[value="0"]');
    check('WATCH-51 all on one page, no buttons to page', await shows('26 ') && await many.isHidden('#densenext'), await pages());
    await many.click('#densesizes button[value="25"]');
    await many.reload();
    check('WATCH-51 the choice is kept', await shows('25 Seite 1 von 2') && await many.getAttribute('#densesizes button[value="25"]', 'aria-pressed') === 'true', await pages());
    if (process.env.SHOT) { await many.screenshot({ path: process.env.SHOT + '.png' }); await many.setViewportSize({ width: 390, height: 800 }); await many.locator('#densesizes').scrollIntoViewIfNeeded(); await many.screenshot({ path: process.env.SHOT + '-phone.png' }); }
    await many.context().close();
    const en = await (await browser.newContext({ locale: 'en-US', viewport: { width: 1200, height: 900 } })).newPage();
    en.on('pageerror', e => errors.push(e.message));
    await en.goto(base);
    await en.locator('#finished details', { hasText: TITLE }).waitFor({ state: 'attached', timeout: 20000 });
    await en.click('#views a[href="#results"]');
    await en.locator('#finished details', { hasText: TITLE }).locator('summary').first().click();
    await en.locator('#finished article details summary').first().click();
    await en.waitForFunction(() => /Time control/i.test(document.body.innerText), null, { timeout: 10000 }).catch(() => {});
    const text = await en.evaluate(() => document.body.innerText);
    check('WATCH-12 English browser gets English', /Finished tests/.test(text) && /Games\s*4/.test(text) && /Time control/i.test(text), text.replace(/\s+/g, ' ').slice(0, 1500) + ' || ' + [/Finished tests/.test(text), /Games\s*4/.test(text), /Time control/i.test(text)]);
    const german = text.match(/Partie|Schwarz|Weiß|Warteschlange|Bedenkzeit|verfügbar|Zeitüberschreitung/g);
    check('WATCH-12 no German left on the English page', !german, german);
    check('WATCH-12 one language only in the page, marked for the browser', await en.evaluate(() => document.documentElement.lang === 'en' && !document.querySelector('body [lang]:not([lang=en])')));
    check('WATCH-12 names and moves are not translated', await en.evaluate(() => !!document.querySelector('#rmoves[translate=no]') && [...document.querySelectorAll('#finished .pl b')].every(e => e.getAttribute('translate') === 'no')));
    const fr = await (await browser.newContext({ locale: 'fr-FR' })).newPage();
    await fr.goto(base);
    await fr.locator('#finished details', { hasText: TITLE }).waitFor({ state: 'attached', timeout: 20000 });
    check('WATCH-12 other browser languages get English', await fr.getAttribute('html', 'lang') === 'en' && /Finished tests/.test(await fr.evaluate(() => document.body.innerText)));
    await fr.close();
    await en.click('#lang');
    check('WATCH-31 the menu lists both languages and marks the shown one', await en.locator('#langmenu button').allTextContents().then(t => t.join() === 'EN,DE') && await en.getAttribute('#langmenu [aria-current]', 'data-lang') === 'en');
    await en.click('#langmenu [data-lang=de]');
    await en.locator('#finished details', { hasText: TITLE }).waitFor({ state: 'attached', timeout: 20000 });
    check('WATCH-12 the menu changes the language', /Beendete Tests/.test(await en.evaluate(() => document.body.innerText)));
    await en.goto(base);
    await en.locator('#finished details', { hasText: TITLE }).waitFor({ state: 'attached', timeout: 20000 });
    check('WATCH-12 the choice is remembered', await en.getAttribute('html', 'lang') === 'de');
    await en.close();
    const dash = await (await browser.newContext({ locale: 'en-US' })).newPage();
    dash.on('pageerror', e => errors.push(e.message));
    await dash.goto(base + 'dashboard');
    await dash.getByRole('button', { name: 'Games', exact: true }).or(dash.getByRole('tab', { name: 'Games', exact: true })).or(dash.getByRole('link', { name: 'Games', exact: true })).first().click();
    await dash.locator('.filters select').nth(2).waitFor({ timeout: 20000 });
    for (const [label, value] of [['Result', 'win'], ['Result', 'loss'], ['Seen from', null], ['Ending', null]]) {
      const box = dash.getByLabel(label, { exact: true });
      await box.selectOption(value ?? { index: 1 });
      check(`DASH-08 the filter "${label}" keeps its choice`, value == null || await box.inputValue() === value);
    }
    check('DASH-08 filters without script errors', errors.length === 0, errors);
    await dash.goto(base + 'dashboard#overview');
    const chart = dash.locator('.cols .chart').first();
    await chart.waitFor({ timeout: 20000 });
    await chart.focus();
    const tip = chart.locator('.tip');
    check('DASH-17 a chart names the value and links its test', /Elo/.test(await tip.innerText()) && /\?lang=en&test=.+#results$/.test(await tip.locator('a').getAttribute('href')), await tip.innerText());
    await dash.keyboard.press('ArrowLeft');
    check('DASH-17 the arrow keys move along the values', await tip.isVisible() && errors.length === 0, errors);
    await dash.close();
    for (const width of [1200, 390]) {
      const view = await (await browser.newContext({ locale: 'de-DE', viewport: { width, height: 800 } })).newPage();
      const boxes = [];
      for (const path of ['', 'dashboard']) {
        await view.goto(base + path);
        boxes.push(await view.evaluate(() => ['header', 'header img', '#lang'].map(q => { const r = document.querySelector(q).getBoundingClientRect(), v = [r.x, r.y, r.width, r.height]; return (q === 'header' && innerWidth > 600 ? v.slice(0, 3) : v).map(Math.round).join(); }).join(' ')));
      }
      check(`DASH-01 the same bar at the top on both pages, ${width} px wide`, boxes[0] === boxes[1], boxes.join(' | '));
      await view.close();
    }
    const raised = async p => p.evaluate(() => [...document.querySelectorAll('button')].filter(b => /outset|inset/.test(getComputedStyle(b).borderTopStyle)).map(b => b.id || b.textContent));
    const flat = await (await browser.newContext({ locale: 'de-DE' })).newPage();
    for (const path of ['', 'dashboard']) {
      await flat.goto(base + path);
      await flat.waitForTimeout(1000);
      check(`DASH-01 no button with the raised border of the browser on /${path}`, (await raised(flat)).length === 0, await raised(flat));
    }
    await flat.close();
    const more = await (await browser.newContext({ viewport: { width: 1200, height: 900 }, locale: 'de-DE' })).newPage();
    more.on('pageerror', e => errors.push(e.message));
    const row = { name: 'Position', fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', games: 4, white: 0, draws: 4, black: 0 };
    await more.route('**/api/state*', async route => {
      const answer = await route.fetch(), state = await answer.json();
      state.balance = { games: 48, positions: 12, often: 12, enough: 4, drawish: Array(6).fill(row), onesided: Array(4).fill(row), families: [] };
      state.events = [{ time: 0, text: 'Test beendet' }];
      await route.fulfill({ response: answer, json: state });
    });
    await more.goto(base + '#results');
    await more.click('#restabs [data-tab=openings]'); // the opening balance has its own tab (WATCH-40)
    await more.locator('#balance svg.board').nth(9).waitFor({ timeout: 20000 });
    const widths = await more.locator('#balance svg.board').evaluateAll(list => list.map(b => Math.round(b.getBoundingClientRect().width)));
    check('WATCH-17 small boards in the opening balance', widths.every(w => w >= 130 && w <= 300), widths);
    const fit = await more.locator('#balance .games.small').evaluateAll(list => list.map(g => { const r = [...g.children].map(c => c.getBoundingClientRect()), box = g.getBoundingClientRect(), row = r.filter(c => c.top === r[0].top); return [Math.round(box.right - row.at(-1).right), Math.round(row[1].left - row[0].right)]; }));
    check('WATCH-17 a full row of boards fills the width, with room between them', fit[0][0] <= 1 && fit.every(f => f[1] >= 28), JSON.stringify(fit));
    check('WATCH-16 messages on the page', /Test beendet/.test(await more.textContent('#events')));
    if (process.env.SHOT) await more.locator('#balancesec').screenshot({ path: process.env.SHOT });
    check('WATCH-17 no script errors', errors.length === 0, errors);
    await more.close();
    const links = await (await browser.newContext({ viewport: { width: 1200, height: 700 }, locale: 'de-DE' })).newPage();
    await links.goto(base + '#queue');
    const bot = links.locator('#summary a', { hasText: 'Lichess' });

    await bot.waitFor({ timeout: 20000 });
    await bot.click();
    await links.waitForTimeout(500);
    const gap = await links.locator('#botsec').evaluate(e => Math.round(e.getBoundingClientRect().top - document.querySelector('header.top').getBoundingClientRect().bottom));
    check('WATCH-13 the Lichess note goes to the game, right below the bar', gap >= 0 && gap <= 40, gap);
    const lichess = () => links.evaluate(() => { const box = e => document.querySelector(e).getBoundingClientRect(), card = document.querySelector('#botsec'); return { top: card.parentNode.classList.contains('home'), card: Math.round(box('#botsec').width), column: Math.round(box('#v-now .home .col').width), moves: Math.round(box('#botline').top), curve: Math.round(box('#botcurve').bottom) }; });
    const broad = await lichess();
    check('WATCH-62 the game takes the whole width on a wide screen', broad.top && broad.card > broad.column * 1.3, JSON.stringify(broad));
    check('WATCH-62 the moves so far stand below board and curve', broad.moves >= broad.curve, JSON.stringify(broad));
    check('WATCH-63 no note of the running game in the Now view', await links.locator('#summary .notice.playing').isHidden());
    const place = () => links.evaluate(() => Math.round(document.querySelector('#botsec').getBoundingClientRect().top + scrollY - document.querySelector('#v-now .home .col').getBoundingClientRect().top - scrollY));
    const opened = await place();
    await links.click('#botfold > summary');
    const folded = await place();
    check('WATCH-62 the game stands at the same place, folded open or closed', opened === folded, `${opened} ${folded}`);
    await links.click('#botfold > summary');
    await links.setViewportSize({ width: 390, height: 844 });
    await links.waitForTimeout(300);
    const narrow = await lichess();
    check('WATCH-62 on a phone the game stays in its column', !narrow.top && narrow.card === narrow.column, JSON.stringify(narrow));
    await links.setViewportSize({ width: 1200, height: 700 });
    await links.goto(base + 'dashboard');
    await links.locator('.events li').first().waitFor({ timeout: 20000 });
    const spill = await links.evaluate(() => { document.querySelector('.events b').textContent = 'nodeshare068_20261224_105236_'.repeat(3); const b = document.querySelector('.events b'), card = b.closest('.card'); return Math.round(b.scrollWidth - b.clientWidth) + Math.max(0, Math.round(b.getBoundingClientRect().right - card.getBoundingClientRect().right)); });
    check('DASH-01 long names stay inside their card', spill === 0, spill);
    await links.close();
    const green = await (await browser.newContext({ viewport: { width: 1200, height: 900 }, locale: 'de-DE' })).newPage();
    await green.goto(base + '#queue');
    await green.locator('.timekey .chip').first().waitFor({ timeout: 20000 });
    const off = await green.locator('.timekey .chip').evaluateAll(all => all.map(e => getComputedStyle(e).backgroundColor).filter(c => { const [r, g, b] = c.match(/\d+/g).map(Number); return !(g > r && g >= b) && !(Math.abs(r - g) < 20 && Math.abs(g - b) < 20); }));
    check('WATCH-06 the queue uses shades of green', off.length === 0, off.join(' '));
    if (process.env.QSHOT) await green.locator('#v-queue').screenshot({ path: process.env.QSHOT });
    check('WATCH-40 five result tabs', await green.locator('#restabs button').count() === 5);
    check('WATCH-41 no raised buttons', await green.evaluate(() => [...document.querySelectorAll('button')].every(b => getComputedStyle(b).borderStyle !== 'outset' && getComputedStyle(b).boxShadow === 'none')));
    const closed = green.locator('#queue details[data-group=done]');
    check('WATCH-38 four filter buttons above the test list', await green.locator('#chips button').count() === 4);
    await green.locator('#chips [data-only=done]').click();
    check('WATCH-38 the filter shows finished tests only', await green.locator('#queue details[data-group=plan]').count() === 0 && await closed.evaluate(d => d.open));
    await green.locator('#chips [data-only=all]').click();
    check('WATCH-06 finished entries start closed, planned ones open', !await closed.evaluate(d => d.open) && await green.locator('#queue details[data-group=plan]').evaluate(d => d.open));
    await green.locator('.timekey a', { hasText: 'Good change' }).click();
    await green.waitForTimeout(1500);  // smooth scrolling takes longer the further the card is
    const card = green.locator('#queue article', { hasText: 'Good change' });
    const at = await card.evaluate(e => [Math.round(e.getBoundingClientRect().top), e.closest('details').open, e.classList.contains('marked')]);
    check('WATCH-06 a queue link opens its group and goes to the details', at[0] >= 0 && at[0] < 300 && at[1] && at[2], at.join(' '));
    await green.waitForTimeout(6000);
    check('WATCH-06 an opened group stays open over refreshes', await closed.evaluate(d => d.open));
    await green.getByRole('button', { name: 'Alle einklappen' }).click();
    check('WATCH-06 all groups close at once', await green.locator('#queue details[open]').count() === 0);
    await green.close();
    server.stdin.end();
    await page.locator('#offline').waitFor({ state: 'visible', timeout: 20000 });
    check('WATCH-11 server gone is reported', OFFLINE.test(await page.textContent('#offline')));
  } catch (e) {
    check('WATCH-11 browser test', false, e.message + ' ' + errors);
  } finally {
    await browser.close();
    server.kill();
  }
})();
