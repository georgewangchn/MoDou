import SCENES from './scenes/index.js';
import { smooth, clamp, fmtTime } from './util.js';

const params = new URLSearchParams(location.search);
const RENDER = params.get('render') === '1';
const DURATION = SCENES.reduce((a, s) => a + s.duration, 0);
const START_T = params.has('t') ? clamp(parseFloat(params.get('t')) || 0, 0, DURATION) : 0;
if (RENDER) document.body.classList.add('render');

const stage = document.getElementById('stage');
const scenesHost = document.getElementById('scenes');
const capInner = document.getElementById('capInner');
const captions = document.getElementById('captions');
const veil = document.getElementById('veil');
const hud = document.getElementById('hud');
const hudAct = document.getElementById('hudAct');
const hudNum = document.getElementById('hudNum');
const hudName = document.getElementById('hudName');
const btnPlay = document.getElementById('btnPlay');
const btnRestart = document.getElementById('btnRestart');
const btnSound = document.getElementById('btnSound');
const narration = document.getElementById('narration');
const scrubWrap = document.getElementById('scrubWrap');
const scrubFill = document.getElementById('scrubFill');
const scrubKnob = document.getElementById('scrubKnob');
const timeLabel = document.getElementById('timeLabel');
const chapLabel = document.getElementById('chapLabel');
const loader = document.getElementById('loader');

const BOUNDARIES = [];
{
  let acc = 0;
  for (const s of SCENES) { BOUNDARIES.push(acc); acc += s.duration; }
  BOUNDARIES.push(acc);
}

// build every scene once
const built = SCENES.map((scene) => {
  const node = document.createElement('div');
  node.className = 'scene';
  node.dataset.id = scene.id;
  scenesHost.appendChild(node);
  const refs = scene.build(node);
  return { scene, node, refs };
});

let state = { t: START_T, playing: !params.has('t'), last: 0, active: -1 };
let soundOn = false;
let lastCaption = '';
let lastHud = '';

function scaleStage() {
  const ctrlH = document.body.classList.contains('render') ? 0 : 64;
  const vw = window.innerWidth;
  const vh = window.innerHeight - ctrlH;
  const s = Math.min(vw / 1920, vh / 1080);
  stage.style.transform = `translate(-50%, -50%) scale(${s})`;
  stage.style.top = `${vh / 2}px`;
}

function activeSceneAt(t) {
  let idx = 0;
  for (let i = 0; i < SCENES.length; i++) {
    if (t >= BOUNDARIES[i] && t < BOUNDARIES[i + 1]) { idx = i; break; }
    if (t >= BOUNDARIES[BOUNDARIES.length - 1]) idx = SCENES.length - 1;
  }
  return idx;
}

function renderAt(t) {
  t = clamp(t, 0, DURATION);
  state.t = t;
  const idx = activeSceneAt(t);
  if (idx !== state.active) {
    if (state.active >= 0) built[state.active].node.classList.remove('active');
    built[idx].node.classList.add('active');
    state.active = idx;
    lastCaption = '';
  }
  const entry = built[idx];
  const local = t - entry.scene.start;
  try {
    entry.scene.update(local, entry.refs, t);
  } catch (err) {
    console.error('scene update failed', entry.scene.id, err);
  }

  // captions
  let cap = null;
  for (const c of entry.scene.captions || []) {
    if (local >= c.t0 - 0.02 && local <= c.t1 + 0.02) { cap = c; break; }
  }
  if (cap) {
    if (lastCaption !== cap.text) { capInner.innerHTML = cap.text; lastCaption = cap.text; }
    const o = Math.min(smooth(local, cap.t0, cap.t0 + 0.22), 1 - smooth(local, cap.t1 - 0.28, cap.t1));
    captions.style.opacity = o;
  } else {
    captions.style.opacity = 0;
  }

  // hud
  const hideHud = entry.scene.hideHud;
  let hudO = 1;
  if (hideHud) hudO = local < 0 ? 1 : 1 - smooth(local, 1.0, 3.0);
  hud.style.opacity = hudO * 0.95;
  const key = `${entry.scene.act}|${entry.scene.num}|${entry.scene.title}`;
  if (lastHud !== key) {
    lastHud = key;
    hudAct.textContent = entry.scene.act;
    hudNum.textContent = String(entry.scene.num).padStart(2, '0');
    hudName.textContent = entry.scene.title;
    chapLabel.textContent = `镜 ${String(entry.scene.num).padStart(2, '0')} · ${entry.scene.title}`;
  }

  // dip-to-black between shots
  let d = 999;
  for (const b of BOUNDARIES.slice(1, -1)) d = Math.min(d, Math.abs(t - b));
  veil.style.opacity = d < 0.34 ? (1 - d / 0.34) * 0.96 : 0;

  // progress
  const pct = (t / DURATION) * 100;
  if (scrubFill) scrubFill.style.width = `${pct}%`;
  if (scrubKnob) scrubKnob.style.left = `${pct}%`;
  if (timeLabel) timeLabel.textContent = `${fmtTime(t)} / ${fmtTime(DURATION)}`;
}

function tick(now) {
  if (!state.last) state.last = now;
  const dt = Math.min(0.08, (now - state.last) / 1000);
  state.last = now;
  if (state.playing && soundOn && narration && !narration.paused) {
    if (Math.abs(narration.currentTime - state.t) > 0.3) syncAudio();
  }
  if (state.playing) {
    let t = state.t + dt;
    if (t >= DURATION) {
      t = DURATION;
      state.playing = false;
      if (btnPlay) btnPlay.textContent = '播放';
      if (soundOn && narration) narration.pause();
    }
    renderAt(t);
  }
  requestAnimationFrame(tick);
}

function jumpTo(t) {
  state.playing = false;
  if (btnPlay) btnPlay.textContent = '播放';
  renderAt(t);
  if (soundOn && narration) { syncAudio(); narration.pause(); }
}

function seek(t) { jumpTo(t); }

function syncAudio() {
  if (!soundOn || !narration) return;
  try { narration.currentTime = Math.min(state.t, DURATION); } catch (e) { /* noop */ }
}

function setPlaying(p) {
  if (p && state.t >= DURATION) { state.t = 0; renderAt(0); }
  state.playing = p;
  state.last = 0;
  if (btnPlay) btnPlay.textContent = p ? '暂停' : '播放';
  if (soundOn && narration) {
    if (p) { syncAudio(); narration.play().catch(() => {}); }
    else narration.pause();
  }
}

if (btnSound) {
  btnSound.addEventListener('click', () => {
    soundOn = !soundOn;
    btnSound.textContent = soundOn ? '关闭旁白' : '开启旁白';
    btnSound.classList.toggle('on', soundOn);
    if (soundOn) {
      if (state.t >= DURATION) { state.t = 0; renderAt(0); }
      syncAudio();
      narration.play().catch(() => {});
      if (!state.playing) setPlaying(true);
    } else {
      narration.pause();
    }
  });
}
if (btnPlay) btnPlay.addEventListener('click', () => setPlaying(!state.playing));
if (btnRestart) btnRestart.addEventListener('click', () => { state.t = 0; renderAt(0); setPlaying(true); });

if (scrubWrap) {
  const scrubTo = (e) => {
    const rect = scrubWrap.getBoundingClientRect();
    const p = clamp((e.clientX - rect.left) / rect.width);
    jumpTo(p * DURATION);
  };
  let dragging = false;
  scrubWrap.addEventListener('pointerdown', (e) => { dragging = true; state.playing = false; scrubWrap.setPointerCapture(e.pointerId); scrubTo(e); });
  scrubWrap.addEventListener('pointermove', (e) => { if (dragging) scrubTo(e); });
  scrubWrap.addEventListener('pointerup', () => { dragging = false; });
}

window.addEventListener('keydown', (e) => {
  if (e.code === 'Space') { e.preventDefault(); setPlaying(!state.playing); }
  if (e.key === 'r' || e.key === 'R') { renderAt(0); setPlaying(true); }
  if (e.key === 'ArrowRight') seek(Math.min(DURATION, state.t + 5));
  if (e.key === 'ArrowLeft') seek(Math.max(0, state.t - 5));
});

window.addEventListener('resize', scaleStage);

// expose for automated verification
window.__anim = {
  duration: DURATION,
  seek: (t) => { jumpTo(t); },
  play: () => setPlaying(true),
  pause: () => setPlaying(false),
  get time() { return state.t; },
  scenes: SCENES.map((s) => ({ id: s.id, num: s.num, title: s.title, start: s.start, duration: s.duration })),
};

scaleStage();
renderAt(START_T);
requestAnimationFrame(tick);

const ready = (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve());
ready.then(() => {
  setTimeout(() => {
    loader.classList.add('hide');
    window.__animReady = true;
    if (RENDER) {
      state.playing = false;
      renderAt(START_T);
    }
  }, 220);
});
