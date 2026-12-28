import { clamp, inv, smooth, easeOutBack, pop } from '../util.js';

// 闭环全景：三 Runtime 环形，数据流点亮
export default {
  id: 's10',
  num: 10,
  act: '幕五 · 闭环',
  title: '决策环 · 完整闭合',
  start: 142.788,
  duration: 13.392,
  captions: [
    { t0: 0.65, t1: 2.78, text: '全景看一遍。' },
    { t0: 3.03, t1: 9.05, text: '<span class="moss">MOSS</span> 形成决策，偶绳组织执行，<span class="md">墨斗</span>独立验收，结论反馈决策。' },
    { t0: 9.30, t1: 12.44, text: '决策环，第一次<span class="hl">完整闭合</span>。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="ring-node moss" style="left:800px;top:170px" id="nM"><div class="nm">MOSS</div><div class="ds">决策 · D-2601</div></div>
      <div class="ring-node os" style="left:330px;top:600px" id="nO"><div class="nm">㸸绳 OuSheng</div><div class="ds">起方案 · 拍板 · 领活</div></div>
      <div class="ring-node md" style="left:1270px;top:600px" id="nD"><div class="nm">墨斗 MoDou</div><div class="ds">独立验收 · 偏差分析</div></div>
      <svg viewBox="0 0 1920 1080" style="position:absolute;inset:0;width:100%;height:100%">
        <path d="M 900 335 C 700 410, 560 490, 505 580" stroke="rgba(91,168,245,.7)" stroke-width="4" fill="none" id="e1"/>
        <path d="M 665 690 C 850 790, 1080 790, 1255 690" stroke="rgba(45,212,191,.7)" stroke-width="4" fill="none" id="e2"/>
        <path d="M 1435 590 C 1395 450, 1270 345, 1135 308" stroke="rgba(167,139,250,.75)" stroke-width="4" fill="none" id="e3"/>
      </svg>
      <div class="chip" id="lb1" style="position:absolute;left:545px;top:415px;border-color:rgba(91,168,245,.6);opacity:0">① 决策下发 · 契约/任务卡</div>
      <div class="chip" id="lb2" style="position:absolute;left:870px;top:845px;border-color:rgba(45,212,191,.6);opacity:0">② 组织执行 · 交付物</div>
      <div class="chip" id="lb3" style="position:absolute;left:1235px;top:400px;border-color:rgba(167,139,250,.6);opacity:0">③ 独立验收结论 · 反馈</div>
      <div style="position:absolute;left:0;right:0;top:950px;text-align:center;font-size:32px;font-weight:800;letter-spacing:.16em;color:#34D399;opacity:0" id="closed">✓ 决策环闭合 · 全程留痕可回放</div>
    `;
    const q = (id) => root.querySelector(id);
    return {
      nM: q('#nM'), nO: q('#nO'), nD: q('#nD'),
      es: [q('#e1'), q('#e2'), q('#e3')], lbs: [q('#lb1'), q('#lb2'), q('#lb3')], closed: q('#closed'),
    };
  },
  update(t, r) {
    const nIn = (n, at) => {
      const o = easeOutBack(t, at, at + 0.6);
      n.style.opacity = o;
      n.style.transform = `translateY(${(1 - o) * 26}px)`;
    };
    nIn(r.nM, 0.5); nIn(r.nO, 0.9); nIn(r.nD, 1.3);

    const segs = [
      { e: 0, lb: 0, a: 3.2, b: 4.6, lbT: 4.5 },
      { e: 1, lb: 1, a: 5.4, b: 6.8, lbT: 6.6 },
      { e: 2, lb: 2, a: 7.6, b: 9.0, lbT: 8.9 },
    ];
    const lens = [560, 640, 480];
    for (const s of segs) {
      const d = smooth(t, s.a, s.b);
      r.es[s.e].style.opacity = d;
      r.es[s.e].style.strokeDasharray = `${lens[s.e]}`;
      r.es[s.e].style.strokeDashoffset = `${lens[s.e] * (1 - d)}`;
      r.lbs[s.lb].style.opacity = smooth(t, s.lbT, s.lbT + 0.4);
    }

    const cIn = easeOutBack(t, 9.5, 10.6);
    r.closed.style.opacity = cIn;
    const breathe = 1 + 0.015 * Math.sin(t * 2.4);
    if (t > 10.6) r.closed.style.transform = `scale(${breathe})`;
  },
};
