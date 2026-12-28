import { clamp, inv, smooth, easeOutBack, pop } from '../util.js';

export default {
  id: 's08',
  num: 8,
  act: '幕四 · 复检通过',
  title: 'PASS · 独立验收给的',
  start: 116.274,
  duration: 13.266,
  captions: [
    { t0: 0.65, t1: 6.17, text: '修复后复检：测试全绿，验收证据<span class="hl">逐条挂上提交与用例</span>。' },
    { t0: 6.42, t1: 12.32, text: '状态 <span class="hl">PASS</span>。这一次，通过不是自己说的，是<span class="md">独立验收给的</span>。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="term" style="left:250px;top:210px;width:1420px;height:520px">
        <div class="term-bar"><span class="dot r" style="background:#ff5f57"></span><span class="dot y" style="background:#febc2e"></span><span class="dot g" style="background:#28c840"></span>
          <span class="term-title">MoDou 复检 — portal-v2</span></div>
        <div class="term-body" id="body"></div>
      </div>
      <div style="position:absolute;left:0;right:0;top:800px;text-align:center" id="passWrap">
        <span class="verdict" id="pass" style="position:static;color:#34D399;border-color:rgba(52,211,153,.7);background:rgba(52,211,153,.06);box-shadow:0 0 50px rgba(52,211,153,.25)">PASS · 验收通过</span>
      </div>
    `;
    return { body: root.querySelector('#body'), pass: root.querySelector('#pass') };
  },
  update(t, r) {
    const L = [];
    const at = (time, html) => { if (t >= time) L.push(html); };
    at(0.8, `<span class="t-prompt">$</span> <span class="t-hi">asr assess</span> --project portal-v2 --spec acceptance.yaml   <span class="t-dim">round 2</span>\n`);
    const pp = clamp(inv(t, 1.6, 3.4));
    if (t >= 1.4) L.push(`<span class="t-dim">[2/3]</span> 只读 pytest  <span class="t-ok">${'█'.repeat(Math.round(pp * 30))}${'░'.repeat(30 - Math.round(pp * 30))}</span>  ${Math.round(pp * 214)}/214\n`);
    at(3.6, `<span class="t-dim">      </span><span class="t-ok">✓ 214 passed</span>  <span class="t-dim">0 failed · 9.8s</span>\n`);
    const rows = [
      [5.2, 'A-1', '门户骨架与路由', 'a3f21c7 · tests/test_router.py::test_shell'],
      [6.6, 'A-2', '订单 API 契约形状', '9d10e44 · tests/test_orders.py::test_shape'],
      [8.0, 'A-3', '权限校验不可绕过', 'b77aa19 · tests/test_auth.py::test_no_bypass'],
    ];
    for (const [tt, id, goal, ev] of rows) {
      if (t >= tt + 0.5) L.push(`<span class="t-dim">[3/3]</span> <span class="t-ok">✓ ${id}</span> ${goal}\n<span class="t-dim">      └─ evidence ${ev}</span>\n`);
      else if (t >= tt - 0.7) L.push(`<span class="t-dim">[3/3]</span> <span class="t-warn">${id}</span> ${goal} … 匹配中\n`);
    }
    at(10.4, `\n状态: <span class="t-ok">PASS</span>   <span class="t-dim">验收 3/3 有证据 · findings 0 · 退出码 0</span>\n`);
    const caret = (Math.floor(t * 2.6) % 2 === 0) ? '<span class="t-cursor"></span>' : '<span class="t-cursor" style="opacity:.15"></span>';
    r.body.innerHTML = L.join('') + (t > 11.4 ? '' : caret);

    const pIn = easeOutBack(t, 10.8, 11.8);
    r.pass.style.opacity = pIn;
    r.pass.style.transform = `scale(${0.8 + 0.2 * pIn}) rotate(-2deg)`;
    if (t >= 10.8 && t < 11.9) r.pass.style.transform = `scale(${0.8 + 0.2 * pIn}) rotate(-2deg) translate(${pop(t, 11.0, 8) * -8}px, 0)`;
  },
};
