// WATCH-76 in the browser: the LLR curve to its bounds, for chess and Go (ME-1105).
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');

const curve = end => Array.from({ length: 60 }, (_, i) => [2 + i * (end.game - 2) / 59, end.llr * i / 59 + (i % 7 === 3 ? 0.12 : 0) * (i < 59)]);
const sprt = llr => ({ llr, lower: -2.94, upper: 2.94, elo0: 0, elo1: 10 });
const run = (id, llr, game) => ({ id, title: id, text: 'x', engines: ['new', 'base'], new: 'new', base: 'base', running: true, live: [], finished: [],
  history: { llr: curve({ llr, game }), elo: [] }, problems: { checked: true, list: [] }, total: 3000, played: game, search: [], sprt: sprt(llr),
  stats: { games: game, wins: 100, draws: 84, losses: 100, elo: 1, error: 5, los: 50, nelo: 1, nelo_error: 5, penta: [6, 38, 58, 35, 5] },
  pace: { end: 1e9 + 3600, remaining_minutes: 60, per_minute: 10 } });
const go = { id: 'go/a', title: 'Go', size: 13, komi: 7, rules: 'chinese', engines: ['neu', 'alt'], running: true, verdict: null, sprt: sprt(-1.11), played: 284,
  total: 1000, curve: curve({ llr: -1.11, game: 284 }), duel: { llr: -1.11, wins: 125, draws: 0, losses: 159, games: 284, elo: -20, margin: 30, los: .1, pairs: [40, 0, 70, 0, 30] },
  problems: [], live: [], recent: [], players: [] };
const state = { time: 1e9, go: [go], events: [], health: [], opponents: [], present: { chess: true, go: false },
  queue: { editable: false, auto: { active: false }, items: [], total: { items: 0, unknown: 0, remaining_minutes: 0, total_minutes: 0, end: null } },
  runs: [run('sprt/up', 1.47, 40), run('sprt/early', -0.2, 6)] };

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [width, scheme] of [[390, 'dark'], [1200, 'light']]) {
      const page = await (await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme })).newPage(), errors = [];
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
      await page.locator('.llrbox').first().waitFor();
      const seen = await page.locator('.llrbox').evaluateAll(all => all.map(b => {
        const q = s => [...b.querySelectorAll(s)].map(e => e.dataset.v ?? e.textContent);
        // the halves of the curve end at the zero line and together fill the chart
        const chart = b.querySelector('.llr-curve').getBoundingClientRect(), [up, down] = [...b.querySelectorAll('.half polygon')].map(p => p.ownerSVGElement);
        return { head: b.querySelector('.llrhead b').textContent, y: q('.yl'), zones: q('.zname'), now: q('.now'),
          halves: Math.round((+up.getAttribute('height') + +down.getAttribute('height'))),
          fits: [...b.querySelectorAll('span')].every(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; }), height: chart.height, frame: getComputedStyle(b).borderTopWidth };
      }));
      assert.equal(seen.length, 3, 'two chess tests and one Go test');
      for (const s of seen) {
        assert.deepEqual(s.y, ['+2,94', '+1,47', '0', '−1,47', '−2,94'].map(t => t.replace('−', s.y[4][0])));
        assert.deepEqual(s.zones, ['▲ angenommen', '▼ abgelehnt']);
        assert.equal(s.halves, 100);
        assert(s.fits, 'no label outside the window');
        assert.equal(s.height, 300);
        assert.equal(s.frame, '1px');
      }
      assert.deepEqual(seen.map(s => s.head).sort(), ['38 % des Wegs zur Ablehnung', '50 % des Wegs zur Annahme', '7 % des Wegs zur Ablehnung']);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no sideways scrolling');
      if (process.env.SHOTS) {
        let i = 0;
        for (const box of await page.locator('.llrbox').all()) await box.screenshot({ path: `${process.env.SHOTS}/llr-${width}-${i++}.png` });
      }
      // the line under the pointer is a hairline (the label style "mark" of the log must not widen it)
      await page.locator('.llr-curve').first().hover();
      assert.equal(await page.locator('.llr-curve b.mark:not([hidden])').first().evaluate(e => e.getBoundingClientRect().width), 1);
      assert.deepEqual(errors, []);
      await page.context().close();
    }
    console.log('PASS WATCH-76');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exit(1); });
