// WATCH-75 in the browser: the replay of chess and Go stands in blocks (ME-1095).
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');

const state = { time: 1e9, runs: [], events: [], health: [], opponents: [], present: { chess: true, go: true },
  queue: { editable: false, auto: { active: false }, items: [], total: { items: 0, unknown: 0, remaining_minutes: 0, total_minutes: 0, end: null } },
  go: [], go_sources: [{ id: 'runs/go', title: 'Go run' }, { id: 'runs/empty', title: 'Go run without games' }], sources: [{ id: 'sprt/chess', title: 'Chess run' }] };
const fen = (b, t) => `rnbqkbnr/pppppppp/8/8/${b}/8/PPPPPPPP/RNBQKBNR ${t} KQkq - 0 1`;
const chess = { tags: { White: 'base', Black: 'new', Result: '0-1' }, plies: [
  { fen: fen('8', 'w') }, { fen: fen('4P3', 'b'), san: 'e4', lm: 'e2e4', score: 0.38, depth: 9, time: 0.1 }] };
const board = Array(9).fill('.'.repeat(9));
const go = { go: true, size: 9, tags: { Black: 'SiGo 0.7', White: 'SiGo 0.6', Result: 'B+R' }, plies: [
  { board, captured: { b: 0, w: 0 } }, { board, captured: { b: 2, w: 1 }, last: { color: 'b', move: 'D4' }, time: 2.6, winrate: 64 }] };
const list = [{ n: 0, white: 'base', black: 'new', result: '0-1' }];

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1180, 390]) {
      const page = await (await browser.newContext({ locale: 'de-DE', viewport: { width, height: 900 }, colorScheme: 'dark' })).newPage(), errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('http://benchlab/**', route => {
        const url = new URL(route.request().url()), name = url.pathname.slice(1) || 'index.html', isGo = url.searchParams.get('run') === 'runs/go', empty = url.searchParams.get('id') === 'runs/empty';
        const json = body => route.fulfill({ contentType: 'application/json', body: JSON.stringify(body) });
        if (name === 'api/state') return json(state);
        if (name === 'api/run') return json({ id: 'sprt/chess', title: 'Chess run', engines: ['new', 'base'], new: 'new', base: 'base', running: false, live: [], finished: list, history: { llr: [] }, problems: { checked: true, list: [] }, search: [], stats: { games: 1, wins: 0, draws: 0, losses: 1, penta: [0, 0, 0, 0, 0] } });
        if (name === 'api/games') return json({ games: empty ? [] : isGo ? [{ n: 1, black: 'SiGo 0.7', white: 'SiGo 0.6', result: 'B+R' }] : list, size: 9 });
        if (name === 'api/game') return json(isGo ? go : chess);
        const file = path.join(STATIC, name);
        if (name.startsWith('api/') || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
        const type = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' }[path.extname(file)] || 'text/html';
        return route.fulfill({ contentType: type, body: fs.readFileSync(file) });
      });
      await page.goto('http://benchlab/#games');
      const pick = async id => { await page.waitForSelector(`#source option[value="${id}"]`, { state: 'attached' }); await page.selectOption('#source', id); };
      const box = sel => page.locator(sel).boundingBox();
      const fields = () => page.locator('#rinfo dt').allTextContents();

      await pick('sprt/chess');
      await page.waitForFunction(() => /e4/.test(document.querySelector('#rinfo').textContent));
      assert.deepStrictEqual(await fields(), ['Zug', 'Bewertung', 'Tiefe', 'Zugzeit']);
      assert.deepStrictEqual(await page.locator('#replay .pl em').allTextContents(), ['1', '0']);  // Black is on top and won
      assert(await page.locator('#rtitle').isHidden(), 'no headline repeats the result');
      assert.strictEqual(await page.locator('#ropening').textContent(), '', 'a missing opening is not mentioned');
      assert.strictEqual(await page.locator('#rpgn a').count(), 2);
      for (const id of ['#reval', '#rclock', '#rmovebox']) assert(await page.locator(id).isVisible(), id);
      const side = await box('#replay .side1'), figures = await box('#rinfo');
      for (const id of ['#rtop', '#rboard', '#rbottom', '#first', '#last', '#rmaterial']) {
        const b = await box(id);
        assert(b.x >= side.x - 1 && b.x + b.width <= side.x + side.width + 1, `${id} in the block of the board`);
      }
      assert(side.width <= 441, `board block ${side.width}`);
      const top = await box('#rtop'), squares = await box('#rboard');
      assert(Math.abs(squares.y - top.y - top.height) < 1, 'no gap between player and board');
      assert((await box('#first')).y >= (await box('#rbottom')).y, 'buttons below the board');
      if (width > 820) {
        assert(figures.x >= side.x + side.width, 'figures beside the board');
        const head = await box('#replay h2'), source = await box('#source');
        assert(Math.abs(head.y + head.height / 2 - source.y - source.height / 2) < 4, 'source in the line of the heading');
      } else assert(figures.y >= side.y + side.height, 'one below the other');
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      assert(wide <= width, `page ${wide} wide at ${width}`);
      await page.click('#first');
      assert(/Anfangsstellung/.test(await page.textContent('#rinfo')));
      if (process.env.SHOT) await page.locator('#replay').screenshot({ path: `${process.env.SHOT}-chess-${width}.png` });

      // the switch chess / Go of the page
      await page.evaluate(() => localStorage.setItem('game', 'go'));
      await page.reload();
      await pick('runs/go');
      await page.waitForFunction(() => /D4/.test(document.querySelector('#rinfo').textContent));
      assert.deepStrictEqual(await fields(), ['Zug', 'Sieg Schwarz', 'Zugzeit', 'Brett']);
      assert.deepStrictEqual(await page.locator('#replay .pl em').allTextContents(), ['Sieg durch Aufgabe', '']);
      assert(/Gefangene Steine: Schwarz 2, Weiß 1/.test(await page.textContent('#rmaterial')));
      assert(/Gewinnwahrscheinlichkeit/.test(await page.textContent('#reval header')));
      for (const id of ['#reval', '#rclock', '#rmovebox']) assert(await page.locator(id).isVisible(), 'Go ' + id);
      assert(await page.evaluate(() => document.documentElement.scrollWidth) <= width, `Go page too wide at ${width}`);
      if (process.env.SHOT) await page.locator('#replay').screenshot({ path: `${process.env.SHOT}-go-${width}.png` });
      await pick('runs/empty');  // a Go match without a finished game shows an empty board (ME-1099)
      await page.waitForFunction(() => /Noch keine beendete Partie/.test(document.querySelector('#rtitle').textContent));
      assert(await page.locator('#offline').isHidden(), 'no message of a lost connection');
      assert.deepStrictEqual(errors, []);
      await page.context().close();
    }
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e.message); process.exit(1); });
