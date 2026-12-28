import { clamp, inv, smooth, easeInOut, easeOutBack, pop } from '../util.js';

// 核心命令 asr assess：只读 pytest → 验收证据逐条匹配 → PASS / 退出码 0
export default {
  id: 's07',
  num: 7,
  act: '幕三 · 怎么用',
  title: '核心命令 · asr assess',
  start: 107.682,
  duration: 24.012,
  captions: [
    { t0: 0.45, t1: 3.69, text: '核心命令，<span class="hl">asr assess</span>。' },
    { t0: 3.74, t1: 8.41, text: '它<span class="hl">只读运行 pytest</span>，不生成测试，不回写项目。' },
    { t0: 8.46, t1: 11.89, text: '二百五十九项测试，全部通过。' },
    { t0: 11.94, t1: 17.41, text: '再逐条匹配验收标准：每一条，都必须有<span class="hl">测试证据</span>支撑。' },
    { t0: 17.46, t1: 23.26, text: '全部有证据。状态 <span class="hl">PASS</span>，退出码零，可以直接接入流水线。' },
  ],

  build(root) {
    root.innerHTML = `
      <div class="term s7-term">
        <div class="term-bar"><span class="dot r" style="background:#ff5f57"></span><span class="dot y" style="background:#febc2e"></span><span class="dot g" style="background:#28c840"></span>
          <span class="term-title">MoDou 独立评估 — my_project</span></div>
        <div class="term-body" id="s7Body"></div>
      </div>
      <div class="s7-verdict" id="s7V">
        <span class="s7-vbadge">PASS</span>
        <span class="s7-exit">exit code 0</span>
        <span class="s7-exit" style="border-color:rgba(45,212,191,.45);color:#d1fae5">--json-output assessment.json</span>
      </div>
    `;
    return { body: root.querySelector('#s7Body'), v: root.querySelector('#s7V') };
  },

  update(t, r) {
    const lines = [];
    // line helper: appear fully after time at
    const at = (time, html) => { if (t >= time) lines.push(html); };

    at(0.5, `<span class="t-prompt">$</span> <span class="t-hi">asr assess</span> --project my_project --spec acceptance.yaml\n`);
    // phase 1: deliverables
    at(1.5, `<span class="t-dim">[1/3]</span> <span class="${t > 2.5 ? 't-ok' : 't-dim'}">交付物盘点</span>  DESIGN.md ✓  代码 14 文件 ✓  tests/ 12 文件 ✓\n`);
    // phase 2: read-only pytest with progress
    const pp = clamp(inv(t, 4.2, 8.0));
    const done = Math.round(pp * 259);
    const barN = Math.round(pp * 30);
    if (t >= 3.6) {
      lines.push(`<span class="t-dim">[2/3]</span> <span class="t-dim">只读 pytest</span>  <span class="${pp >= 1 ? 't-ok' : 't-dim'}">${'█'.repeat(barN)}${'░'.repeat(30 - barN)}</span>  ${done}/259\n`);
    }
    at(8.3, `<span class="t-dim">      </span><span class="t-ok">✓ 259 passed</span>  <span class="t-dim">0 failed · 12.4s · 未回写任何文件</span>\n`);
    // phase 3: acceptance matching rows
    const rows = [
      [10.4, 'A-1', '订单创建返回统一结构', 'tests/test_orders.py::test_create_shape'],
      [12.6, 'A-2', '权限校验不可绕过', 'tests/test_auth.py::test_no_bypass'],
      [14.8, 'A-3', '取消订单状态一致', 'tests/test_cancel.py::test_state_flow'],
    ];
    for (const [tt, id, goal, nodeid] of rows) {
      if (t >= tt - 0.8 && t < tt + 0.55) {
        lines.push(`<span class="t-dim">[3/3]</span> <span class="t-warn">${id}</span> ${goal} … 匹配中\n`);
      } else if (t >= tt + 0.55) {
        lines.push(`<span class="t-dim">[3/3]</span> <span class="t-ok">✓ ${id}</span> ${goal}\n<span class="t-dim">      └─ 证据 ${nodeid}</span>\n`);
      }
    }
    at(17.6, `\n`);
    at(17.8, `状态: <span class="t-ok">PASS</span>   <span class="t-dim">验收 3/3 项有证据 · pytest 259/259</span>\n`);
    at(18.6, `<span class="t-dim">语义分析: --no-analyzer（跳过 · 需要 opencode CLI 时可启用）</span>\n`);

    const caret = (Math.floor(t * 2.6) % 2 === 0) ? '<span class="t-cursor"></span>' : '<span class="t-cursor" style="opacity:.15"></span>';
    r.body.innerHTML = lines.join('') + (t > 19.4 ? '' : caret);

    // verdict badges slam in at 18.2
    const vIn = easeOutBack(t, 18.2, 19.1);
    r.v.style.opacity = vIn;
    r.v.style.transform = `translateY(${(1 - vIn) * 30}px)`;
    if (t > 18.2 && t < 19.0) {
      r.v.style.transform = `translateY(${(1 - vIn) * 30 + pop(t, 18.35, 8) * -8}px)`;
    }
  },
};
