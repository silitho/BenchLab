// TOURN-11 in the browser: the "?" behind SB, for each kind of tournament, in both languages and on a phone.
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');

const player = name => ({ id: name, name, games: 2, points: 1, wins: 1, draws: 0, losses: 1, score: 50, sb: 1, buchholz: 2 });
const players = ['A', 'B', 'C'].map(player);
const data = (kind, drawn) => ({ list: [{ id: 't', title: 'Cup', game: 'chess', running: true }], present: ['chess'], tournament: {
  id: 't', title: 'Cup', game: 'chess', kind, running: true, played: drawn, total: 100, planned: 3, done: false, now: [], games: [],
  players, table: players, rounds: [{ r: 1, matches: [] }], cells: players.map(() => players.map(() => null)) } });

(async () => {
  const browser = await chromium.launch();
  try {
    for (const [lang, width, kind, first] of [
      ['de', 1100, 'roundrobin', 'Entscheidet bei Punktgleichstand.'],
      ['en', 1100, 'swiss', 'Decides when points and Buchholz are level.'],
      ['de', 390, 'gauntlet', 'Zusatzwertung, hier ohne Einfluss auf die Reihenfolge.']]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } }), errors = [];
      page.on('pageerror', e => errors.push(e.message));
      let drawn = 0;
      await page.route('http://benchlab/**', route => {
        const name = new URL(route.request().url()).pathname.slice(1);
        if (name === 'api/tournament') return route.fulfill({ contentType: 'application/json', body: JSON.stringify(data(kind, drawn++)) });
        const file = path.join(STATIC, name === 'tournament' ? 'tournament.html' : name);
        if (!name || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
        const type = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' }[path.extname(file)] || 'text/html';
        return route.fulfill({ contentType: type, body: fs.readFileSync(file) });
      });
      await page.goto('http://benchlab/tournament?lang=' + lang);
      const button = page.locator('.help:visible'), box = page.locator('#helpbox');
      await button.waitFor();
      assert.equal(await button.count(), 1, 'one "?" is visible');
      await button.click();
      assert((await box.innerText()).includes(first), await box.innerText());
      assert((await box.innerText()).includes(lang === 'de' ? 'multipliziert' : 'multiplied'));
      const seen = drawn;
      await page.waitForTimeout(6000);
      assert(drawn > seen && await box.isVisible(), 'stays open when the page is drawn anew');
      const at = await box.boundingBox();
      assert(at.x >= 0 && at.x + at.width <= width, 'inside the window');
      await button.click();
      assert(!await box.isVisible(), 'a second click closes');
      await button.click();
      await page.keyboard.press('Escape');
      assert(!await box.isVisible(), 'Escape closes');
      await button.click();
      await page.mouse.click(2, 600);
      assert(!await box.isVisible(), 'a click elsewhere closes');
      assert.deepEqual(errors, []);
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e.message); process.exit(1); });
