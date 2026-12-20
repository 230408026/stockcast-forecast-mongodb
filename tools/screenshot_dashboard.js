const path = require('node:path');
const puppeteer = require(process.env.PUPPETEER_MODULE || 'C:/Users/baroo/node_modules/puppeteer');

(async () => {
  const out = path.resolve(__dirname, '..', 'docs', 'dashboard.png');
  const browser = await puppeteer.launch({
    headless: true,
    executablePath: process.env.CHROME_PATH || 'C:/Users/baroo/AppData/Local/ms-playwright/chromium-1234/chrome-win64/chrome.exe',
    args: ['--no-sandbox', '--disable-gpu'],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1260, height: 1050, deviceScaleFactor: 1 });
  await page.goto(process.env.APP_URL || 'http://127.0.0.1:8061/', { waitUntil: 'networkidle0' });
  await page.screenshot({ path: out, fullPage: true });
  await browser.close();
  console.log('screenshot written', out);
})();
