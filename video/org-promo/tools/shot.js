/* 抽帧视觉自检：node tools/shot.js [outDir] [t1 t2 ...] */
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';

const CHROME = process.env.CHROME ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const URL = process.env.URL || 'http://127.0.0.1:8788/';
const outDir = process.argv[2] || 'preview';
const times = process.argv.slice(3).map(Number);
const list = times.length ? times : [2, 10, 20, 28, 40, 56, 72, 88, 103, 118, 128, 142, 160, 178, 198, 224, 244, 252];
fs.mkdirSync(outDir, { recursive: true });

const browser = await chromium.launch({
  executablePath: CHROME,
  args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--no-proxy-server',
         '--force-color-profile=srgb', '--hide-scrollbars'],
});
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.error('PAGE EXCEPTION', e.message));
page.on('console', (m) => { if (m.type() === 'error') console.log('PAGE ERROR', m.text()); });
await page.goto(`${URL}?render=1&t=0`, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__animReady === true, { timeout: 30000 });
for (const t of list) {
  await page.evaluate((tt) => window.__anim.seek(tt), t);
  await page.waitForTimeout(120);
  const file = path.join(outDir, `t${String(t.toFixed(1)).padStart(5, '0')}.png`);
  await page.screenshot({ path: file });
  const st = await page.evaluate(() => ({
    scene: document.querySelector('.scene.active')?.dataset.id,
    clock: `${window.__anim.time.toFixed(2)}/${window.__anim.duration}`,
    cap: document.getElementById('capInner').textContent.trim().slice(0, 40),
  }));
  console.log(`t=${t.toFixed(1)} ${st.scene} ${st.clock} | ${st.cap} -> ${file}`);
}
await browser.close();
