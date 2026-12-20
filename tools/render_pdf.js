const path = require('node:path');
const puppeteer = require(process.env.PUPPETEER_MODULE || 'C:/Users/baroo/node_modules/puppeteer');

(async () => {
  const [htmlArg, pdfArg, footerText] = process.argv.slice(2);
  const htmlPath = path.resolve(htmlArg);
  const pdfPath = path.resolve(pdfArg);
  const footer = footerText || 'CMP307 Database Management Systems';
  const browser = await puppeteer.launch({
    headless: true,
    executablePath: process.env.CHROME_PATH || 'C:/Users/baroo/AppData/Local/ms-playwright/chromium-1234/chrome-win64/chrome.exe',
    args: ['--no-sandbox', '--disable-gpu'],
  });
  const page = await browser.newPage();
  const url = 'file:///' + htmlPath.replace(/\\/g, '/');
  await page.goto(url, { waitUntil: 'networkidle0' });
  await page.pdf({
    path: pdfPath,
    format: 'A4',
    printBackground: true,
    displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: `<div style="width:100%;font-family:Arial,sans-serif;font-size:8px;color:#697786;padding:0 17mm;display:flex;justify-content:space-between;"><span>${footer}</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>`,
    margin: { top: '18mm', bottom: '18mm', left: '17mm', right: '17mm' },
  });
  await browser.close();
  console.log('PDF written', pdfPath);
})();
