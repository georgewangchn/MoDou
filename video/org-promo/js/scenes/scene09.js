import { clamp, inv, smooth, easeOutBack, pop } from '../util.js';

export default {
  id: 's09',
  num: 9,
  act: '幕四 · 回馈决策',
  title: '验收结论写回 D-2601',
  start: 129.54,
  duration: 13.248,
  captions: [
    { t0: 0.65, t1: 3.31, text: '验收结论<span class="hl">写回决策</span>。' },
    { t0: 3.56, t1: 8.45, text: 'D-2601 多了一条<span class="md">带证据的更新</span>：由墨斗背书。' },
    { t0: 8.70, t1: 12.30, text: '<span class="moss">MOSS</span> 看着证据做决策：<span class="hl">继续推进</span>。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="dcard" style="left:280px;top:250px;width:760px" id="dc">
        <div class="id">DECISION · D-2601</div>
        <div class="nm">客户门户 2.0 重构</div>
        <div class="meta"><span>Owner: 技术委员会</span><span>Deadline: 6 周</span><span id="dst" class="ok">PLANNED</span></div>
        <div id="upd" style="margin-top:18px;border:1px solid rgba(167,139,250,.5);background:rgba(167,139,250,.06);border-radius:12px;padding:16px 22px;font-size:18px;line-height:1.8;color:#cbd5e1;opacity:0">
          <span style="font-family:var(--mono);color:#c4b5fd">UPDATE · by MoDou（墨斗背书）</span><br>
          assessment PASS · 验收 3/3 有证据 · findings 0<br>
          evidence: a3f21c7 · 9d10e44 · b77aa19
        </div>
      </div>
      <svg viewBox="0 0 1920 1080" style="position:absolute;inset:0;width:100%;height:100%">
        <path d="M 1130 420 C 1300 380, 1380 360, 1450 350" stroke="rgba(167,139,250,.75)" stroke-width="4" fill="none" id="back"/>
      </svg>
      <div class="rt md" style="right:150px;top:300px;width:400px" id="rt"><div class="nm">墨斗 MoDou</div><div class="ds">assessment PASS<br>证据已登记</div></div>
      <div class="chip" style="position:absolute;right:230px;top:640px;border-color:rgba(91,168,245,.6);color:#d1e8fa" id="mossChip">MOSS · 看证据决策 → 继续推进</div>
    `;
    const q = (id) => root.querySelector(id);
    return { dc: q('#dc'), upd: q('#upd'), dst: q('#dst'), back: q('#back'), rt: q('#rt'), mossChip: q('#mossChip') };
  },
  update(t, r) {
    const dIn = smooth(t, 0.4, 1.2);
    r.dc.style.opacity = dIn;
    r.dc.style.transform = `translateY(${(1 - dIn) * 26}px)`;
    const rIn = smooth(t, 0.8, 1.6);
    r.rt.style.opacity = rIn;

    const draw = smooth(t, 3.6, 4.8);
    r.back.style.opacity = draw;
    r.back.style.strokeDasharray = '420';
    r.back.style.strokeDashoffset = `${420 * (1 - draw)}`;
    const uIn = easeOutBack(t, 4.6, 5.6);
    r.upd.style.opacity = uIn;
    if (t >= 6.4) { r.dst.textContent = 'RUNNING · 依证据推进'; }

    const cIn = smooth(t, 8.9, 10.1);
    r.mossChip.style.opacity = cIn;
  },
};
