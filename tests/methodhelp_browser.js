// PAGE-8 in the browser: the "?" behind the first heading of SPRT and SPSA, here of an empty test folder.
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');
const EMPTY_GO = { runs: [], progress: [], tuning: [], bayes: [], go: [], go_sources: [], machine: {} };

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [lang, width, tab, game, heading, says] of [
      ['de', 1100, 'sprt', 'chess', 'SPRT', 'LLR: der Messwert'], ['en', 390, 'spsa', 'chess', 'SPSA', 'tune many values'],
      ['de', 1100, 'spsa', 'go', 'SPSA', 'viele Werte gleichzeitig']]) {
      const page = await browser.newPage({ viewport: { width, height: 800 } }), errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('http://benchlab/**', route => {
        const name = new URL(route.request().url()).pathname.slice(1);
        if (name === 'api/state') return route.fulfill({ contentType: 'application/json', body: JSON.stringify({ ...EMPTY_GO, present: [game], go_only: game === 'go' }) });
        const file = path.join(STATIC, name === 'dashboard' ? 'dashboard.html' : name);
        if (!name || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
        const type = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' }[path.extname(file)] || 'text/html';
        return route.fulfill({ contentType: type, body: fs.readFileSync(file) });
      });
      await page.goto(`http://benchlab/dashboard?lang=${lang}#${tab}`);
      const button = page.locator('#main h2 .help'), box = page.locator('#helpbox');
      await button.waitFor();
      assert.equal(await button.count(), 1);
      assert.equal((await page.locator('#main h2').innerText()).replace('?', '').trim(), heading);
      await button.click();
      assert((await box.innerText()).includes(says), await box.innerText());
      const at = await box.boundingBox();
      assert(at.x >= 0 && at.x + at.width <= width, 'inside the window');
      await button.click();
      assert(!await box.isVisible(), 'a second click closes');
      assert.deepEqual(errors, []);
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e.message); process.exit(1); });
