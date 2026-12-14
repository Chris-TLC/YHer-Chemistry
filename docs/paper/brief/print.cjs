// Print without a server. A material font or layout change should fail visibly.
const { chromium } = require('playwright');
const { mkdirSync } = require('node:fs');
const { join, resolve } = require('node:path');
const { pathToFileURL } = require('node:url');

(async () => {
  const out = resolve(__dirname, '../../pages/paper');
  mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN });
  try {
    for (const lang of ['zh', 'en']) {
      const page = await browser.newPage({ offline: true });
      await page.emulateMedia({ media: 'print' });
      await page.goto(pathToFileURL(join(__dirname, `${lang}.html`)).href);
      const gaps = await page.evaluate(async () => {
        await document.fonts.ready;
        return Array.from(document.querySelectorAll('section'), section => {
          const footer = section.querySelector('footer');
          return Math.round(footer.getBoundingClientRect().top - footer.previousElementSibling.getBoundingClientRect().bottom);
        });
      });
      console.log(lang, 'space above page footers (px):', gaps);
      if (gaps.length !== 3 || gaps.some(gap => gap < 10)) throw Error('Review page layout before printing');
      await page.pdf({ path: join(out, `YHer-Chemistry-${lang}.pdf`), preferCSSPageSize: true, printBackground: true, tagged: true });
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
