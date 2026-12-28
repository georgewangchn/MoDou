import { clamp, inv, smooth, easeInOut, easeOutBack, pop } from '../util.js';

// 墨线再次弹出 → 品牌收尾
export default {
  id: 's11',
  num: 11,
  act: '幕四 · 定位',
  title: '一条可核验的墨线',
  start: 191.688,
  duration: 11.488,
  hideHud: true,
  captions: [
    { t0: 0.45, t1: 3.92, text: '<span class="hl">Tester</span> 给事实，<span class="vio">Analyzer</span> 给判断。' },
    { t0: 3.97, t1: 7.66, text: '墨斗，给一条<span class="hl">可核验的验收墨线</span>。' },
    { t0: 7.71, t1: 10.73, text: '开源地址，见屏幕下方。' },
  ],

  build(root) {
    root.innerHTML = `
      <svg class="s11-ink" viewBox="0 0 1920 1080" preserveAspectRatio="none">
        <line x1="0" y1="560" x2="1920" y2="560" stroke="rgba(45,212,191,.0)" stroke-width="3" id="s11Line"/>
      </svg>
      <div class="s11-center">
        <div class="s11-mark" id="s11Mark">MoDou <span class="zh">墨斗</span></div>
        <div class="s11-line1" id="s11L1"><b class="t">Tester</b> 给事实 · <b class="v">Analyzer</b> 给判断</div>
        <div class="s11-line2" id="s11L2">一条可核验的验收墨线</div>
      </div>
      <div class="s11-url" id="s11Url">github.com/<b>georgewangchn/MoDou</b> · MIT · asr assess --project my_project</div>
    `;
    const q = (id) => root.querySelector(id);
    return { line: q('#s11Line'), mark: q('#s11Mark'), l1: q('#s11L1'), l2: q('#s11L2'), url: q('#s11Url') };
  },

  update(t, r) {
    // ink line draws across full width, 0 - 0.8
    const draw = easeInOut(t, 0.1, 1.0);
    r.line.setAttribute('x2', `${draw * 1920}`);
    r.line.setAttribute('stroke', 'rgba(45,212,191,.55)');
    const snap = pop(t, 0.95, 6) * 4;
    r.line.setAttribute('y1', `${560 - snap}`);
    r.line.setAttribute('y2', `${560 + snap}`);

    // mark
    const mIn = easeOutBack(t, 1.0, 1.9);
    r.mark.style.opacity = mIn;
    r.mark.style.transform = `translateY(${(1 - mIn) * 34}px) scale(${0.92 + 0.08 * mIn})`;

    // line1 at ~1.4
    const aIn = smooth(t, 1.6, 2.5);
    r.l1.style.opacity = aIn;
    r.l1.style.transform = `translateY(${(1 - aIn) * 18}px)`;

    // line2 at ~3.2
    const bIn = smooth(t, 3.4, 4.4);
    r.l2.style.opacity = bIn;
    r.l2.style.transform = `translateY(${(1 - bIn) * 18}px)`;
    r.l2.style.textShadow = `0 0 ${26 + 16 * Math.sin(t * 2.2)}px rgba(45,212,191,.28)`;

    // url at 7.9
    const uIn = smooth(t, 7.9, 8.7);
    r.url.style.opacity = uIn;

    // gentle zoom out
    const z = 1.02 - 0.02 * smooth(t, 0, 11);
    r.mark.parentElement.style.transform = `scale(${z})`;
  },
};
