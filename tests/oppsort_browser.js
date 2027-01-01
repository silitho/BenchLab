// WATCH-53 in the browser: the order of the opponent cards for each choice, kept after reloading.
const { chromium } = require('playwright');
const assert = require('assert'), fs = require('fs'), path = require('path');
const STATIC = path.join(__dirname, '..', 'watch', 'static');

const row = (opponent, elo, date) => ({ opponent, elo, date, id: 't' + date, error: 10, score: 50, games: 2, wins: 1, draws: 0, losses: 1, version: 'new 1.0' });
// The latest match counts: Bravo was weak at first and is the strongest now
const opponents = [row('Bravo', 300, 100), row('Alpha', 50, 400), row('Delta', null, 200), row('Charlie', 120, 300), row('Bravo', -20, 350)];
const ORDER = {
  name: ['Alpha', 'Bravo', 'Charlie', 'Delta'], strong: ['Bravo', 'Alpha', 'Charlie', 'Delta'],
  weak: ['Charlie', 'Alpha', 'Bravo', 'Delta'], recent: ['Alpha', 'Bravo', 'Charlie', 'Delta'],
};

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 900 } }), errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('http://benchlab/**', route => {
      const name = new URL(route.request().url()).pathname.slice(1) || 'index.html';
      if (name === 'api/state') return route.fulfill({ contentType: 'application/json',
        body: JSON.stringify({ runs: [], go: [], events: [], health: [], present: ['chess'], opponents }) });
      const file = path.join(STATIC, name === 'dashboard' ? 'dashboard.html' : name);
      if (name.startsWith('api/') || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
      const type = { '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' }[path.extname(file)] || 'text/html';
      return route.fulfill({ contentType: type, body: fs.readFileSync(file) });
    });
    const open = async () => {
      await page.goto('about:blank');
      await page.goto('http://benchlab/?lang=de#results');
      await page.click('#restabs [data-tab=opponents]');
      await page.locator('.oppcard').first().waitFor({ timeout: 5000 }).catch(e => { console.log(errors); throw e });
    };
    const names = () => page.locator('.oppcard h3').allInnerTexts();
    // The table follows the cards, newest match first within an opponent; "newest first" goes purely by date
    const listed = () => page.locator('.ot tr td.ot-name strong').allInnerTexts();
    const inTable = value => value === 'recent' ? ['Alpha', 'Bravo', 'Charlie', 'Delta', 'Bravo']
      : ORDER[value].flatMap(n => n === 'Bravo' ? [n, n] : [n]);
    await open();
    assert.deepEqual(await names(), ORDER.name, 'name is preset');
    assert.deepEqual(await listed(), inTable('name'), 'table by name');
    for (const [value, label] of [['strong', 'Stärkste zuerst'], ['weak', 'Schwächste zuerst'], ['recent', 'Neueste zuerst'], ['strong', 'Stärkste zuerst']]) {
      await page.click(`#oppsorts button[value=${value}]`);
      assert.deepEqual(await names(), ORDER[value], value);
      assert.deepEqual(await listed(), inTable(value), 'table ' + value);
      assert.equal(await page.locator('#oppsorts [aria-pressed=true]').innerText(), label);
    }
    await open();
    assert.deepEqual(await names(), ORDER.strong, 'the choice is kept');
    // The dashboard shows the same cards in the same, remembered order, and changes it
    const tiles = () => page.locator('.oppcard h3').allInnerTexts();
    await page.goto('http://benchlab/dashboard?lang=de#opponents');
    await page.locator('.oppsort').waitFor({ timeout: 5000 }).catch(e => { console.log(errors); throw e });
    assert.deepEqual(await tiles(), ORDER.strong, 'the dashboard takes the choice over');
    for (const value of ['weak', 'recent', 'name', 'strong']) {
      await page.click(`.oppsort button[value=${value}]`);
      assert.deepEqual(await tiles(), ORDER[value], 'dashboard ' + value);
      assert.deepEqual(await listed(), inTable(value), 'dashboard table ' + value);
    }
    await page.reload();
    await page.locator('.oppsort').waitFor();
    assert.deepEqual(await tiles(), ORDER.strong, 'kept on the dashboard');
    if (process.env.DSHOT) await page.screenshot({ path: process.env.DSHOT });
    await open();
    // WATCH-54: the card of an opponent with two matches, and of one with a single match
    const bravo = page.locator('.oppcard', { hasText: 'Bravo' }), alpha = page.locator('.oppcard', { hasText: 'Alpha' });
    assert.equal(await bravo.locator('.oppelo.minus b').innerText(), '\u221220');
    assert((await bravo.locator('.opppill.minus').innerText()).includes('320'), 'change since the match before');
    assert.equal(await bravo.locator('.opprow:not(.scale)').count(), 2);
    assert.equal(await alpha.locator('.opppill').innerText(), 'erste Messung');
    assert.equal(await alpha.locator('.oppelo.plus').count(), 1);
    assert.equal(await page.locator('.oppcard', { hasText: 'Delta' }).locator('.oppaxis .dot').count(), 0, 'no dot without an Elo');
    assert((await alpha.locator('a.opprow').getAttribute('href')).includes('test=t'), 'a line opens its test');
    // ME-1062: matches with different settings of the own engine are not compared
    await page.evaluate(([a, b]) => document.body.append(
      oppCard('Echo', [a, b], { T: de => de, locale: 'de-DE' })),
      [row('Echo', 100, 1), { ...row('Echo', 10, 2), version: 'new 1.0 NpsLimit=5' }]);
    assert.equal(await page.locator('.oppcard', { hasText: 'Echo' }).locator('.opppill').innerText(), 'neue Einstellungen');
    assert.deepEqual(errors, []);
    await page.locator('#oppsort').scrollIntoViewIfNeeded();
    if (process.env.WIDE) { await page.setViewportSize({ width: 1100, height: 600 }); await page.locator('#oppsort').evaluate(e => e.scrollIntoView()); }
    await page.screenshot({ path: process.env.SHOT || '/tmp/oppsort.png' });
    console.log('ok');
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1) });
