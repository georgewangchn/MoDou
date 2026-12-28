import { clamp, inv, smooth, easeOutBack, pop, rand } from '../util.js';

export default {
  id: 's05',
  num: 5,
  act: '幕二 · 组织执行',
  title: '领任务 · 各自领活',
  start: 71.25,
  duration: 15.264,
  captions: [
    { t0: 0.65, t1: 5.13, text: '任务卡挂上绳，四台机器的 AI <span class="hl">各自领活</span>。' },
    { t0: 5.38, t1: 9.65, text: '前端领组件，后端领接口，测试领用例。' },
    { t0: 9.90, t1: 14.31, text: '没有人在中间传话，<span class="hl">绳上状态，实时可见</span>。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="rope" style="left:190px;top:280px;width:1540px" id="rope"></div>
      <div class="tcard" style="left:280px;top:360px" id="t1"><div class="id">T-2601-01</div><div class="nm">门户组件库</div><div class="st" id="st1">backlog</div></div>
      <div class="tcard" style="left:760px;top:360px" id="t2"><div class="id">T-2601-02</div><div class="nm">订单 API</div><div class="st" id="st2">backlog</div></div>
      <div class="tcard" style="left:1240px;top:360px" id="t3"><div class="id">T-2601-03</div><div class="nm">联调用例集</div><div class="st" id="st3">backlog</div></div>
      <svg viewBox="0 0 1920 1080" style="position:absolute;inset:0;width:100%;height:100%">
        <path d="M 395 500 C 395 640, 460 660, 545 668" stroke="rgba(45,212,191,.6)" stroke-width="3" fill="none" id="l1" opacity="0"/>
        <path d="M 875 500 C 875 640, 940 660, 1025 668" stroke="rgba(45,212,191,.6)" stroke-width="3" fill="none" id="l2" opacity="0"/>
        <path d="M 1355 500 C 1355 640, 1420 660, 1505 668" stroke="rgba(45,212,191,.6)" stroke-width="3" fill="none" id="l3" opacity="0"/>
      </svg>
      <div class="chip" style="position:absolute;left:430px;top:660px" id="m1">🖥 前端机 · AI</div>
      <div class="chip" style="position:absolute;left:910px;top:660px" id="m2">🖥 后端机 · AI</div>
      <div class="chip" style="position:absolute;left:1390px;top:660px" id="m3">🖥 测试机 · AI</div>
      <div style="position:absolute;left:0;right:0;top:810px;text-align:center;font-size:24px;color:#64748b;opacity:0" id="live">绳上状态实时同步 · 无需人工转达</div>
    `;
    const q = (id) => root.querySelector(id);
    return {
      rope: q('#rope'),
      ts: [q('#t1'), q('#t2'), q('#t3')], sts: [q('#st1'), q('#st2'), q('#st3')],
      ls: [q('#l1'), q('#l2'), q('#l3')], ms: [q('#m1'), q('#m2'), q('#m3')], live: q('#live'),
    };
  },
  update(t, r) {
    const rp = smooth(t, 0.3, 1.1);
    r.rope.style.opacity = 0.15 + 0.5 * rp;
    r.rope.style.transform = `scaleX(${rp})`;
    r.rope.style.transformOrigin = 'left center';

    const tt = [1.2, 5.6, 6.6];
    r.ts.forEach((c, i) => {
      const o = easeOutBack(t, tt[i], tt[i] + 0.55);
      c.style.opacity = o;
      c.style.transform = `translateY(${(1 - o) * 26}px)`;
    });
    r.ms.forEach((m, i) => { m.style.opacity = smooth(t, 5.7 + i * 0.4, 6.1 + i * 0.4); });
    r.ls.forEach((l, i) => { l.style.opacity = smooth(t, 6.4 + i * 0.4, 6.9 + i * 0.4); });

    const sT = [7.2, 7.8, 8.4];
    r.sts.forEach((s, i) => {
      if (t >= sT[i]) { s.textContent = '● doing · ' + ['前端机', '后端机', '测试机'][i]; s.className = 'st doing'; }
    });

    const lIn = smooth(t, 10.1, 11.3);
    r.live.style.opacity = lIn;
  },
};
