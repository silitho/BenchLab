// PAGE-8 in the browser: the "?" behind the first heading of SPRT and SPSA, here of an empty test folder.
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');
const EMPTY_GO = { runs: [], progress: [], tuning: [], bayes: [], go: [], go_sources: [], machine: {} };

async function open(page, state, lang, tab) {
  await page.route('http://benchlab/**', route => {
    const name = new URL(route.request().url()).pathname.slice(1);
    if (name === 'api/state') return route.fulfill({ contentType: 'application/json', body: JSON.stringify(state) });
    const file = path.join(STATIC, name === 'dashboard' ? 'dashboard.html' : name);
    if (!name || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
    const type = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' }[path.extname(file)] || 'text/html';
    return route.fulfill({ contentType: type, body: fs.readFileSync(file) });
  });
  await page.goto(`http://benchlab/dashboard?lang=${lang}#${tab}`);
}

(async () => {
  const browser = await chromium.launch();
  try {
    // PAGE-8, PAGE-9: every test has its own, and so have LLR and Elo
    {
      const page = await browser.newPage({ viewport: { width: 1100, height: 900 } }), errors = [];
      page.on('pageerror', e => errors.push(e.message));
      const run = id => ({ id, title: id, running: false, total: 100, pace: {}, history: { llr: [[2, 0.1], [4, 0.2]], moves: [] },
        sprt: { llr: 0.2, lower: -2.94, upper: 2.94, elo0: 0, elo1: 10 },
        stats: { games: 4, wins: 2, draws: 1, losses: 1, elo: 10, error: 20, pentanomial: [0, 0, 1, 1, 0] } });
      await open(page, { ...EMPTY_GO, runs: [run('first'), run('second')], present: ['chess'] }, 'de', 'sprt');
      await page.locator('#main h2 .help').first().waitFor();
      assert.equal(await page.locator('#main h2 .help').count(), 2, 'every test');
      assert.equal(await page.locator('#main .tiles .help').count(), 4, 'LLR and Elo of both');
      const box = page.locator('#helpbox');
      for (const [n, says] of [[0, 'Log-Likelihood-Ratio'], [1, 'geschätzte Spielstärke'], [3, 'geschätzte Spielstärke']]) {
        await page.locator('#main .tiles .help').nth(n).click();
        assert((await box.innerText()).includes(says), await box.innerText());
      }
      assert.deepEqual(errors, []);
      await page.close();
    }
    for (const [lang, width, tab, game, heading, says] of [
      ['de', 1100, 'sprt', 'chess', 'SPRT', 'LLR: der Messwert'], ['en', 390, 'spsa', 'chess', 'SPSA', 'tune many values'],
      ['de', 1100, 'spsa', 'go', 'SPSA', 'viele Werte gleichzeitig']]) {
      const page = await browser.newPage({ viewport: { width, height: 800 } }), errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await open(page, { ...EMPTY_GO, present: [game], go_only: game === 'go' }, lang, tab);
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
