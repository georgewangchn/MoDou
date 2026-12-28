import { clamp, inv, smooth, easeOutBack, pop } from '../util.js';

export default {
  id: 's06',
  num: 6,
  act: '幕三 · 独立验收',
  title: '墨斗进场 · asr assess',
  start: 86.514,
  duration: 14.088,
  captions: [
    { t0: 0.65, t1: 3.55, text: '交付物齐了，轮到<span class="md">墨斗</span>。' },
    { t0: 3.80, t1: 8.79, text: '<span class="md">asr assess</span>：只读运行测试，不生成，不回写。' },
    { t0: 9.04, t1: 13.14, text: '<span class="md">Analyzer</span> 对照规格，做<span class="md">语义偏差分析</span>。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="rt md" style="left:170px;top:200px;width:430px" id="rt"><div class="nm">墨斗 MoDou</div><div class="en">ASSURANCE RUNTIME</div><div class="ds">被评估方不能自证合格<br>验收与生成彻底分离</div></div>
      <div class="term" style="left:680px;top:190px;width:1090px;height:420px">
        <div class="term-bar"><span class="dot r" style="background:#ff5f57"></span><span class="dot y" style="background:#febc2e"></span><span class="dot g" style="background:#28c840"></span>
          <span class="term-title">MoDou 独立评估 — portal-v2</span></div>
        <div class="term-body" id="body"></div>
      </div>
      <div class="chip" style="position:absolute;left:680px;top:680px" id="c1">🔍 Analyzer · 语义偏差分析</div>
      <div class="chip" style="position:absolute;left:1010px;top:680px" id="c2">📄 对照规格 acceptance.yaml</div>
      <div class="chip" style="position:absolute;left:1420px;top:680px" id="c3">⚖ 只读 · 不回写</div>
    `;
    const q = (id) => root.querySelector(id);
    return { rt: q('#rt'), body: q('#body'), cs: [q('#c1'), q('#c2'), q('#c3')] };
  },
  update(t, r) {
    const rIn = easeOutBack(t, 0.4, 1.4);
    r.rt.style.opacity = rIn;
    r.rt.style.transform = `translateY(${(1 - rIn) * 30}px)`;

    const L = [];
    const at = (time, html) => { if (t >= time) L.push(html); };
    at(4.4, `<span class="t-prompt">$</span> <span class="t-hi">asr assess</span> --project portal-v2 --spec acceptance.yaml\n`);
    at(5.4, `<span class="t-dim">[1/3]</span> 交付物盘点 · DESIGN.md ✓ 代码 ✓ tests/ ✓\n`);
    at(6.6, `<span class="t-dim">[2/3]</span> <span class="t-dim">只读 pytest</span>  <span class="t-ok">${'█'.repeat(Math.round(clamp(inv(t, 6.6, 8.4)) * 24))}${'░'.repeat(24 - Math.round(clamp(inv(t, 6.6, 8.4)) * 24))}</span>  ${Math.round(clamp(inv(t, 6.6, 8.4)) * 214)}/214\n`);
    if (t >= 9.0) L.push(`<span class="t-dim">[3/3]</span> <span class="t-blue">Analyzer 语义偏差分析</span> · 对照 acceptance.yaml\n`);
    if (t >= 10.6) L.push(`<span class="t-dim">      findings: ${t >= 11.2 ? '<span class="t-warn">1</span>' : '…'} scanning…\n`);
    const caret = (Math.floor(t * 2.6) % 2 === 0) ? '<span class="t-cursor"></span>' : '<span class="t-cursor" style="opacity:.15"></span>';
    r.body.innerHTML = L.join('') + (t < 12.4 ? caret : '');

    const ct = [10.4, 11.4, 12.4];
    r.cs.forEach((c, i) => { c.style.opacity = smooth(t, ct[i], ct[i] + 0.5); });
  },
};
