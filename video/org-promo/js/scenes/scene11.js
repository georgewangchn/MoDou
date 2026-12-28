import { smooth, easeOutBack, clamp, inv } from '../util.js';

export default {
  id: 's11',
  num: 11,
  act: '幕五 · 闭环',
  title: '这就是智能组织',
  start: 156.18,
  duration: 12.192,
  captions: [
    { t0: 0.65, t1: 5.23, text: '决策<span class="warn">不被执行者评级</span>，执行<span class="warn">不被决策者美化</span>。' },
    { t0: 5.48, t1: 8.40, text: '人，只在<span class="amber">关键处拍板</span>。' },
    { t0: 8.65, t1: 11.24, text: '这就是，<span class="hl">智能组织</span>。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="panel" style="left:360px;top:280px;width:1200px;padding:44px 60px;text-align:center;opacity:0" id="law">
        <div style="font-size:38px;font-weight:800;color:#E6EDF3;line-height:1.8">决策不被<span style="color:#f87171">执行者</span>评级<br>执行不被<span style="color:#f87171">决策者</span>美化</div>
        <div style="margin-top:22px;font-size:24px;color:#94A3B8;letter-spacing:.1em" id="human">人，只在关键处拍板</div>
      </div>
      <div style="position:absolute;left:0;right:0;top:700px;text-align:center" id="bigWrap">
        <span style="font-size:72px;font-weight:800;letter-spacing:.24em;color:var(--os);opacity:0;display:inline-block;text-shadow:0 0 40px rgba(45,212,191,.3)" id="big">智能组织</span>
      </div>
    `;
    return { law: root.querySelector('#law'), human: root.querySelector('#human'), big: root.querySelector('#big') };
  },
  update(t, r) {
    const lIn = smooth(t, 0.5, 1.6);
    r.law.style.opacity = lIn;
    r.law.style.transform = `translateY(${(1 - lIn) * 30}px)`;
    const hIn = smooth(t, 5.6, 6.6);
    r.human.style.opacity = hIn;
    const bIn = easeOutBack(t, 8.7, 10.0);
    r.big.style.opacity = bIn;
    r.big.style.transform = `scale(${0.85 + 0.15 * bIn})`;
    r.big.style.textShadow = `0 0 ${30 + 20 * Math.sin(t * 2.4)}px rgba(45,212,191,.35)`;
  },
};
