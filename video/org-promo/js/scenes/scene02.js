import { clamp, inv, smooth, easeOutBack, pop } from '../util.js';

export default {
  id: 's02',
  num: 2,
  act: '幕二 · 组织执行',
  title: '决策上绳',
  start: 29.61,
  duration: 12.672,
  captions: [
    { t0: 0.65, t1: 3.57, text: '决策，不躺在会议室里。' },
    { t0: 3.82, t1: 8.45, text: '<span class="moss">MOSS</span> 把它写成<span class="hl">契约与任务卡</span>，上绳，交给偶绳。' },
    { t0: 8.70, t1: 11.72, text: '组织运行时，<span class="hl">接管执行</span>。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="dcard" style="left:170px;top:330px;width:560px" id="dc">
        <div class="id">DECISION · D-2601</div>
        <div class="nm">客户门户 2.0 重构</div>
        <div class="meta"><span>Owner ✓</span><span>Deadline ✓</span><span class="ok">治理完备 ✓</span></div>
      </div>
      <svg viewBox="0 0 1920 1080" style="position:absolute;inset:0;width:100%;height:100%">
        <path d="M 760 470 C 960 470, 1060 470, 1220 470" stroke="rgba(91,168,245,.6)" stroke-width="4" id="flow" opacity="0"/>
      </svg>
      <div class="tcard" id="k1" style="left:840px;top:380px"><div class="id">CONTRACT · C-2601</div><div class="nm">门户 API 契约</div><div class="st doing">draft → review</div></div>
      <div class="tcard" id="k2" style="left:840px;top:560px"><div class="id">WORK · T-2601-SET</div><div class="nm">重构任务包 ×12</div><div class="st doing">backlog</div></div>
      <div class="rt os" style="right:150px;top:330px;width:460px" id="rt"><div class="nm">㸸绳 OuSheng</div><div class="en">ORGANIZATION RUNTIME</div><div class="ds">上绳 · 领活 · 收尾<br>接管执行</div></div>
    `;
    const q = (id) => root.querySelector(id);
    return { dc: q('#dc'), flow: q('#flow'), ks: [q('#k1'), q('#k2')], rt: q('#rt') };
  },
  update(t, r) {
    const dIn = easeOutBack(t, 0.4, 1.3);
    r.dc.style.opacity = dIn;
    r.dc.style.transform = `translateX(${(1 - dIn) * -40}px)`;

    r.flow.style.opacity = smooth(t, 3.9, 4.6);
    const kT = [4.4, 5.2];
    r.ks.forEach((k, i) => {
      const o = easeOutBack(t, kT[i], kT[i] + 0.6);
      k.style.opacity = o;
      const slide = clamp(inv(t, kT[i], kT[i] + 1.0));
      k.style.left = `${840 + slide * 190}px`;
    });

    const rIn = easeOutBack(t, 7.6, 8.8);
    r.rt.style.opacity = rIn;
    r.rt.style.transform = `translateY(${(1 - rIn) * 34}px)`;
    const glow = t > 8.5 ? 0.12 + 0.05 * Math.sin((t - 8.5) * 3) : 0;
    r.rt.style.boxShadow = `0 0 50px rgba(45,212,191,${glow})`;
  },
};
