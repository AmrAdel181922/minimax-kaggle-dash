// usage: node read_page.js <url> [out.png]  -> prints visible text of a JS-rendered page
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 1800 } });
  await p.goto(process.argv[2], { waitUntil: 'networkidle', timeout: 60000 }).catch(e => console.error('goto:', e.message));
  await p.waitForTimeout(4000);
  const t = await p.evaluate(() => document.body.innerText);
  console.log(t.slice(0, 12000));
  if (process.argv[3]) await p.screenshot({ path: process.argv[3], fullPage: true });
  await b.close();
})();
