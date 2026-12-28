/* 逐帧确定性渲染：window.__anim.seek(t) -> JPEG。
   支持 START/END 分片，多进程并行写同一 frames/ 互不冲突。 */
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';

const CHROME = process.env.CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const URL = process.env.URL || 'http://127.0.0.1:8791/';
const FPS = Number(process.env.FPS || 30);
const DURATION = Number(process.env.DURATION || 176.79);
const OUT = process.env.OUT || path.resolve('frames');
const START = Number(process.env.START || 0);
const END = Number(process.env.END || DURATION);
const QUALITY = Number(process.env.QUALITY || 90);
fs.mkdirSync(OUT, { recursive: true });

if (!fs.existsSync(CHROME)) throw new Error(`Chromium not found: ${CHROME}`);

const total = Math.round((END - START) * FPS);
const browser = await chromium.launch({
  executablePath: CHROME,
  args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--no-proxy-server',
         '--allow-file-access-from-files', '--force-color-profile=srgb', '--hide-scrollbars'],
});
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.error('PAGE ERROR', e.message));
await page.goto(`${URL}?render=1&t=0`, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__animReady === true, { timeout: 30000 });
await page.evaluate(() => document.fonts.ready);

const info = await page.evaluate(() => ({ duration: window.__anim.duration, n: window.__anim.scenes.length }));
console.log(`anim duration=${info.duration} scenes=${info.n} shard=${START}-${END} frames=${total}`);

const t0 = Date.now();
for (let i = 0; i < total; i++) {
  const t = START + i / FPS;
  const num = Math.round(t * FPS);
  const file = path.join(OUT, `f${String(num).padStart(5, '0')}.jpg`);
  if (!process.env.FORCE && fs.existsSync(file) && fs.statSync(file).size > 2000) continue;
  await page.evaluate((tt) => window.__anim.seek(tt), t);
  await page.screenshot({ path: file, type: 'jpeg', quality: QUALITY });
  if (i % 150 === 0) {
    const el = (Date.now() - t0) / 1000;
    const rate = (i + 1) / Math.max(0.001, el);
    console.log(`frame ${i + 1}/${total} t=${t.toFixed(2)} ${rate.toFixed(1)} fps eta ${((total - i) / Math.max(0.1, rate)).toFixed(0)}s`);
  }
}
console.log(`done ${total} frames in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
await browser.close();
