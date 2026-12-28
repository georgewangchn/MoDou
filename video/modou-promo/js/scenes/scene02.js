import { clamp, inv, smooth, easeInOut, easeOutBack, pop, rand } from '../util.js';

// AI 窗口自评全绿 → 揭示：同一系统自评
export default {
  id: 's02',
  num: 2,
  act: '幕一 · 为什么',
  title: '被评估方不能自证合格',
  start: 9.378,
  duration: 14.872,
  captions: [
    { t0: 0.45, t1: 5.87, text: 'AI 帮你写完了整个项目，然后告诉你：<span class="hl">测试全过，任务完成</span>。' },
    { t0: 5.92, t1: 10.91, text: '可这些绿色的对勾，全部来自<span class="warn">生成代码的同一个系统</span>。' },
    { t0: 10.96, t1: 14.12, text: '<span class="warn">被评估方，不能自证合格。</span>' },
  ],

  build(root) {
    root.innerHTML = `
      <div class="win s2-win" id="s2Win">
        <div class="win-bar"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span>
          <span class="win-title">AI Builder · my_project</span></div>
        <div class="win-body s2-chat">
          <div class="s2-msg user" id="s2MsgU">帮我实现订单服务的全部功能，并保证质量。</div>
          <div class="s2-msg ai" id="s2MsgA">好的，我已经完成实现。<span class="done-line" id="s2Done">✅ 任务完成</span>
            <div class="s2-checks">
              <span class="s2-check" id="s2C1">✓ tests 15/15</span>
              <span class="s2-check" id="s2C2">✓ build ok</span>
              <span class="s2-check" id="s2C3">✓ all green</span>
            </div>
          </div>
        </div>
        <div class="win-glow"></div>
      </div>
      <div class="s2-samebadge" id="s2Badge">同一系统 · 自己评自己</div>
      <div class="s2-stamp stamp" id="s2Stamp">？</div>
      <div class="s2-verdict" id="s2Verdict">
        <div class="line">自评的绿勾，不构成验收</div>
        <div class="sub">SELF-ATTESTATION IS NOT ACCEPTANCE</div>
      </div>
    `;
    return {
      win: root.querySelector('#s2Win'),
      msgU: root.querySelector('#s2MsgU'),
      msgA: root.querySelector('#s2MsgA'),
      done: root.querySelector('#s2Done'),
      checks: [1, 2, 3].map(i => root.querySelector(`#s2C${i}`)),
      badge: root.querySelector('#s2Badge'),
      stamp: root.querySelector('#s2Stamp'),
      verdict: root.querySelector('#s2Verdict'),
    };
  },

  update(t, r) {
    const winIn = smooth(t, 0.15, 1.0);
    r.win.style.opacity = winIn;
    r.win.style.transform = `translateY(${(1 - winIn) * 40}px)`;

    const uIn = smooth(t, 0.7, 1.3);
    r.msgU.style.opacity = uIn;
    r.msgU.style.transform = `translateY(${(1 - uIn) * 16}px)`;

    const aIn = smooth(t, 1.9, 2.6);
    r.msgA.style.opacity = aIn;
    r.msgA.style.transform = `translateY(${(1 - aIn) * 16}px)`;

    // done-line types in
    const dIn = clamp(inv(t, 2.9, 3.5));
    r.done.style.opacity = dIn;

    // green checks pop 3.6 / 4.1 / 4.6
    const ct = [3.6, 4.1, 4.6];
    r.checks.forEach((c, i) => {
      const p = easeOutBack(t, ct[i], ct[i] + 0.5);
      c.style.opacity = p;
      c.style.transform = `scale(${0.5 + 0.5 * p})`;
    });

    // 5.9s: badge slams in — same system
    const bIn = easeOutBack(t, 6.0, 6.75);
    r.badge.style.opacity = bIn;
    r.badge.style.transform = `rotate(6deg) scale(${0.6 + 0.4 * bIn})`;

    // 7s: stamp "?"
    const sIn = easeOutBack(t, 7.1, 7.9);
    r.stamp.style.opacity = sIn * 0.9;
    r.stamp.style.transform = `rotate(-4deg) scale(${1.8 - 0.8 * sIn})`;
    r.stamp.style.left = `${210 - sIn * 20}px`;

    // verdict at 11s — camera pulls back, window dims, red verdict
    const pull = easeInOut(t, 10.9, 13.2);
    const shake = pop(t, 11.05, 8) * 6;
    r.win.style.opacity = winIn * (1 - smooth(t, 11.2, 13.0) * 0.75);
    r.win.style.transform = `translate(${shake}px, ${(1 - winIn) * 40 - pull * 60}px) scale(${1 - pull * 0.1})`;
    r.badge.style.opacity = bIn * (1 - smooth(t, 11.2, 12.2));
    r.stamp.style.opacity = sIn * 0.9 * (1 - smooth(t, 11.2, 12.2));

    const vIn = smooth(t, 11.1, 12.0);
    r.verdict.style.opacity = vIn;
    r.verdict.style.transform = `translateY(${(1 - vIn) * 24}px)`;
    const glow = 0.35 + 0.2 * Math.sin(t * 3);
    r.verdict.querySelector('.line').style.textShadow = `0 0 ${30 + glow * 30}px rgba(239,68,68,.4)`;
  },
};
