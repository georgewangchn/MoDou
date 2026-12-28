/* 时间轴连续性 + 逐镜激活窗口 + 字幕/时钟自检 */
import { chromium } from 'playwright-core';

const CHROME = process.env.CHROME ||
  `${process.env.HOME}/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing`;
const URL = process.env.URL || 'http://127.0.0.1:8787/';
const browser = await chromium.launch({
  executablePath: CHROME,
  args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--no-proxy-server'],
});
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => { if (m.type() === 'error' && !m.text().includes('404')) errors.push(m.text()); });
await page.goto(`${URL}?render=1&t=0`, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__animReady === true, { timeout: 30000 });

const info = await page.evaluate(() => ({ duration: window.__anim.duration, scenes: window.__anim.scenes }));
console.log('duration', info.duration, 'scenes', info.scenes.length);
let acc = 0;
for (const s of info.scenes) {
  if (Math.abs(s.start - acc) > 0.001) errors.push(`START MISMATCH ${s.id} ${s.start} != ${acc}`);
  acc += s.duration;
}
console.log('sum', acc);

const samples = [];
for (let t = 0; t <= info.duration; t += 0.5) samples.push(+t.toFixed(1));
let clockChanges = 0, prevClock = '';
for (const t of samples) {
  await page.evaluate((tt) => window.__anim.seek(tt), t);
  const st = await page.evaluate(() => {
    const tl = window.__timelineState();
    return {
      active: document.querySelector('.scene.active')?.dataset.id,
      cap: document.getElementById('capInner').textContent.trim(),
      capOp: +getComputedStyle(document.getElementById('captions')).opacity,
      clock: tl.label,
      hud: document.getElementById('hudName').textContent,
    };
  });
  if (!st.active) errors.push(`no active scene at ${t}`);
  if (!st.clock) errors.push(`no clock at ${t}`);
  if (st.clock !== prevClock) { clockChanges++; prevClock = st.clock; }
}
console.log('clock label changes across film:', clockChanges);

// 每镜首/中/尾都要落到自己
for (const s of info.scenes) {
  for (const t of [s.start + 0.4, s.start + s.duration * 0.5, s.start + s.duration - 0.4]) {
    await page.evaluate((tt) => window.__anim.seek(tt), t);
    const id = await page.evaluate(() => document.querySelector('.scene.active')?.dataset.id);
    if (id !== s.id) errors.push(`scene mismatch at ${t}: ${id} != ${s.id}`);
  }
}

// 字幕不得越界到下一镜
const capOverflow = await page.evaluate(() => {
  const bad = [];
  for (const s of window.__anim.scenes) {
    if (!s.cues) bad.push(`${s.id} has no captions`);
    if (s.capMax > s.duration + 0.001) bad.push(`${s.id} capMax=${s.capMax} > ${s.duration}`);
  }
  return bad;
});
console.log('caption overflow:', capOverflow.length ? capOverflow : 'none');
console.log('errors:', errors.length ? errors.slice(0, 30) : 'none');
await browser.close();
if (errors.length || capOverflow.length) process.exitCode = 1;
