import { smooth, easeOutBack, clamp, inv, pop } from '../util.js';

export default {
  id: 's00',
  num: 0,
  act: '序',
  title: '第一次同台',
  start: 0,
  duration: 9.81,
  hideHud: true,
  captions: [
    { t0: 0.65, t1: 4.27, text: '今天，三个运行时，<span class="hl">第一次同台</span>。' },
    { t0: 4.52, t1: 8.86, text: '<span class="moss">MOSS</span> 决策，偶绳组织执行，墨斗独立验收。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="rt moss" style="left:180px;top:300px;width:440px" id="r1"><div class="nm">MOSS</div><div class="en">DECISION RUNTIME</div><div class="ds">形成决策<br>治理追踪</div></div>
      <div class="rt os" style="left:740px;top:300px;width:440px" id="r2"><div class="nm">㸸绳 OuSheng</div><div class="en">ORGANIZATION RUNTIME</div><div class="ds">起方案 · 领任务<br>组织执行</div></div>
      <div class="rt md" style="left:1300px;top:300px;width:440px" id="r3"><div class="nm">墨斗 MoDou</div><div class="en">ASSURANCE RUNTIME</div><div class="ds">独立验收<br>偏差分析</div></div>
      <div style="position:absolute;left:0;right:0;top:640px;text-align:center;font-size:44px;font-weight:800;letter-spacing:.2em;color:#E6EDF3;opacity:0" id="t">智能组织 · 第一次同台</div>
    `;
    return { rs: [1, 2, 3].map(i => root.querySelector('#r' + i)), t: root.querySelector('#t') };
  },
  update(t, r) {
    const ot = [0.5, 1.3, 2.1];
    r.rs.forEach((n, i) => {
      const o = easeOutBack(t, ot[i], ot[i] + 0.7);
      n.style.opacity = o;
      n.style.transform = `translateY(${(1 - o) * 36}px)`;
    });
    const tIn = easeOutBack(t, 4.6, 5.8);
    r.t.style.opacity = tIn;
    r.t.style.transform = `translateY(${(1 - tIn) * 24}px)`;
    const glow = 0.1 + 0.05 * Math.sin(t * 2);
    r.rs.forEach((n, i) => { n.style.boxShadow = t > 3 ? `0 0 44px ${['rgba(91,168,245,', 'rgba(45,212,191,', 'rgba(167,139,250,'][i]}${glow})` : 'none'; });
  },
};
