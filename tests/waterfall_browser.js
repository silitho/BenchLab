// WATCH-73 in the browser: the progress of the engine as one bar per test (ME-1092).
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');

const row = (i, elo, verdict, title) => ({ id: 'sprt/t' + i, title, date: 1798000000 + i * 86400, games: 1000 * (i + 1), elo, error: 4, verdict });
const progress = [row(0, 2, 'angenommen', 'A'), row(1, -3.1, 'abgelehnt', 'B'), row(2, 19.5, 'angenommen', 'C'), row(3, 66.6, 'angenommen', 'D'),
  row(4, 1, null, 'E'), row(5, 2.2, 'angenommen', 'SPRT niedrigere Lazy-Schwelle 400 (ME-446)')];
const long = Array.from({ length: 13 }, (_, i) => row(i, 1, 'angenommen', 'N' + i));
const state = rows => ({ time: 1e9, go: [], events: [], health: [], opponents: [], runs: [], progress: rows, present: { chess: true, go: false },
  ratings: { anchor: 'base', white_score: 52, draw_ratio: 66, players: [{ name: 'new', rating: 10, error: 5, games: 100, percent: 52, cfs: 90 }, { name: 'base', rating: 0, games: 100, percent: 48 }] },
  queue: { editable: false, auto: { active: false }, items: [], total: { items: 0, unknown: 0, remaining_minutes: 0, total_minutes: 0, end: null } } });

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [390, 1200]) for (const rows of [progress, long]) {
      const page = await (await browser.newContext({ viewport: { width, height: 900 }, colorScheme: 'dark' })).newPage(), errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('http://benchlab/**', route => {
        const name = new URL(route.request().url()).pathname.slice(1) || 'index.html';
        if (name === 'api/state') return route.fulfill({ contentType: 'application/json', body: JSON.stringify(state(rows)) });
        const file = path.join(STATIC, name);
        if (name.startsWith('api/') || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
        const type = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' }[path.extname(file)] || 'text/html';
        return route.fulfill({ contentType: type, body: fs.readFileSync(file) });
      });
      await page.goto('http://benchlab/?lang=de#results');
      await page.locator('#progress .water').waitFor();
      // the lines from top to bottom, as they are seen
      const seen = await page.locator('#progress .wlist .wrow').evaluateAll(all => all.sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top)
        .map(r => [r.querySelector('.wname').firstChild.textContent, r.className.split(' ')[1], r.querySelector('em')?.textContent ?? '']));
      const head = await page.locator('#progress > p.strong').textContent(), total = await page.locator('#progress .wsum .wvalue').textContent();
      if (rows === progress) {
        assert.equal(head, '+90 Elo aus 4 angenommenen von 6 SPRT-Tests');
        assert.deepEqual(seen, [['A', 'gain', '2'], ['B', 'rejected', ''], ['C', 'gain', '22'], ['D', 'gain', '88'], ['E', 'open', ''],
          ['SPRT niedrigere Lazy-Schwelle 400 (ME-446)', 'gain', '90']]);
        assert.equal(total, '+90');
      } else {
        // a long list shows the newest ten; the total counts all
        assert.deepEqual(seen.map(r => r[0]), long.slice(3).map(r => r.title));
        assert.equal(total, '+13');
      }
      // WATCH-61: chart, key, note and rating list do not touch each other
      const gaps = await page.locator('#progress > *').evaluateAll(all => all.slice(1).map((e, i) => Math.round(e.getBoundingClientRect().top - all[i].getBoundingClientRect().bottom)));
      assert(gaps.length >= 4 && gaps.every(g => g >= 12), 'gaps ' + gaps);
      // the rating list has its error bars
      assert((await page.locator('#progress .moves .range').first().boundingBox())?.width > 10, 'error bar');
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no sideways scrolling');
      if (process.env.SHOTS && rows === progress) await page.locator('#progresssec').screenshot({ path: `${process.env.SHOTS}/water-${width}.png` });
      assert.deepEqual(errors, []);
      await page.context().close();
    }
    console.log('PASS WATCH-73');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exit(1); });
