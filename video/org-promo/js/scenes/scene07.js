import { clamp, inv, smooth, easeOutBack, pop } from '../util.js';

export default {
  id: 's07',
  num: 7,
  act: '幕三 · 独立验收',
  title: '发现偏差 · DEVIATION',
  start: 100.602,
  duration: 15.672,
  captions: [
    { t0: 0.65, t1: 3.17, text: '第一轮，<span class="warn">发现偏差</span>。' },
    { t0: 3.42, t1: 9.80, text: '接口返回结构与契约不一致，<span class="md">SEMANTIC_DRIFT</span>，判定 <span class="amber">DEVIATION</span>。' },
    { t0: 10.05, t1: 14.72, text: '偏差结论<span class="hl">回流偶绳</span>，生成修复任务，指定到人。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="fcard" style="left:250px;top:230px" id="f">
        <div class="t">[SEMANTIC_DRIFT][HIGH] D-2601 · orders API</div>
        <div class="d">实现返回 <span class="mono" style="color:#e06c75">{ list, total }</span><br>契约约定 <span class="mono" style="color:#2DD4BF">{ result: { list, total } }</span><br>confidence 0.91 · evidence: tests/test_orders.py::test_shape</div>
      </div>
      <div class="verdict" id="v" style="left:330px;top:540px;color:#fbbf24;border-color:rgba(251,191,36,.65);background:rgba(251,191,36,.05)">DEVIATION · 存在偏差</div>
      <svg viewBox="0 0 1920 1080" style="position:absolute;inset:0;width:100%;height:100%">
        <path d="M 940 330 C 1150 330, 1290 330, 1420 330" stroke="rgba(167,139,250,.75)" stroke-width="4" fill="none" id="back"/>
      </svg>
      <div class="tcard" id="fix" style="left:1460px;top:250px"><div class="id">T-2601-F1 · 修复任务</div><div class="nm">对齐契约返回结构</div><div class="st fix">● 指派 → 后端机 AI</div></div>
      <div class="chip" style="position:absolute;right:170px;top:430px" id="osChip">㸸绳 · 偏差回流 · 生成修复任务</div>
    `;
    const q = (id) => root.querySelector(id);
    return { f: q('#f'), v: q('#v'), back: q('#back'), fix: q('#fix'), osChip: q('#osChip') };
  },
  update(t, r) {
    const fIn = easeOutBack(t, 0.6, 1.6);
    r.f.style.opacity = fIn;
    r.f.style.transform = `translateY(${(1 - fIn) * 30}px)`;
    const vIn = easeOutBack(t, 5.4, 6.4);
    r.v.style.opacity = vIn;
    r.v.style.transform = `scale(${0.85 + 0.15 * vIn}) rotate(-2deg)`;
    if (t >= 5.4 && t < 6.3) r.v.style.transform = `scale(${0.85 + 0.15 * vIn}) rotate(-2deg) translate(${pop(t, 5.5, 8) * -8}px, 0)`;

    // back-flow 10.3-11.6
    const draw = smooth(t, 10.3, 11.7);
    r.back.style.opacity = draw;
    r.back.style.strokeDasharray = '500';
    r.back.style.strokeDashoffset = `${500 * (1 - draw)}`;
    const fIn2 = easeOutBack(t, 11.6, 12.6);
    r.fix.style.opacity = fIn2;
    r.fix.style.transform = `translateY(${(1 - fIn2) * 24}px)`;
    r.osChip.style.opacity = smooth(t, 12.8, 13.8);
  },
};
