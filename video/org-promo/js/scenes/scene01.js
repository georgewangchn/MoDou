import { clamp, inv, smooth, easeOutBack, pop, easeInOut } from '../util.js';

export default {
  id: 's01',
  num: 1,
  act: '幕一 · 一个决策',
  title: '关键会议 · D-2601',
  start: 9.81,
  duration: 19.8,
  captions: [
    { t0: 0.65, t1: 3.57, text: '起点，是一次<span class="amber">关键会议</span>。' },
    { t0: 3.82, t1: 10.37, text: '纪要只有一段话：启动客户门户 2.0 重构，六周交付，由技术委员会推进。' },
    { t0: 10.62, t1: 18.85, text: '<span class="moss">ops ingest</span>。决策 D-2601 入册：负责人、期限、协同方，四要素齐备，<span class="hl">治理完备</span>。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="paper" style="left:430px;top:150px;width:1060px" id="p">
        <div class="h">会议纪要 · 客户门户 2.0</div>
        <div class="m">结论：<b style="color:#111827">启动客户门户 2.0 重构，六周交付，由技术委员会推进。</b></div>
      </div>
      <div class="term" style="left:330px;top:470px;width:1260px;height:300px" id="tm">
        <div class="term-bar"><span class="dot r" style="background:#ff5f57"></span><span class="dot y" style="background:#febc2e"></span><span class="dot g" style="background:#28c840"></span>
          <span class="term-title">moss — zsh</span></div>
        <div class="term-body" style="padding:18px 28px" id="body"></div>
      </div>
      <div class="dcard" style="left:610px;top:600px;width:700px" id="dc">
        <div class="id">DECISION · D-2601</div>
        <div class="nm">客户门户 2.0 重构</div>
        <div class="meta"><span>Owner: 技术委员会</span><span>Deadline: 6 周</span><span class="ok">✓ 治理完备</span></div>
      </div>
    `;
    const q = (id) => root.querySelector(id);
    return { p: q('#p'), tm: q('#tm'), body: q('#body'), dc: q('#dc') };
  },
  update(t, r) {
    const pIn = easeOutBack(t, 0.4, 1.4);
    r.p.style.opacity = pIn;
    r.p.style.transform = `translateY(${(1 - pIn) * 36}px)`;

    // terminal slides up at 4s, paper shrinks; dims when decision card lands
    const tIn = smooth(t, 4.2, 5.2);
    r.tm.style.opacity = tIn * (t > 12.5 ? 0.3 : 1);
    r.tm.style.transform = `translateY(${(1 - tIn) * 60}px)`;
    const shrink = easeInOut(t, 4.2, 5.6);
    r.p.style.transform = `translateY(${(1 - pIn) * 36 - shrink * 40}px) scale(${1 - shrink * 0.12})`;
    r.p.style.left = `${430 + shrink * 130}px`;

    let html = '';
    if (t >= 5.6) html += `<span class="t-prompt">$</span> <span class="t-hi">ops ingest</span> --file portal_v2_minutes.txt\n`;
    if (t >= 6.6) html += `<span class="t-blue">Extracting governance objects...</span>  <span class="t-dim">[LLM] 200 in 4.1s</span>\n`;
    if (t >= 8.0) html += `<span class="t-dim">{ "decisions": [ { "title": "客户门户 2.0 重构", "owner": "技术委员会", "deadline": "6w" } ] }</span>\n`;
    if (t >= 9.6) html += `<span class="t-ok">Created 1 decision(s): D-2601</span>  <span class="t-ok">✓ governance complete</span>\n`;
    const caret = (Math.floor(t * 2.6) % 2 === 0) ? '<span class="t-cursor"></span>' : '<span class="t-cursor" style="opacity:.15"></span>';
    r.body.innerHTML = html + (t < 11 ? caret : '');

    const dIn = easeOutBack(t, 13.0, 14.2);
    r.dc.style.opacity = dIn;
    r.dc.style.transform = `translateY(${(1 - dIn) * 30}px) scale(${0.94 + 0.06 * dIn})`;
    const pulse = pop(t, 13.3, 7) * 5;
    r.dc.style.transform = `translateY(${(1 - dIn) * 30}px) scale(${0.94 + 0.06 * dIn}) translate(${pulse}px, 0)`;
  },
};
