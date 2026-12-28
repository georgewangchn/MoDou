import { smooth, easeOutBack, clamp, inv } from '../util.js';

export default {
  id: 's12',
  num: 12,
  act: '幕五 · 闭环',
  title: '有了形象',
  start: 168.372,
  duration: 8.418,
  hideHud: true,
  captions: [
    { t0: 0.65, t1: 3.50, text: '<span class="moss">MOSS</span>，偶绳，<span class="md">墨斗</span>。' },
    { t0: 3.75, t1: 7.47, text: '智能组织，从今天起，<span class="hl">有了形象</span>。' },
  ],
  build(root) {
    root.innerHTML = `
      <div style="position:absolute;left:0;right:0;top:400px;text-align:center" id="row">
        <span class="mono" style="font-size:64px;font-weight:800;letter-spacing:.1em;color:var(--moss);opacity:0;display:inline-block;margin:0 34px" id="b1">MOSS</span>
        <span style="font-size:40px;color:#475569;display:inline-block;opacity:0" id="x1">×</span>
        <span class="mono" style="font-size:64px;font-weight:800;letter-spacing:.1em;color:var(--os);opacity:0;display:inline-block;margin:0 34px" id="b2">㸸绳 OuSheng</span>
        <span style="font-size:40px;color:#475569;display:inline-block;opacity:0" id="x2">×</span>
        <span class="mono" style="font-size:64px;font-weight:800;letter-spacing:.1em;color:var(--md);opacity:0;display:inline-block;margin:0 34px" id="b3">墨斗 MoDou</span>
      </div>
      <div style="position:absolute;left:0;right:0;top:600px;text-align:center;font-size:34px;letter-spacing:.3em;color:#cbd5e1;opacity:0" id="tag">智能组织 · 有了形象</div>
    `;
    return { bs: [1, 2, 3].map(i => root.querySelector('#b' + i)), xs: [root.querySelector('#x1'), root.querySelector('#x2')], tag: root.querySelector('#tag') };
  },
  update(t, r) {
    const bt = [0.5, 1.3, 2.1];
    r.bs.forEach((b, i) => {
      const o = easeOutBack(t, bt[i], bt[i] + 0.6);
      b.style.opacity = o;
      b.style.transform = `translateY(${(1 - o) * 26}px)`;
    });
    r.xs[0].style.opacity = smooth(t, 1.1, 1.5);
    r.xs[1].style.opacity = smooth(t, 1.9, 2.3);
    const tIn = smooth(t, 3.9, 5.1);
    r.tag.style.opacity = tIn;
    r.tag.style.letterSpacing = `${0.3 + (1 - tIn) * 0.12}em`;
  },
};
