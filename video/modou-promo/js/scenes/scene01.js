import { clamp, inv, smooth, easeInOut, easeOutBack, easeOut, pop } from '../util.js';

// 墨斗（ink reel）+ 拉线 + 弹线，落出品牌标题
export default {
  id: 's01',
  num: 1,
  act: '幕一 · 为什么',
  title: '一根墨线',
  start: 0,
  duration: 9.378,
  hideHud: true,
  captions: [
    { t0: 0.45, t1: 3.88, text: '木匠下料之前，先弹一根<span class="hl">墨线</span>。' },
    { t0: 3.93, t1: 8.63, text: '墨斗不改变木头，只让你看清，<span class="hl">直，还是不直</span>。' },
  ],

  build(root) {
    root.innerHTML = `
      <svg class="s1-reel" viewBox="0 0 150 150" id="s1Reel">
        <circle cx="75" cy="75" r="58" fill="rgba(13,19,26,.92)" stroke="rgba(148,163,184,.4)" stroke-width="3"/>
        <circle cx="75" cy="75" r="20" fill="rgba(45,212,191,.15)" stroke="rgba(45,212,191,.7)" stroke-width="3"/>
        <circle cx="75" cy="75" r="6" fill="#2DD4BF"/>
        <line x1="75" y1="17" x2="75" y2="133" stroke="rgba(148,163,184,.25)" stroke-width="2"/>
        <line x1="17" y1="75" x2="133" y2="75" stroke="rgba(148,163,184,.25)" stroke-width="2"/>
        <path d="M75 75 L142 108" stroke="#2DD4BF" stroke-width="4" stroke-linecap="round" id="s1ReelLine"/>
      </svg>
      <div class="s1-inkline" id="s1LineWrap">
        <div class="slack" id="s1Slack"></div>
        <div class="taut" id="s1Taut"></div>
      </div>
      <svg class="s1-snap" viewBox="0 0 1920 90" id="s1Snap">
        <g id="s1SnapG">
          <path d="M420 10 L400 34 L436 40" stroke="#2DD4BF" stroke-width="3" fill="none" opacity=".85"/>
          <path d="M760 6 L742 30 L778 34" stroke="#2DD4BF" stroke-width="3" fill="none" opacity=".65"/>
          <path d="M1120 8 L1104 32 L1140 36" stroke="#2DD4BF" stroke-width="3" fill="none" opacity=".7"/>
          <path d="M1480 6 L1462 30 L1498 34" stroke="#2DD4BF" stroke-width="3" fill="none" opacity=".55"/>
        </g>
      </svg>
      <div class="s1-title-wrap" id="s1TitleWrap">
        <div class="s1-brand">MoDou <span class="zh">墨斗</span></div>
        <div class="s1-sub">ASSURANCE RUNTIME · 独立验收运行时</div>
        <div class="s1-tagline">Tester 确定性验证 + Analyzer 偏差分析</div>
      </div>
    `;
    return {
      reel: root.querySelector('#s1Reel'),
      reelLine: root.querySelector('#s1ReelLine'),
      slack: root.querySelector('#s1Slack'),
      taut: root.querySelector('#s1Taut'),
      snap: root.querySelector('#s1Snap'),
      snapG: root.querySelector('#s1SnapG'),
      titleWrap: root.querySelector('#s1TitleWrap'),
    };
  },

  update(t, r) {
    // reel slides in from left
    const reelIn = smooth(t, 0.1, 0.9);
    r.reel.style.opacity = reelIn;
    r.reel.style.transform = `translateX(${(1 - reelIn) * -120}px)`;

    // phase A (0.3 - 3.6): slack line sagging, pulled right
    const pull = smooth(t, 0.5, 3.3);
    r.slack.style.opacity = pull * (t < 3.9 ? 1 : 0);
    const sag = (1 - pull) * 26 + 6;
    r.slack.style.transform = `translateY(${sag}px) scaleY(${0.28 + 0.5 * pull})`;
    r.slack.style.width = `${300 + pull * 1300}px`;

    // phase B (3.85 - 4.15): SNAP — taut teal line shoots across
    const snapT = clamp(inv(t, 3.82, 4.14));
    r.taut.style.width = `${snapT * 1600}px`;
    const shake = pop(t, 3.95, 6) * 9;
    const snapFlash = pop(t, 3.9, 5);
    r.snapG.style.opacity = t > 3.82 && t < 5.6 ? (0.7 * Math.exp(-(t - 3.9) * 1.2)) : 0;
    r.snapG.style.transform = `translateY(${(t - 3.9) * -26}px)`;

    // whole world shakes at snap
    const jolt = pop(t, 3.88, 7) * 5;
    r.titleWrap.style.transform = `translate(${jolt}px, ${jolt * 0.4}px)`;

    // title rises after snap
    const tIn = easeOutBack(t, 4.15, 5.15);
    r.titleWrap.style.opacity = tIn;
    r.titleWrap.style.marginTop = `${(1 - tIn) * 30}px`;
    r.titleWrap.style.filter = `brightness(${0.7 + 0.3 * tIn + snapFlash * 0.5})`;

    // taut line settles then fades under title
    const tautFade = 1 - smooth(t, 6.6, 8.4);
    r.taut.style.opacity = tautFade * (0.55 + 0.45 * Math.sin(t * 2));
    r.slack.style.opacity = t < 3.85 ? pull : (1 - smooth(t, 3.85, 4.2)) * pull;

    // reel gently exits downward
    const reelOut = smooth(t, 7.2, 8.8);
    r.reel.style.opacity = reelIn * (1 - reelOut);
    r.reel.style.transform = `translateX(${(1 - reelIn) * -120}px) translateY(${reelOut * 60}px)`;
  },
};
