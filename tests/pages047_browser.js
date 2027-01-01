// ME-1063 in the browser: buttons only on a paired device, a note instead of an empty tab, the test of
// the other game on "Now", and wide tables on a phone.
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');

const item = { key: 'k', folder: 'sprt/a', title: 'Change A', text: '', state: 'geplant', actions: ['launch', 'delete'], movable: true };
const state = { time: 1e9, runs: [], go: [], events: [], health: [], opponents: [], present: { chess: true, go: false },
  queue: { editable: true, auto: { active: true, paused: false }, items: [item], total: { items: 1, unknown: 1, remaining_minutes: 0, total_minutes: 0, end: null } } };
const measure = { id: 'sprt/a', title: 'A rather long title of a test', version: '0.3.81', date: 1e9, elo: 12.5, error: 8.1, games: 4000, verdict: 'accepted' };

(async () => {
  const browser = await chromium.launch();
  try {
    const open = async (hash, { paired = false, more = {}, trends = { changes: [], strength: [] } } = {}) => {
      const page = await (await browser.newContext({ viewport: { width: 375, height: 800 } })).newPage(), errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('http://benchlab/**', route => {
        const name = new URL(route.request().url()).pathname.slice(1) || 'index.html';
        const json = body => route.fulfill({ contentType: 'application/json', body: JSON.stringify(body) });
        if (name === 'api/state') return json({ ...state, ...more });
        if (name === 'api/trends') return json(trends);
        if (name === 'api/pair') return paired ? json({ possible: true, local: false }) : route.fulfill({ status: 403, body: '' });
        const file = path.join(STATIC, name);
        if (name.startsWith('api/') || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
        const type = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' }[path.extname(file)] || 'text/html';
        return route.fulfill({ contentType: type, body: fs.readFileSync(file) });
      });
      await page.goto('http://benchlab/?lang=de' + hash);
      return { page, done: async () => { assert.deepEqual(errors, []); await page.context().close(); } };
    };
    for (const paired of [false, true]) {
      const { page, done } = await open('#queue', { paired });
      await page.locator('#queue article').waitFor({ state: 'attached' });
      await page.waitForTimeout(500);
      assert.equal(await page.locator('#queue .entrytools button').count() > 0, paired, 'buttons only when paired');
      assert.equal(await page.locator('#pause').evaluate(e => e.hidden), !paired);
      await done();
    }
    {
      const { page, done } = await open('#results', {});
      await page.click('#restabs [data-tab=lichess]');
      await page.locator('#nolichess').waitFor();
      assert((await page.locator('#nolichess').innerText()).includes('Keine Partien eines Lichess-Bots'));
      await page.click('#restabs [data-tab=strength]');
      assert(await page.locator('#nolichess').isHidden());
      await done();
    }
    {
      const go = { id: 'go/a', title: 'Go A', running: true, players: [], live: [], recent: [], problems: [], curve: [] };
      const { page, done } = await open('#now', { more: { present: { chess: true, go: true }, go: [go] } });
      await page.locator('#runs .notice').waitFor();
      assert((await page.locator('#runs .notice').innerText()).includes('Go-Test'));
      await done();
    }
    {
      const game = { n: 0, white: 'new', black: 'base', result: '1-0', how: 'mate', moves: 40, opening: 'Open Game' };
      const run = { id: 'sprt/a', title: 'Change A', running: false, engines: ['new', 'base'], stats: { games: 1, wdl: [1, 0, 0] }, finished: [], names: {} };
      const { page, done } = await open('#games', { more: { sources: [{ id: 'sprt/a', title: 'Change A' }] } });
      await page.route('**/api/run?*', r => r.fulfill({ json: run }));
      await page.route('**/api/games?*', r => r.fulfill({ json: { games: [game] } }));
      await page.setViewportSize({ width: 1100, height: 800 });
      await page.locator('#loadgames').click();
      const link = page.locator('#gametable button.link');
      await link.waitFor();
      const [top, other] = await link.evaluate(b => { const range = n => { const r = document.createRange(); r.selectNodeContents(n); return r.getBoundingClientRect().top; };
        return [range(b), range(b.closest('tr').children[1])]; });
      assert(Math.abs(top - other) <= 2, `the number stands in its line: ${top} and ${other}`);
      await done();
    }
    {
      const { page, done } = await open('#results', { trends: { changes: [measure], strength: [] } });
      const cell = page.locator('#measures td[data-label="Elo (95 %)"]');
      await cell.waitFor();
      assert(await cell.evaluate(e => e.getBoundingClientRect().right <= innerWidth && getComputedStyle(e).display === 'block'), 'the Elo is on the screen');
      assert(await page.locator('#measures .scroll').evaluate(e => e.scrollWidth <= e.clientWidth), 'nothing cut off');
      await done();
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exit(1); });
