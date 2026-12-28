import { clamp, inv, smooth, easeInOut, easeOutBack, pop } from '../util.js';

// MOSS 决策 / OuSheng 组织执行 / MoDou 独立验收 —— 三 Runtime 各司其职
export default {
  id: 's10',
  num: 10,
  act: '幕四 · 定位',
  title: '三个 Runtime · 各司其职',
  start: 176.048,
  duration: 15.64,
  captions: [
    { t0: 0.45, t1: 4.76, text: '在统一体系里，三个运行时，各司其职。' },
    { t0: 4.81, t1: 10.31, text: '<span class="hl">MOSS</span> 负责决策，<span class="hl">㸸绳</span>负责组织执行，墨斗负责独立验收。' },
    { t0: 10.36, t1: 14.94, text: '决策不被执行者评级，执行不被决策者美化。' },
  ],

  build(root) {
    root.innerHTML = `
      <div class="s10-pillars">
        <div class="s10-p" id="pM">
          <div class="ic">🏛️</div>
          <div class="nm">MOSS</div>
          <div class="en">DECISION RUNTIME</div>
          <div class="ds">决策形成、治理与版本化，<br>接收验收反馈后决定<br>继续 / 调整 / 终止。</div>
        </div>
        <div class="s10-p" id="pO">
          <div class="ic">🪢</div>
          <div class="nm">OuSheng 㸸绳</div>
          <div class="en">ORGANIZATION RUNTIME</div>
          <div class="ds">任务组织、Agent 协作、<br>执行与证据提交，<br>Builder 是被评估的插件。</div>
        </div>
        <div class="s10-p modou" id="pD">
          <div class="ic">🪵</div>
          <div class="nm">MoDou 墨斗</div>
          <div class="en">ASSURANCE RUNTIME</div>
          <div class="ds">Tester 验证 + Analyzer 偏差分析，<br>独立给出可核验的<br>验收结论。</div>
        </div>
      </div>
      <svg class="s10-flow" viewBox="0 0 1920 1080" style="inset:0" preserveAspectRatio="none">
        <path d="M690 500 L736 500" stroke="rgba(148,163,184,.6)" stroke-width="3" marker-end="url(#arr)" id="f1"/>
        <path d="M1184 500 L1230 500" stroke="rgba(148,163,184,.6)" stroke-width="3" marker-end="url(#arr)" id="f2"/>
        <path d="M1460 800 C 1460 930, 460 930, 460 810" stroke="rgba(245,158,11,.7)" stroke-width="3" stroke-dasharray="5 9" fill="none" marker-end="url(#arrA)" id="f3"/>
      </svg>
      <div class="s10-tag" id="s10Tag">决策 ← <b>可核验的验收结论</b> ← 执行</div>
    `;
    const q = (id) => root.querySelector(id);
    root.querySelector('svg.s10-flow').style.opacity = '1';
    return { pM: q('#pM'), pO: q('#pO'), pD: q('#pD'), f1: q('#f1'), f2: q('#f2'), f3: q('#f3'), tag: q('#s10Tag') };
  },

  update(t, r) {
    const inN = (n, at) => {
      const p = easeOutBack(t, at, at + 0.6);
      n.style.opacity = p;
      n.style.transform = n.classList.contains('modou')
        ? `translateY(${(1 - p) * 40 - 16}px)`
        : `translateY(${(1 - p) * 40}px)`;
    };
    inN(r.pM, 0.6);
    inN(r.pO, 1.1);
    inN(r.pD, 1.6);

    r.f1.style.opacity = smooth(t, 5.4, 6.0);
    r.f2.style.opacity = smooth(t, 6.4, 7.0);
    r.f3.style.opacity = smooth(t, 8.6, 9.4);

    const tagIn = smooth(t, 10.6, 11.6);
    r.tag.style.opacity = tagIn;
    r.tag.style.transform = `translateY(${(1 - tagIn) * 22}px)`;

    // modou pillar glow breathing
    const glow = t > 2.2 ? 0.16 + 0.06 * Math.sin((t - 2.2) * 2.2) : 0.16;
    r.pD.style.boxShadow = `0 0 50px rgba(45,212,191,${glow})`;
  },
};
