import { clamp, inv, smooth, easeOutBack, pop } from '../util.js';

export default {
  id: 's03',
  num: 3,
  act: '幕二 · 组织执行',
  title: '起方案 · designs/',
  start: 42.282,
  duration: 14.88,
  captions: [
    { t0: 0.65, t1: 3.53, text: '偶绳第一件事：<span class="hl">起方案</span>。' },
    { t0: 3.78, t1: 9.70, text: '<span class="hl">designs</span> 目录下，方案轮次展开：架构选型、接口拆分、里程碑。' },
    { t0: 9.95, t1: 13.93, text: '方案是草稿，标记 <span class="amber">draft</span>，等一个人。' },
  ],
  build(root) {
    const round = (id, nm, ds) => `
      <div class="panel" id="${id}" style="left:var(--x);top:340px;width:440px;padding:24px 30px;opacity:0">
        <div style="font-family:var(--mono);font-size:15px;color:#64748b" class="rn">R1 · draft</div>
        <div style="margin-top:8px;font-size:24px;font-weight:800;color:#E6EDF3" class="rn2">${nm}</div>
        <div style="margin-top:8px;font-size:17px;color:#94A3B8;line-height:1.6" class="rn3">${ds}</div>
      </div>`;
    root.innerHTML = `
      <div style="position:absolute;left:230px;top:210px;font-family:var(--mono);font-size:22px;color:#2DD4BF;opacity:0" id="path">㸸绳 㸸 designs/D-2601/ · 3 轮讨论 · 全程留痕</div>
      ${round('d1', '架构选型', '微服务拆分 · 事件驱动 · 网关收敛', '--x:230px')}
      ${round('d2', '接口拆分', '契约先行 · breaking 需 human ack', '--x:740px')}
      ${round('d3', '里程碑', 'M1 骨架 · M2 联调 · M3 交付', '--x:1250px')}
      <div style="position:absolute;left:0;right:0;top:600px;text-align:center" id="waitWrap">
        <span style="font-size:30px;color:#fcd34d;font-weight:800;letter-spacing:.12em;opacity:0;display:inline-block;border:2px solid rgba(251,191,36,.55);border-radius:12px;padding:12px 30px;background:rgba(251,191,36,.06)" id="wait">DRAFT · 等一个人拍板</span>
      </div>
    `;
    return {
      path: root.querySelector('#path'),
      ds: [root.querySelector('#d1'), root.querySelector('#d2'), root.querySelector('#d3')],
      wait: root.querySelector('#wait'),
    };
  },
  update(t, r) {
    r.path.style.opacity = smooth(t, 0.4, 1.2);
    const dt = [0.8, 3.9, 5.6];
    r.ds.forEach((d, i) => {
      const o = easeOutBack(t, dt[i], dt[i] + 0.6);
      d.style.opacity = o;
      d.style.transform = `translateY(${(1 - o) * 30}px)`;
    });
    const wIn = easeOutBack(t, 10.1, 11.2);
    r.wait.style.opacity = wIn;
    r.wait.style.transform = `scale(${0.85 + 0.15 * wIn}) rotate(-1.5deg)`;
    const breathe = 1 + 0.015 * Math.sin(t * 2.2);
    if (t > 11.2) r.wait.style.transform = `scale(${breathe}) rotate(-1.5deg)`;
  },
};
