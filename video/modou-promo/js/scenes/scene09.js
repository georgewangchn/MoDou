import { clamp, inv, smooth, easeInOut, easeOutBack, pop } from '../util.js';

// 收敛插件：Builder → Tester → Analyzer 循环，5 轮迭代收敛；插件不参与评估判定
export default {
  id: 's09',
  num: 9,
  act: '幕三 · 怎么用',
  title: '工程收敛插件 · asr run',
  start: 153.858,
  duration: 22.19,
  captions: [
    { t0: 0.45, t1: 4.67, text: '评估之外，墨斗保留一条<span class="hl">工程收敛链路</span>。' },
    { t0: 4.72, t1: 10.31, text: '<span class="hl">Builder</span> 生成，<span class="hl">Tester</span> 验证，<span class="vio">Analyzer</span> 对照规格，循环修复。' },
    { t0: 10.36, t1: 15.32, text: '几轮之内，通过率爬到百分之百，规格一致，<span class="hl">收敛</span>。' },
    { t0: 15.37, t1: 21.44, text: '注意，这条链路只是<span class="warn">被评估的插件</span>，结论，依然由独立评估给出。' },
  ],

  build(root) {
    root.innerHTML = `
      <div class="s9-loop">
        <div class="s9-gear" style="left:50%;top:40px;transform:translateX(-50%)" id="gB"><div class="nm">🔧 Builder</div><div class="ds">生成 / 修复</div></div>
        <div class="s9-gear" style="left:40px;top:300px" id="gT"><div class="nm">🧪 Tester</div><div class="ds">运行测试</div></div>
        <div class="s9-gear" style="right:40px;top:300px" id="gA"><div class="nm">🔍 Analyzer</div><div class="ds">对照规格</div></div>
        <svg viewBox="0 0 760 560" style="position:absolute;inset:0;width:100%;height:100%">
          <g id="arrBT"><path d="M300 170 C 210 210, 170 240, 140 288" fill="none" stroke="rgba(45,212,191,.7)" stroke-width="3"/></g>
          <g id="arrTA"><path d="M290 360 C 380 380, 380 380, 470 360" fill="none" stroke="rgba(45,212,191,.7)" stroke-width="3"/></g>
          <g id="arrAB"><path d="M620 288 C 590 240, 550 210, 460 170" fill="none" stroke="rgba(167,139,250,.75)" stroke-width="3" stroke-dasharray="8 7"/></g>
          <circle r="7" fill="#2DD4BF" id="dotBT"/>
          <circle r="7" fill="#A78BFA" id="dotAB"/>
        </svg>
        <div class="s9-round" id="s9Log">[第1轮] 代码生成   补丁:0 文件:3 代码行:156</div>
      </div>

      <div class="s9-spark">
        <div class="s9-spark-box"></div>
        <div class="s9-spark-title">test_pass_rate</div>
        <div class="s9-spark-val" id="s9Val">0.00</div>
        <svg viewBox="0 0 640 430" style="position:absolute;inset:0;width:100%;height:100%">
          <line x1="40" y1="360" x2="600" y2="360" stroke="rgba(148,163,184,.3)" stroke-width="2"/>
          <line x1="40" y1="60" x2="600" y2="60" stroke="rgba(148,163,184,.12)" stroke-width="1" stroke-dasharray="4 6"/>
          <polyline id="s9Line" points="" fill="none" stroke="#2DD4BF" stroke-width="4" stroke-linecap="round"/>
          <circle id="s9Dot" r="9" fill="#2DD4BF" cx="40" cy="360"/>
        </svg>
      </div>

      <div class="s9-note" id="s9Note">插件不参与评估判定 · 链路可独立替换</div>
      <div class="s9-done" id="s9Done">✓ 收敛 · 规格一致</div>
    `;
    const q = (id) => root.querySelector(id);
    return {
      gB: q('#gB'), gT: q('#gT'), gA: q('#gA'),
      dotBT: q('#dotBT'), dotAB: q('#dotAB'),
      log: q('#s9Log'), line: q('#s9Line'), dot: q('#s9Dot'), val: q('#s9Val'),
      note: q('#s9Note'), done: q('#s9Done'),
    };
  },

  update(t, r) {
    // gears fade in
    const gIn = (n, at) => { const p = smooth(t, at, at + 0.5); n.style.opacity = p; n.style.marginTop = (0); };
    gIn(r.gB, 0.6); gIn(r.gT, 1.0); gIn(r.gA, 1.4);

    // iteration rounds: time -> (rate, label, lit gear)
    const rounds = [
      [4.4, 0.00, '[第1轮] 代码生成   补丁:0 文件:3 代码行:156', 'B'],
      [6.2, 0.60, '[第2轮] 测试验证   通过:12/15  fail:test_foo,test_bar', 'T'],
      [8.0, 0.72, '[第3轮] 代码修复   修复3个失败 trend=improving', 'B'],
      [9.4, 0.80, '[第4轮] 测试验证   通过:15/15', 'T'],
      [11.2, 1.00, '[第5轮] 规格分析   规格:一致', 'A'],
    ];
    let rate = 0.12, label = rounds[0][2], litGear = 'B';
    for (const [at, v, lb, g] of rounds) {
      if (t >= at) { rate = v; label = lb; litGear = g; }
    }
    r.gB.classList.toggle('lit', litGear === 'B');
    r.gT.classList.toggle('lit', litGear === 'T');
    r.gA.classList.toggle('lit', litGear === 'A');
    r.log.textContent = label;
    r.log.style.opacity = smooth(t, 4.4, 5.0);

    // sparks: base points + progress
    const pts = [[40, 360], [180, 300], [320, 258], [430, 216], [530, 60], [600, 60]];
    const pr = clamp(inv(t, 4.6, 13.4));
    const seg = pr * (pts.length - 1);
    const iSeg = Math.min(pts.length - 2, Math.floor(seg));
    const fSeg = seg - iSeg;
    const cx = pts[iSeg][0] + (pts[iSeg + 1][0] - pts[iSeg][0]) * fSeg;
    const cy = pts[iSeg][1] + (pts[iSeg + 1][1] - pts[iSeg][1]) * fSeg;
    let drawPts = pts.slice(0, iSeg + 1).map(p => p.join(',')).join(' ');
    drawPts += ` ${cx.toFixed(1)},${cy.toFixed(1)}`;
    r.line.setAttribute('points', drawPts);
    r.dot.setAttribute('cx', cx);
    r.dot.setAttribute('cy', cy);
    r.val.textContent = Math.max(rate, (rate) * pr).toFixed(2);

    // orbit dots on arrows
    const orb = (dot, t0, path) => {
      const p = (t - t0) % 2.2 / 2.2;
      dot.style.opacity = t > t0 ? 0.9 : 0;
    };
    // dots follow simple bezier-ish path (manual positions)
    const pBT = [[300, 170], [255, 205], [200, 245], [140, 288]];
    const pAB = [[620, 288], [560, 240], [510, 205], [460, 170]];
    const follow = (dot, P, speed, off) => {
      const u = ((t * speed + off) % 1.6) / 1.6;
      const i = Math.min(P.length - 2, Math.floor(u * (P.length - 1)));
      const f = u * (P.length - 1) - i;
      dot.setAttribute('cx', P[i][0] + (P[i + 1][0] - P[i][0]) * f);
      dot.setAttribute('cy', P[i][1] + (P[i + 1][1] - P[i][1]) * f);
      dot.style.opacity = t > 4.4 ? 0.85 : 0;
    };
    follow(r.dotBT, pBT, 0.55, 0);
    follow(r.dotAB, pAB, 0.45, 0.7);

    // note + done
    const nIn = smooth(t, 15.5, 16.5);
    r.note.style.opacity = nIn;
    r.note.style.transform = `translateY(${(1 - nIn) * 20}px)`;
    const dIn = easeOutBack(t, 11.4, 12.3);
    r.done.style.opacity = dIn;
    r.done.style.transform = `scale(${0.8 + 0.2 * dIn})`;
    if (t >= 11.4 && t < 12.4) r.done.style.transform = `scale(${0.8 + 0.2 * dIn + pop(t, 11.6, 7) * -5 / 100}px)`;
  },
};
