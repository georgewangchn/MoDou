import { clamp, inv, smooth, easeInOut, easeOutBack, pop } from '../util.js';

// 铁律一：事实优先（地面真值）｜铁律二：判断不越权（Analyzer 不覆盖 Verifier）
export default {
  id: 's05',
  num: 5,
  act: '幕二 · 是什么',
  title: '两条铁律',
  start: 69.182,
  duration: 21.854,
  captions: [
    { t0: 0.45, t1: 3.74, text: '两条铁律，撑起整个评估。' },
    { t0: 3.79, t1: 10.33, text: '第一，<span class="hl">事实优先</span>：通过率是机器算出来的，不是任何人声明的。' },
    { t0: 10.38, t1: 16.98, text: '第二，<span class="vio">判断不越权</span>：Analyzer 的推测，覆盖不了 Verifier 的事实。' },
    { t0: 17.03, t1: 21.11, text: '证据不足时，答案不是通过，而是<span class="amber">存疑</span>。' },
  ],

  build(root) {
    root.innerHTML = `
      <div class="s5-card l" id="s5L">
        <div class="s5-num">铁律 01</div>
        <div class="s5-title">事实优先</div>
        <div class="s5-body">test_pass_rate 由 Tester 只读执行得出。<br>同一段代码、同一组测试，任何人重跑结果一致。</div>
        <div class="s5-fact">pytest · <span id="s5Cnt">0</span>/259 passed</div>
        <div class="s5-bar"><i id="s5Bar"></i></div>
        <div class="s5-fact" style="margin-top:14px;border-color:rgba(239,68,68,.5);background:rgba(239,68,68,.05);color:#f87171;font-size:17px;font-family:var(--sans)">“我觉得应该都过了” —— 不构成证据</div>
      </div>

      <div class="s5-card r" id="s5R">
        <div class="s5-num" style="color:var(--violet)">铁律 02</div>
        <div class="s5-title">判断不越权</div>
        <div class="s5-body">Analyzer 产出结构化 finding，只形成发现与建议，<br>语义判断不替代事实验证。</div>
        <div class="s5-finding">[SEMANTIC_DRIFT][HIGH] 实现与规格的返回结构不一致<br>confidence 0.82 · 建议：核对 acceptance A-2</div>
        <div class="s5-block" id="s5Block">✕ 推测不能改写 Verifier 的事实判定</div>
      </div>

      <div class="s5-footer" id="s5F">
        <div class="q">测试全绿，但拿不出验收证据 —— 判 PASS 吗？</div>
        <div class="a"><span class="nope">PASS</span>INCONCLUSIVE · 存疑</div>
      </div>
    `;
    const q = (id) => root.querySelector(id);
    return { l: q('#s5L'), r: q('#s5R'), cnt: q('#s5Cnt'), bar: q('#s5Bar'), block: q('#s5Block'), f: q('#s5F') };
  },

  update(t, r) {
    // cards
    const lIn = smooth(t, 0.5, 1.4);
    r.l.style.opacity = lIn;
    r.l.style.transform = `translateY(${(1 - lIn) * 40}px)`;
    const rIn = smooth(t, 10.6, 11.5);
    r.r.style.opacity = rIn;
    r.r.style.transform = `translateY(${(1 - rIn) * 40}px)`;

    // counter counts up 2.2 - 6.5
    const cp = smooth(t, 2.4, 6.4);
    r.cnt.textContent = Math.round(cp * 259);
    r.bar.style.width = `${cp * 100}%`;

    // block stamp on right card at 14.2
    const bIn = easeOutBack(t, 14.3, 15.1);
    r.block.style.opacity = bIn;
    r.block.style.transform = `scale(${0.8 + 0.2 * bIn}) rotate(-1deg)`;
    const shake = pop(t, 14.35, 7) * 5;
    r.r.style.transform = `translate(${shake}px, ${(1 - rIn) * 40}px)`;

    // footer scenario at 17
    const fIn = smooth(t, 17.2, 18.3);
    r.f.style.opacity = fIn;
    r.f.style.transform = `translateY(${(1 - fIn) * 26}px)`;
    const strike = clamp(inv(t, 18.4, 19.2));
    const nope = r.f.querySelector('.nope');
    nope.style.opacity = strike > 0 ? 1 : 0;
  },
};
