// SPEC WATCH-11: the spectator page in the browser, on the made-up test folder of watch_page_test.py.
const { spawn } = require('child_process');
const { chromium } = require('playwright');
const [helper, project, work] = process.argv.slice(2);
// Everything that is specific to this project's page
const TITLE = 'Good change', OFFLINE = /Keine Verbindung/;

const check = (name, ok, detail = '') => console.log(ok ? `PASS ${name}` : `FAIL ${name} | ${String(detail).slice(0, 200)}`);

(async () => {
  const server = spawn('python3', ['-B', helper, project, work, '--serve'], { stdio: ['pipe', 'pipe', 'inherit'] });
  const base = await new Promise(done => server.stdout.once('data', d => done(String(d).trim())));
  const browser = await chromium.launch(), errors = [], hosts = new Set();
  try {
    const page = await (await browser.newContext({locale: 'de-DE',  viewport: { width: 1200, height: 900 } })).newPage();
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => hosts.add(new URL(r.url()).hostname));
    await page.goto(base);
    const run = page.locator('#runs article', { hasText: TITLE });
    await run.waitFor({ timeout: 20000 });
    check('WATCH-11 match with title and number of games', /Partien\s*4/.test(await run.textContent()), await run.textContent());
    check('WATCH-11 warning of a time forfeit', await page.locator('#runs [role=alert]').count() > 0);
    check('WATCH-11 queue', await page.locator('#queue li', { hasText: 'By hand' }).count() === 1);
    await run.getByRole('button', { name: /beendete Partie/ }).click();
    await page.waitForFunction(() => document.querySelectorAll('#rmoves li, #rmoves button').length > 0, null, { timeout: 20000 });
    check('WATCH-11 replay', await page.locator('#rboard use').count() === 32, await page.locator('#rboard use').count());
    await page.click('#first');
    check('WATCH-11 back to the start', /Anfangsstellung/.test(await page.textContent('#rinfo')));
    await page.click('#bigopen');
    check('WATCH-11 big screen opens', await page.isVisible('#big'));
    await page.click('#bigclose');
    check('WATCH-11 big screen closes', await page.isHidden('#big'));
    check('WATCH-01 the page asks only its own server', [...hosts].join() === '127.0.0.1', [...hosts]);
    check('WATCH-11 no script errors', errors.length === 0, errors);
    const en = await (await browser.newContext({ locale: 'en-US', viewport: { width: 1200, height: 900 } })).newPage();
    en.on('pageerror', e => errors.push(e.message));
    await en.goto(base);
    await en.locator('#runs article', { hasText: TITLE }).waitFor({ timeout: 20000 });
    await en.locator('#runs details summary').first().click();
    const text = await en.evaluate(() => document.body.innerText);
    check('WATCH-12 English browser gets English', /Test games/.test(text) && /Games\s*4/.test(text) && /Time control/i.test(text), text);
    const german = text.match(/Partie|Schwarz|Weiß|Warteschlange|Bedenkzeit|verfügbar|Zeitüberschreitung/g);
    check('WATCH-12 no German left on the English page', !german, german);
    check('WATCH-12 one language only in the page, marked for the browser', await en.evaluate(() => document.documentElement.lang === 'en' && !document.querySelector('body [lang]:not([lang=en])')));
    check('WATCH-12 names and moves are not translated', await en.evaluate(() => !!document.querySelector('#rmoves[translate=no]') && [...document.querySelectorAll('#runs .pl b')].every(e => e.getAttribute('translate') === 'no')));
    const fr = await (await browser.newContext({ locale: 'fr-FR' })).newPage();
    await fr.goto(base);
    await fr.locator('#runs article', { hasText: TITLE }).waitFor({ timeout: 20000 });
    check('WATCH-12 other browser languages get English', await fr.getAttribute('html', 'lang') === 'en' && /Test games/.test(await fr.evaluate(() => document.body.innerText)));
    await fr.close();
    await en.click('#lang');
    await en.locator('#runs article', { hasText: TITLE }).waitFor({ timeout: 20000 });
    check('WATCH-12 the button changes the language', /Testpartien/.test(await en.evaluate(() => document.body.innerText)));
    await en.goto(base);
    await en.locator('#runs article', { hasText: TITLE }).waitFor({ timeout: 20000 });
    check('WATCH-12 the choice is remembered', await en.getAttribute('html', 'lang') === 'de');
    await en.close();
    const dash = await (await browser.newContext({ locale: 'en-US' })).newPage();
    dash.on('pageerror', e => errors.push(e.message));
    await dash.goto(base + 'dashboard');
    await dash.getByRole('button', { name: 'Games', exact: true }).or(dash.getByRole('tab', { name: 'Games', exact: true })).or(dash.getByRole('link', { name: 'Games', exact: true })).first().click();
    await dash.locator('.filters select').nth(2).waitFor({ timeout: 20000 });
    for (const [label, value] of [['Result', 'win'], ['Result', 'loss'], ['Seen from', null], ['Ending', null]]) {
      const box = dash.getByLabel(label, { exact: true });
      await box.selectOption(value ?? { index: 1 });
      check(`DASH-08 the filter "${label}" keeps its choice`, value == null || await box.inputValue() === value);
    }
    check('DASH-08 filters without script errors', errors.length === 0, errors);
    await dash.close();
    server.stdin.end();
    await page.locator('#offline').waitFor({ state: 'visible', timeout: 20000 });
    check('WATCH-11 server gone is reported', OFFLINE.test(await page.textContent('#offline')));
  } catch (e) {
    check('WATCH-11 browser test', false, e.message + ' ' + errors);
  } finally {
    await browser.close();
    server.kill();
  }
})();
