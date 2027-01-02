// WATCH-70 and WATCH-71 in the browser: the verdict stands in its own box, the blocks below are framed (ME-1090).
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');

const run = (id, elo, more = {}) => ({ id, title: id, text: 'SlowMover 90 against 100.', engines: ['new', 'base'], new: 'new', base: 'base',
  running: true, live: [], finished: [], history: { llr: [] }, problems: { checked: true, list: [] }, total: 3000, played: 400, search: [],
  stats: { games: 400, wins: 100, draws: 200, losses: 100, elo, error: 5, los: 50, nelo: null, penta: [6, 38, 118, 41, 3] },
  pace: { end: 1e9 + 3600, remaining_minutes: 60, per_minute: 10 }, ...more });
const sprt = llr => ({ llr, lower: -2.94, upper: 2.94, elo0: 0, elo1: 5 });
const goRun = (id, running) => ({ id, title: id, size: 9, komi: 7, rules: 'chinese', engines: ['new', 'old'], running, verdict: null, duel: null, sprt: null,
  played: running ? 1 : 4, total: 4, curve: [], problems: [], live: [], recent: [], players: [] });
const state = { time: 1e9, go: [goRun('go/running', true), goRun('go/finished', false)], events: [], health: [], opponents: [], present: { chess: true, go: false },
  queue: { editable: false, auto: { active: false }, items: [], total: { items: 0, unknown: 0, remaining_minutes: 0, total_minutes: 0, end: null } },
  runs: [run('sprt/weaker', -12), run('sprt/stronger', 12), run('sprt/even', 1), run('sprt/passed', 12, { sprt: sprt(3), running: true })] };

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [390, 1200]) {
      const page = await (await browser.newContext({ viewport: { width, height: 900 }, colorScheme: 'dark' })).newPage(), errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('http://benchlab/**', route => {
        const name = new URL(route.request().url()).pathname.slice(1) || 'index.html';
        if (name === 'api/state') return route.fulfill({ contentType: 'application/json', body: JSON.stringify(state) });
        const file = path.join(STATIC, name);
        if (name.startsWith('api/') || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
        const type = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' }[path.extname(file)] || 'text/html';
        return route.fulfill({ contentType: type, body: fs.readFileSync(file) });
      });
      await page.goto('http://benchlab/?lang=de#now');
      await page.locator('#runs .verdict').first().waitFor();
      const boxes = await page.locator('#runs .verdict').evaluateAll(all => all.map(b =>
        [b.className, b.querySelector('.head b').textContent, b.querySelector('.badge')?.textContent, !!b.querySelector('.end')]));
      assert.deepEqual(boxes, [
        ['verdict down', '▼ „new“ ist schwächer', 'Zwischenstand', true],
        ['verdict up', '▲ „new“ ist stärker', 'Zwischenstand', true],
        ['verdict', 'Noch kein sicherer Unterschied', 'Zwischenstand', true],
        ['verdict up', '▲ Die Änderung ist angenommen', 'Entschieden', true],
        ['verdict', 'Der Lauf geht weiter', 'Zwischenstand', false]]);
      assert.deepEqual(await page.locator('#runs .progress span').allTextContents(), ['1 von 4 Partien']);
      await page.locator('#finished details').evaluateAll(all => all.forEach(d => { d.open = true; }));
      await page.locator('#finished article').first().waitFor({ state: 'attached' });
      assert.equal(await page.locator('#finished .llr').count(), 0, 'no bar on a finished match');
      const blocks = await page.locator('#runs article').first().locator('.sec').evaluateAll(all => all.map(b =>
        [b.firstElementChild.textContent, getComputedStyle(b).borderTopWidth]));
      assert.deepEqual(blocks, [['Partiepaare206 Paare · Punkte für „new“', '1px'], ['✓', '1px'], ['Laufende Partien0', '1px']]);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no sideways scrolling');
      if (process.env.SHOTS) await page.locator('#runs article').first().screenshot({ path: `${process.env.SHOTS}/run-${width}.png` });
      assert.deepEqual(errors, []);
      await page.context().close();
    }
    console.log('PASS WATCH-70 WATCH-71 WATCH-72');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exit(1); });
