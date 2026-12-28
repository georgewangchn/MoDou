export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, p) => a + (b - a) * p;
export const inv = (t, a, b) => clamp((t - a) / (b - a));
export const smooth = (t, a, b) => {
  const p = inv(t, a, b);
  return p * p * (3 - 2 * p);
};
export const easeOut = (t, a, b, p = 3) => 1 - Math.pow(1 - inv(t, a, b), p);
export const easeIn = (t, a, b, p = 3) => Math.pow(inv(t, a, b), p);
export const easeInOut = (t, a, b) => {
  const x = inv(t, a, b);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};
export const easeOutBack = (t, a, b, s = 1.70158) => {
  const x = inv(t, a, b);
  const c3 = s + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2);
};
export const easeOutElastic = (t, a, b) => {
  const x = inv(t, a, b);
  if (x === 0 || x === 1) return x;
  return Math.pow(2, -10 * x) * Math.sin((x * 10 - 0.75) * ((2 * Math.PI) / 3)) + 1;
};

/** fade window: 0 before a, ramps to 1, stays, ramps down, 0 after b */
export const win = (t, a, b, fadeIn = 0.35, fadeOut = 0.35) => {
  if (t < a || t > b) return 0;
  const i = fadeIn <= 0 ? 1 : clamp((t - a) / fadeIn);
  const o = fadeOut <= 0 ? 1 : clamp((b - t) / fadeOut);
  return Math.min(i, o);
};

/** decaying pulse after an event time; 0 if before */
export const pop = (t, at, decay = 7) => (t < at ? 0 : Math.exp(-(t - at) * decay));

export const blink = (t, hz = 2) => 0.5 + 0.5 * Math.sin(t * Math.PI * 2 * hz);

export function setPos(node, x, y) {
  node.style.transform = `translate3d(${x}px, ${y}px, 0)`;
}

export function el(tag, cls, html) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (html != null) n.innerHTML = html;
  return n;
}

export function svgEl(tag, attrs = {}) {
  const n = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const k in attrs) n.setAttribute(k, attrs[k]);
  return n;
}

/** deterministic pseudo random in [0,1) */
export function rand(seed) {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453123;
  return x - Math.floor(x);
}

export function fmtTime(sec) {
  const s = Math.max(0, Math.floor(sec));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

/** choose subtitle text with highlight markup */
export function capText(str) {
  return str;
}
