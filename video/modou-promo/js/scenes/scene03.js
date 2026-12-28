import { clamp, inv, smooth, easeInOut, easeOutBack, pop } from '../util.js';

// 左：生成闭环自评（红区）｜右：独立评估（绿区）｜中间墨线墙
export default {
  id: 's03',
  num: 3,
  act: '幕二 · 是什么',
  title: '评估，独立出来',
  start: 24.25,
  duration: 14.464,
  captions: [
    { t0: 0.45, t1: 4.43, text: '墨斗把评估，从生成闭环里<span class="hl">独立出来</span>。' },
    { t0: 4.48, t1: 9.76, text: '测试由 <span class="hl">Tester 只读执行</span>，事实与生成，彻底分离。' },
    { t0: 9.81, t1: 13.71, text: '评估的证据，<span class="hl">永远不来自被评估的一方</span>。' },
  ],

  build(root) {
    root.innerHTML = `
      <div class="s3-head" id="s3Head">评估 ≠ 生成</div>

      <div class="s3-left" id="s3Left">
        <div class="s3-zone bad">
          <div class="s3-zone-label">生成闭环 · 被评估</div>
        </div>
        <div class="s3-node" style="top:70px" id="s3L1"><b>Builder</b><span class="selftag">自我声明</span><br>生成 / 修复代码</div>
        <div class="s3-node" style="top:220px" id="s3L2"><b>自测</b><span class="selftag">同一方执行</span><br>自己跑、自己看</div>
        <div class="s3-node" style="top:370px" id="s3L3"><b>自评</b><span class="selftag">不可采信</span><br>“测试全过，完成”</div>
        <svg class="s3-loop-arrow" viewBox="0 0 620 60" style="left:100px;top:158px;width:420px" id="s3La1">
          <path d="M310 6 C 420 10, 420 44, 316 52" stroke="rgba(239,68,68,.6)" stroke-width="3" fill="none" stroke-dasharray="7 7"/>
        </svg>
        <svg class="s3-loop-arrow" viewBox="0 0 620 60" style="left:100px;top:308px;width:420px" id="s3La2">
          <path d="M310 6 C 420 10, 420 44, 316 52" stroke="rgba(239,68,68,.6)" stroke-width="3" fill="none" stroke-dasharray="7 7"/>
        </svg>
      </div>

      <div class="s3-wall" id="s3Wall"></div>
      <div class="s3-wall-label" id="s3WallLabel">墨 线 · 独 立 评 估</div>

      <div class="s3-right" id="s3Right">
        <div class="s3-zone good">
          <div class="s3-zone-label">Assurance · 独立评估</div>
        </div>
        <div class="s3-node" style="top:70px" id="s3R1"><b>Tester / Verifier</b><span class="oktag">只读</span><br>只读运行 pytest</div>
        <div class="s3-node" style="top:220px" id="s3R2"><b>Analyzer</b><span class="oktag">语义偏差</span><br>只产出 finding 与建议</div>
        <div class="s3-node" style="top:370px" id="s3R3"><b>Assessment</b><span class="oktag">四态结论</span><br>按验收证据登记</div>
        <svg class="s3-loop-arrow" viewBox="0 0 620 60" style="left:100px;top:158px;width:420px" id="s3Ra1">
          <path d="M310 6 C 200 10, 200 44, 304 52" stroke="rgba(45,212,191,.6)" stroke-width="3" fill="none" stroke-dasharray="7 7"/>
        </svg>
        <svg class="s3-loop-arrow" viewBox="0 0 620 60" style="left:100px;top:308px;width:420px" id="s3Ra2">
          <path d="M310 6 C 200 10, 200 44, 304 52" stroke="rgba(45,212,191,.6)" stroke-width="3" fill="none" stroke-dasharray="7 7"/>
        </svg>
      </div>

      <div class="s3-foot" id="s3Foot">证据，永远不来自被评估的一方</div>
    `;
    const q = (id) => root.querySelector(id);
    return {
      head: q('#s3Head'),
      left: q('#s3Left'), right: q('#s3Right'),
      l: [q('#s3L1'), q('#s3L2'), q('#s3L3')],
      r: [q('#s3R1'), q('#s3R2'), q('#s3R3')],
      la: [q('#s3La1'), q('#s3La2')],
      ra: [q('#s3Ra1'), q('#s3Ra2')],
      wall: q('#s3Wall'), wallLabel: q('#s3WallLabel'),
      foot: q('#s3Foot'),
    };
  },

  update(t, r) {
    r.head.style.opacity = smooth(t, 0.2, 0.9);

    // left zone first
    r.left.style.opacity = smooth(t, 0.4, 1.0);
    const lT = [0.7, 1.2, 1.7];
    r.l.forEach((n, i) => {
      const p = easeOutBack(t, lT[i], lT[i] + 0.5);
      n.style.opacity = p;
      n.style.transform = `translateX(-50%) translateY(${(1 - p) * 18}px)`;
    });
    r.la.forEach((a, i) => { a.style.opacity = smooth(t, 1.5 + i * 0.5, 1.9 + i * 0.5); });

    // wall draws down the middle
    const wall = smooth(t, 2.4, 3.4);
    r.wall.style.opacity = wall;
    r.wall.style.transform = `translateX(-50%) scaleY(${wall})`;
    r.wall.style.transformOrigin = 'top';
    r.wallLabel.style.opacity = smooth(t, 3.0, 3.7);

    // right zone rises
    r.right.style.opacity = smooth(t, 3.4, 4.1);
    const rT = [3.7, 4.2, 4.7];
    r.r.forEach((n, i) => {
      const p = easeOutBack(t, rT[i], rT[i] + 0.5);
      n.style.opacity = p;
      n.style.transform = `translateX(-50%) translateY(${(1 - p) * 18}px)`;
    });
    r.ra.forEach((a, i) => { a.style.opacity = smooth(t, 4.5 + i * 0.5, 4.9 + i * 0.5); });

    // foot line
    const fIn = smooth(t, 10.3, 11.2);
    r.foot.style.opacity = fIn;
    r.foot.style.letterSpacing = `${0.18 + (1 - fIn) * 0.1}em`;
  },
};
