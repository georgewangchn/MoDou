import { clamp, inv, smooth, easeOutBack, pop } from '../util.js';

export default {
  id: 's04',
  num: 4,
  act: '幕二 · 组织执行',
  title: 'PM 拍板 · draft → agreed',
  start: 57.162,
  duration: 14.088,
  captions: [
    { t0: 0.65, t1: 4.05, text: '<span class="md">拍板门</span>：方案定稿，必须<span class="amber">人决定</span>。' },
    { t0: 4.30, t1: 8.16, text: 'PM 审完三轮讨论，点击 <span class="hl">agreed</span>。' },
    { t0: 8.41, t1: 13.14, text: '从这一刻起，方案成为<span class="hl">共识</span>，全网开工即见。' },
  ],
  build(root) {
    root.innerHTML = `
      <div class="panel" style="left:330px;top:230px;width:800px;padding:30px 40px;opacity:0" id="plan">
        <div style="font-family:var(--mono);font-size:15px;color:#64748b">designs/D-2601/architecture.md · R3</div>
        <div style="margin-top:10px;font-size:26px;font-weight:800;color:#E6EDF3">门户 2.0 · 架构方案</div>
        <div style="margin-top:12px;font-size:18px;color:#94A3B8;line-height:1.7">三轮讨论：22 条意见 · 已收敛<br>事件驱动 + 网关收敛 + 契约先行</div>
        <div style="margin-top:18px;display:flex;gap:14px;align-items:center">
          <span class="mono" id="stBadge" style="font-size:16px;border:1.5px solid rgba(251,191,36,.6);color:#fcd34d;border-radius:8px;padding:4px 14px">draft</span>
          <span id="btn" style="font-family:var(--mono);font-size:17px;border:1.5px solid rgba(167,139,250,.7);color:#c4b5fd;border-radius:9px;padding:7px 22px;opacity:0;background:rgba(167,139,250,.08)">✓ decide → agreed（仅人可点）</span>
        </div>
      </div>
      <div class="gate" style="left:1360px;top:430px" id="gate"><div class="lintel">拍板门</div></div>
      <div class="person" style="left:1620px;top:520px;width:66px" id="pm"><div class="head"></div><div class="body"></div><div class="label">PM · 人</div></div>
      <svg viewBox="0 0 1920 1080" style="position:absolute;inset:0;width:100%;height:100%">
        <path d="M 1140 430 C 1260 430, 1290 460, 1350 480" stroke="rgba(167,139,250,.7)" stroke-width="3" fill="none" id="lk" opacity="0"/>
      </svg>
      <div style="position:absolute;left:0;right:0;top:700px;text-align:center;font-size:28px;color:#34D399;letter-spacing:.12em;opacity:0" id="done">✓ agreed · 方案成为共识 · 全网开工即见</div>
    `;
    const q = (id) => root.querySelector(id);
    return { plan: q('#plan'), stBadge: q('#stBadge'), btn: q('#btn'), gate: q('#gate'), pm: q('#pm'), lk: q('#lk'), done: q('#done') };
  },
  update(t, r) {
    const pIn = smooth(t, 0.4, 1.3);
    r.plan.style.opacity = pIn;
    r.plan.style.transform = `translateY(${(1 - pIn) * 30}px)`;
    const gIn = easeOutBack(t, 0.9, 1.8);
    r.gate.style.opacity = gIn;
    const pmIn = smooth(t, 1.3, 2.1);
    r.pm.style.opacity = pmIn;

    const bIn = smooth(t, 4.5, 5.3);
    r.btn.style.opacity = bIn;
    // PM steps to button, clicks at 6.4
    const walk = clamp(inv(t, 5.6, 6.3));
    r.pm.style.left = `${1620 - walk * 380}px`;
    const click = pop(t, 6.45, 8);
    if (t >= 6.45) {
      r.btn.style.transform = `scale(${1 - click * 0.06})`;
      r.btn.style.background = 'rgba(167,139,250,.3)';
    }
    if (t >= 6.8) {
      r.stBadge.textContent = 'agreed ✓';
      r.stBadge.style.color = '#34D399';
      r.stBadge.style.borderColor = 'rgba(52,211,153,.6)';
      r.gate.classList.add('lit');
    }
    r.lk.style.opacity = smooth(t, 7.0, 7.6);
    const dIn = smooth(t, 8.6, 9.8);
    r.done.style.opacity = dIn;
  },
};
