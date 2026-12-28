import { clamp, inv, smooth, easeInOut, easeOutBack, pop } from '../util.js';

// PASS / DEVIATION / INCONCLUSIVE / BLOCKED 四态卡 + INCONCLUSIVE 案例 + 退出码
export default {
  id: 's08',
  num: 8,
  act: '幕三 · 怎么用',
  title: '四态结论 · 失败安全',
  start: 131.694,
  duration: 22.164,
  captions: [
    { t0: 0.45, t1: 3.21, text: '四种结论，各归其位。' },
    { t0: 3.26, t1: 8.01, text: '<span class="hl">PASS</span>，全部通过。<span class="vio">DEVIATION</span>，存在偏差。' },
    { t0: 8.06, t1: 12.85, text: '<span class="amber">INCONCLUSIVE</span>，证据不足。<span class="warn">BLOCKED</span>，环境故障。' },
    { t0: 12.90, t1: 18.04, text: '测试全绿，但没有验收基准？答案依然是<span class="amber">存疑</span>。' },
    { t0: 18.09, t1: 21.42, text: '<span class="amber">执行完成，不等于目标达成。</span>' },
  ],

  build(root) {
    const card = (cls, st, zh, ex, code) => `
      <div class="s8-card ${cls}">
        <div class="st">${st}</div>
        <div class="zh">${zh}</div>
        <div class="ex">${ex}</div>
        <div class="code">exit ${code}</div>
      </div>`;
    root.innerHTML = `
      <div class="s8-cards">
        ${card('pass', 'PASS', '全部通过', 'pytest 全绿 · 验收逐条有证据', '0')}
        ${card('dev', 'DEVIATION', '存在偏差', 'finding：OMISSION / DRIFT / VIOLATION', '1')}
        ${card('inc', 'INCONCLUSIVE', '证据不足', '缺验收基准或证据缺失', '1')}
        ${card('blk', 'BLOCKED', '环境故障', '验证器故障 · 超时 · 环境错误', '2')}
      </div>
      <div class="s8-scenario" id="s8Sc">
        <div class="row"><span class="t-ok">✓ pytest 259/259 passed</span>&nbsp;&nbsp;<span class="t-dim">acceptance: 未提供</span></div>
        <div class="row" style="margin-top:12px"><span class="arrow">⟶</span>&nbsp; 状态 <b>INCONCLUSIVE</b>&nbsp; <span class="t-dim">exit 1 · 不默认 PASS</span></div>
      </div>
      <div class="s8-tagline" id="s8Tag">执行完成 ≠ 目标达成</div>
    `;
    const q = (id) => root.querySelector(id);
    return { cards: [...root.querySelectorAll('.s8-card')], sc: q('#s8Sc'), tag: q('#s8Tag') };
  },

  update(t, r) {
    const ct = [3.4, 5.4, 8.3, 10.9];
    r.cards.forEach((c, i) => {
      const p = easeOutBack(t, ct[i], ct[i] + 0.6);
      c.style.opacity = p;
      c.style.transform = `translateY(${(1 - p) * 40}px)`;
    });

    // scenario strip at 13.0
    const sIn = easeOutBack(t, 13.1, 14.0);
    r.sc.style.opacity = sIn;
    r.sc.style.transform = `translateY(${(1 - sIn) * 30}px)`;
    if (t >= 13.1 && t < 14.2) r.sc.style.transform = `translateY(${(1 - sIn) * 30 + pop(t, 13.3, 8) * -6}px)`;

    // tagline at 18.2
    const gIn = smooth(t, 18.2, 19.2);
    r.tag.style.opacity = gIn;
    r.tag.style.transform = `translateY(${(1 - gIn) * 24}px)`;
    r.tag.style.textShadow = `0 0 ${20 + 14 * Math.sin(t * 2.4)}px rgba(251,191,36,.35)`;
  },
};
