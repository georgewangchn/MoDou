import { clamp, inv, smooth, easeInOut, easeOutBack, rand } from '../util.js';

// 终端打字动画：asr init → 文件清单 → asr doctor → 规格文档 acceptance.yaml
export default {
  id: 's06',
  num: 6,
  act: '幕三 · 怎么用',
  title: '四条命令',
  start: 91.036,
  duration: 16.646,
  captions: [
    { t0: 0.45, t1: 3.27, text: '使用，只需要<span class="hl">四条命令</span>。' },
    { t0: 3.32, t1: 8.74, text: '<span class="hl">asr init</span> 初始化项目，生成规格模板与大模型配置。' },
    { t0: 8.79, t1: 12.08, text: '<span class="hl">asr doctor</span> 做环境预检。' },
    { t0: 12.13, t1: 15.89, text: '规格文档里，写清<span class="hl">每一条验收标准</span>。' },
  ],

  build(root) {
    root.innerHTML = `
      <div class="term s6-term">
        <div class="term-bar"><span class="dot r" style="background:#ff5f57"></span><span class="dot y" style="background:#febc2e"></span><span class="dot g" style="background:#28c840"></span>
          <span class="term-title">~/my_project — zsh</span></div>
        <div class="term-body" id="s6Body"></div>
      </div>
      <div class="s6-steps">
        <div class="s6-step" id="s6St1"><b>1</b> asr init</div>
        <div class="s6-step" id="s6St2"><b>2</b> 配置 LLM</div>
        <div class="s6-step" id="s6St3"><b>3</b> asr doctor</div>
        <div class="s6-step" id="s6St4"><b>4</b> 写验收标准</div>
      </div>
    `;
    return { body: root.querySelector('#s6Body'), steps: [1, 2, 3, 4].map(i => root.querySelector(`#s6St${i}`)) };
  },

  update(t, r) {
    // typewriter script: [time, html] appended progressively
    const L = [
      [0.5, `<span class="t-prompt">$</span> <span class="t-hi">asr init</span> --project my_project\n`],
      [1.6, `<span class="t-dim">→</span> 生成 DESIGN.md <span class="t-ok">✓</span>   opencode.json <span class="t-ok">✓</span>   asr_config.yaml <span class="t-ok">✓</span>\n`],
      [3.4, `\n<span class="t-prompt">$</span> <span class="t-dim"># 编辑 opencode.json，接入任意 OpenAI 兼容模型</span>\n`],
      [4.5, `<span class="t-dim">  vLLM · Ollama · OpenAI · DeepSeek …</span>\n`],
      [8.8, `\n<span class="t-prompt">$</span> <span class="t-hi">asr doctor</span> --project my_project\n`],
      [9.6, `<span class="t-dim">→</span> opencode CLI      <span class="t-ok">✓ v1.15+</span>\n`],
      [10.2, `<span class="t-dim">→</span> Python 3.12      <span class="t-ok">✓</span>\n`],
      [10.8, `<span class="t-dim">→</span> DESIGN.md        <span class="t-ok">✓</span>\n`],
      [11.4, `<span class="t-dim">→</span> asr_config.yaml  <span class="t-ok">✓</span>\n`],
      [12.2, `\n<span class="t-prompt">$</span> <span class="t-dim"># acceptance.yaml</span>\n`],
      [13.0, `<span class="t-hi">acceptance:</span>\n`],
      [13.8, `  <span class="t-ok">- id: A-1</span>  <span class="t-dim">goal: 订单创建返回统一结构</span>\n`],
      [14.6, `  <span class="t-ok">- id: A-2</span>  <span class="t-dim">constraint: 禁止绕过权限校验</span>\n`],
      [15.4, `  <span class="t-ok">- id: A-3</span>  <span class="t-dim">evidence: 每条必须匹配测试 nodeid</span>\n`],
    ];
    let html = '';
    let caretLine = '';
    for (const [at, tx] of L) {
      if (t >= at) html += tx; else { caretLine = tx; break; }
    }
    const caret = (Math.floor(t * 2.6) % 2 === 0) ? '<span class="t-cursor"></span>' : '<span class="t-cursor" style="opacity:.15"></span>';
    r.body.innerHTML = html + (caretLine ? '' : caret);

    // step chips light up
    const stT = [1.2, 4.3, 8.9, 12.4];
    r.steps.forEach((s, i) => {
      const on = t >= stT[i];
      s.classList.toggle('on', on);
      s.style.opacity = smooth(t, stT[i] - 0.3, stT[i]);
    });
  },
};
