import { clamp, inv, smooth, easeInOut, easeOutBack, pop } from '../util.js';

// 交付物 → Verifier → Analyzer → Assessment ⇢ MOSS 反馈；Builder 虚线交付，不参与判定
export default {
  id: 's04',
  num: 4,
  act: '幕二 · 是什么',
  title: '评估链路总览',
  start: 38.714,
  duration: 30.468,
  captions: [
    { t0: 0.45, t1: 5.90, text: '既有交付物，加上规格文档与验收标准，进入评估链路。' },
    { t0: 5.95, t1: 13.79, text: '<span class="hl">Verifier</span> 只读运行测试，test_pass_rate 是确定性的<span class="hl">地面真值</span>。' },
    { t0: 13.84, t1: 18.54, text: '<span class="vio">Analyzer</span> 做语义偏差分析，只产出<span class="vio">发现与建议</span>。' },
    { t0: 18.59, t1: 23.72, text: '最后按验收证据，登记<span class="hl">四态结论</span>，反馈给上层决策。' },
    { t0: 23.77, t1: 29.72, text: '而 <span class="warn">Builder</span>，只作为被评估的插件交付代码，<span class="warn">不参与任何评估判定</span>。' },
  ],

  build(root) {
    const node = (cls, ic, nm, ds) => `
      <div class="s4-node ${cls}" style="left:var(--x);top:var(--y)" id="${'n' + cls}">
        <div class="ic">${ic}</div>
        <div class="nm">${nm}</div>
        <div class="ds">${ds}</div>
      </div>`;
    root.innerHTML = `
      <svg class="s4-edge" viewBox="0 0 1920 1080" style="inset:0" preserveAspectRatio="none">
        <defs>
          <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0 0 L10 5 L0 10 z" fill="rgba(148,163,184,.7)"/>
          </marker>
          <marker id="arrT" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0 0 L10 5 L0 10 z" fill="rgba(45,212,191,.9)"/>
          </marker>
          <marker id="arrA" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0 0 L10 5 L0 10 z" fill="rgba(245,158,11,.9)"/>
          </marker>
        </defs>
        <g id="eDeliv"><path d="M480 420 L560 420" marker-end="url(#arr)" opacity="0"/></g>
        <g id="eVer"><path d="M860 420 L940 420" marker-end="url(#arr)" opacity="0"/></g>
        <g id="eAna"><path d="M1250 420 L1330 420" marker-end="url(#arr)" opacity="0"/></g>
        <g id="eFeed"><path d="M1490 340 C 1620 340, 1620 210, 1490 210" marker-end="url(#arrA)" opacity="0"/></g>
        <g id="eBuild"><path d="M350 665 L350 560 C 350 500, 340 470, 340 452" marker-end="url(#arrT)" opacity="0"/></g>
      </svg>

      ${node('deliv', '📦', '既有交付物', 'DESIGN.md · 代码 · 测试<br>规格文档 + 验收标准')}
      ${node('v', '🧪', 'Verifier', '只读运行 pytest<br>不生成 · 不回写')}
      ${node('a', '🔍', 'Analyzer', '语义偏差分析<br>finding + severity')}
      ${node('as', '📋', 'Assessment', 'PASS / DEVIATION<br>INCONCLUSIVE / BLOCKED')}
      ${node('m', '🏛️', 'MOSS', '决策 Runtime<br>继续 / 调整 / 终止', 'm')}
      ${node('b', '🔧', 'Builder', '被评估的执行插件<br>生成 / 修复')}

      <div class="s4-buildbadge" id="s4Badge">不参与评估判定</div>
      <div class="s4-findtags" id="s4Tags"></div>
    `;
    // position nodes via CSS vars
    const pos = {
      deliv: [170, 360], v: [565, 360], a: [955, 360], as: [1345, 360],
      m: [1345, 130], b: [170, 660],
    };
    for (const k in pos) {
      const n = root.querySelector('#n' + k);
      n.style.setProperty('--x', pos[k][0] + 'px');
      n.style.setProperty('--y', pos[k][1] + 'px');
    }
    // finding tags around Analyzer
    const tags = ['OMISSION', 'SEMANTIC_DRIFT', 'CONSTRAINT_VIOLATION', 'EVIDENCE_GAP'];
    const tagPos = [[920, 305], [1000, 548], [700, 268], [760, 592]];
    const host = root.querySelector('#s4Tags');
    tags.forEach((tx, i) => {
      const el = document.createElement('div');
      el.className = 's4-findtag';
      el.textContent = tx;
      el.style.left = tagPos[i][0] + 'px';
      el.style.top = tagPos[i][1] + 'px';
      host.appendChild(el);
    });
    const q = (id) => root.querySelector(id);
    const svg = root.querySelector('svg.s4-edge');
    svg.style.opacity = '1';
    return {
      nodes: Object.fromEntries(['deliv', 'v', 'a', 'as', 'm', 'b'].map(k => [k, q('#n' + k)])),
      edges: { deliv: q('#eDeliv path'), ver: q('#eVer path'), ana: q('#eAna path'), feed: q('#eFeed path'), build: q('#eBuild path') },
      badge: q('#s4Badge'),
      tags: [...host.children],
    };
  },

  update(t, r) {
    const pop = (k, at) => {
      const p = easeOutBack(t, at, at + 0.6);
      const n = r.nodes[k];
      n.style.opacity = p;
      n.style.transform = `translateY(${(1 - p) * 22}px)`;
      return p;
    };
    const edge = (e, at, o = 1) => { r.edges[e].style.opacity = smooth(t, at, at + 0.5) * o; };

    // line 1: deliverables enter
    pop('deliv', 0.7);
    edge('deliv', 4.6);

    // line 2: verifier = ground truth
    pop('v', 6.1);
    edge('ver', 9.5);
    const vGlow = t > 6.7 && t < 13.8 ? 0.5 + 0.3 * Math.sin((t - 6.7) * 4) : 0;
    r.nodes.v.style.boxShadow = `0 0 ${30 + vGlow * 40}px rgba(52,211,153,${0.14 + vGlow * 0.12})`;

    // line 3: analyzer + finding tags
    pop('a', 14.0);
    edge('ana', 16.2);
    const tagT = [14.4, 15.0, 15.6, 16.2];
    r.tags.forEach((tg, i) => {
      const p = easeOutBack(t, tagT[i], tagT[i] + 0.45);
      tg.style.opacity = p;
      tg.style.transform = `scale(${0.6 + 0.4 * p})`;
    });

    // line 4: assessment + feedback to MOSS
    pop('as', 18.8);
    edge('feed', 21.4);
    pop('m', 22.3);

    // line 5: builder + dashed delivery + badge
    pop('b', 24.2);
    edge('build', 25.4);
    const bIn = easeOutBack(t, 26.6, 27.6);
    r.badge.style.opacity = bIn;
    r.badge.style.transform = `scale(${0.7 + 0.3 * bIn}) rotate(-2deg)`;
    const pulse = 0.75 + 0.25 * Math.sin((t - 26.6) * 5);
    r.badge.style.opacity = bIn * (t > 26.6 ? pulse : 0);
    r.badge.style.left = '420px';
    r.badge.style.top = '780px';

    // gentle camera drift
    const drift = Math.sin(t * 0.5) * 6;
    r.nodes.deliv.style.marginTop = drift * 0.4 + 'px';
  },
};
