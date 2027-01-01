// WATCH-55 in the browser: the results against other engines as a table, on both pages, wide and narrow.
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');

const row = (opponent, elo, error, wins, draws, losses, version, date) =>
  ({ opponent, elo, error, date, score: 100 * (wins + draws / 2) / (wins + draws + losses), games: wins + draws + losses, wins, draws, losses, version });
const opponents = [
  row('Level 1.0', -16, 40, 65, 61, 74, 'Mine 0.3 UCI_LimitStrength=true UCI_Elo=2600', 1798700000),
  row('Weak 2.0', 413, 68, 170, 26, 4, 'Mine 0.3', 1798800000),
  row('Strong 3.0', -200, 50, 10, 20, 70, 'Mine 0.4 NpsLimit=57000', 1798900000),
  row('Never 4.0', null, null, 4, 0, 0, 'Mine 0.4', 1799000000),
];

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [address, width] of [['/?lang=de#results', 1280], ['/?lang=de#results', 390], ['dashboard?lang=de#opponents', 1280], ['dashboard?lang=de#opponents', 390]]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } }), errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('http://benchlab/**', route => {
        const name = new URL(route.request().url()).pathname.replace(/^\/+/, '') || 'index.html';
        if (name === 'api/state') return route.fulfill({ contentType: 'application/json',
          body: JSON.stringify({ runs: [], go: [], events: [], health: [], present: ['chess'], opponents }) });
        const file = path.join(STATIC, name === 'dashboard' ? 'dashboard.html' : name);
        if (name.startsWith('api/') || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
        const type = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' }[path.extname(file)] || 'text/html';
        return route.fulfill({ contentType: type, body: fs.readFileSync(file) });
      });
      await page.goto('http://benchlab/' + address.replace(/^\//, ''));
      if (!address.startsWith('dashboard')) await page.click('#restabs [data-tab=opponents]');
      await page.locator('.ot table').waitFor({ timeout: 5000 }).catch(e => { console.log(errors); throw e });
      const names = await page.locator('.ot strong').allInnerTexts();
      assert.deepEqual(names, ['Level 1.0', 'Never 4.0', 'Strong 3.0', 'Weak 2.0'], 'by name, as the cards (WATCH-53)');
      const verdicts = await page.locator('.ot-elo').evaluateAll(all => all.map(e => e.className.split(' ')[1]));
      assert.deepEqual(verdicts, ['even', 'even', 'minus', 'plus']);
      assert.deepEqual(await page.locator('.ot-elo').allInnerTexts(), ['−16', '–', '−200', '+413']);
      assert.equal(await page.locator('.ot-axis .dot').count(), 3, 'no dot without an Elo');
      assert((await page.locator('.ot-scale').textContent()).includes('−300 · 0 · +500'));
      assert.deepEqual(await page.locator('.ot-tag').allInnerTexts(), ['selbst auf UCI_Elo 2600 begrenzt', 'NpsLimit 57000']);
      const wide = await page.evaluate(() => { const t = document.querySelector('.ot'); return [t.scrollWidth - t.clientWidth, document.documentElement.scrollWidth - innerWidth]; });
      assert(wide[0] <= 0 && wide[1] <= 0, `${address} ${width} too wide: ${wide}`);
      assert.deepEqual(errors, []);
      if (process.env.SHOT) await page.locator('.ot').screenshot({ path: `${process.env.SHOT}-${address.startsWith('dashboard') ? 'dash' : 'page'}-${width}.png` });
      await page.close();
    }
    console.log('ok');
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1) });
