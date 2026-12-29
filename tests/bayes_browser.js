// PAGE-6 in the browser: the Now view names a running optimization and its progress.
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await (await browser.newContext({ locale: 'en-US' })).newPage(), errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(process.argv[2]);
    await page.locator('#runs section').waitFor({ timeout: 20000 });
    console.log(JSON.stringify({ title: await page.locator('#runs section h2').innerText(),
      text: await page.locator('#runs section p').innerText(), errors }));
  } finally { await browser.close(); }
})();
