// DASH-20 in the browser: the overview leaves no large empty area, on a desktop, a tablet and a phone.
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');

const day = 86400, now = 1800000000;
const progress = Array.from({ length: 30 }, (_, i) => ({ id: 'sprt/t' + i, title: `SPRT change ${i} (ME-${400 + i})`,
  date: now - (30 - i) * day / 4, verdict: i % 3 ? 'angenommen' : 'abgelehnt', elo: i % 3 ? 4 : -4, error: 3, games: 1000 + i }));
const state = { time: now, progress, versions: [], health: [{ nps: 6960000 }], bayes: [], tuning: [], go: [], go_week: [], bisect: [], present: ['chess'],
  runs: [{ id: 'match/x', title: 'Match against three other engines (ME-968)', running: true, stats: { games: 94 } }],
  strength: { version: '1.0', elo: 3190, error: 17, games: 1200, date: now, opponents: [{ name: 'Other 1.7', rating: 3254 }] },
  machine: { load: [1, 1, 1], cores: { all: 8 }, memory: { used: 2 ** 33, total: 2 ** 34 }, cpu: [{ what: 'engines', percent: 300 }] },
  queue: { items: [{ title: 'SPRT next', state: 'wartet', end: now + 3600 }] } };

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1920, 1243, 1024, 820, 768, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } }), errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('http://benchlab/**', route => {
        const name = new URL(route.request().url()).pathname.slice(1);
        if (name === 'api/state') return route.fulfill({ contentType: 'application/json', body: JSON.stringify(state) });
        const file = path.join(STATIC, name === 'dashboard' ? 'dashboard.html' : name);
        if (!name || name.startsWith('api/') || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
        const type = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' }[path.extname(file)] || 'text/html';
        return route.fulfill({ contentType: type, body: fs.readFileSync(file) });
      });
      await page.goto('http://benchlab/dashboard?lang=de');
      await page.locator('.tiles.kpi').waitFor();
      const found = await page.evaluate(() => {
        const box = e => e.getBoundingClientRect(), el = document.querySelector('#main'), pad = getComputedStyle(el);
        const main = { left: box(el).left + parseFloat(pad.paddingLeft), right: box(el).right - parseFloat(pad.paddingRight) };
        const rows = {};
        for (const c of document.querySelectorAll('.tiles.kpi>.card')) (rows[Math.round(box(c).top)] ??= []).push(box(c));
        const side = document.querySelector('.cols>.side'), left = [...document.querySelectorAll('.cols>.main>.card')].map(box);
        const items = [...side.querySelectorAll('.events li')], shown = items.filter(li => !li.hidden);
        return { gaps: Object.values(rows).map(r => Math.max(main.right - Math.max(...r.map(b => b.right)), Math.min(...r.map(b => b.left)) - main.left)),
          side: box(side), left, shown: shown.length, rest: box(side).bottom - box(shown.at(-1)).bottom,
          overflow: document.documentElement.scrollWidth - innerWidth };
      });
      const at = `at ${width} px`, wide = width >= 960;
      assert(found.gaps.every(g => g < 2), 'every row of figures is filled ' + at + ': ' + found.gaps);
      assert(found.overflow <= 0, 'no sideways scrolling ' + at);
      if (wide) {
        const bottom = Math.max(...found.left.map(b => b.bottom));
        assert(found.left.every(b => b.right < found.side.left), 'the list stands beside the rest ' + at);
        assert(Math.abs(found.side.bottom - bottom) < 2, 'both columns end together ' + at + ' ' + JSON.stringify([found.side, found.left, found.shown]));
        assert(found.shown >= 8 && found.rest < 120, `the list fills its column ${at}: ${found.shown}, ${found.rest}`);
      } else {
        assert.equal(found.shown, 8, 'eight tests ' + at);
        assert(found.left[0].bottom <= found.side.top && found.side.bottom <= found.left[1].top, 'chart, list, then the rest ' + at);
      }
      assert.deepEqual(errors, []);
      if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/overview-${width}.png`, fullPage: true });
      await page.close();
    }
    console.log('ok');
  } finally { await browser.close(); }
})().catch(e => { console.error(e.message); process.exit(1); });
