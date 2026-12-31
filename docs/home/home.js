// The front page, overrides/home.html: the two hands with their settings, the hand moved by one stream, and the plot.
// Movements, joints and light are those of the program (blood/control.blood, blood/rig.blood, blood/draw.blood).
const $ = (id) => document.getElementById(id);

const NONE = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], TUCK = [[45, 0, -30], [55, 0, 35], [80, 0, 0]], PINCH = [[30, 0, -20], [40, 0, 20], [60, 0, 0]];
const IN = [85, 75, 60], DOWN = [85, 85, 60], OUT = [0, 0, 0];
// Wrist, thumb, index, middle, ring, pinky in degrees when closed, in the order of the buttons.
const MOVES = [
  [OUT, TUCK, OUT, DOWN, DOWN, DOWN], [OUT, TUCK, IN, DOWN, DOWN, DOWN], [OUT, PINCH, [60, 50, 40], OUT, OUT, OUT],
  [OUT, NONE, IN, OUT, OUT, OUT], [OUT, [[45, 0, 0], [55, 0, 0], [0, 0, 0]], OUT, OUT, OUT, OUT],
];
// The joint and the axis that show each of the nine values, in the order of the buttons.
const DOFS = [[1, 0], [1, 2], [4, 0], [7, 0], [10, 0], [13, 0], [0, 0], [0, 1], [0, 2]];
const FULL = [[30, -20, 179], [45, 40, 30], [55, 0, -35], [80, 0, 0], [85, 0, 0], [75, 0, 0], [60, 0, 0], ...[0, 1, 2].flatMap(() => [[85, 0, 0], [85, 0, 0], [60, 0, 0]])];
const JOINT = [2, 5, 6, 7, 9, 10, 11, 14, 15, 16, 19, 20, 21, 24, 25, 26], META = 4, RAD = Math.PI / 180;

// A place is 12 numbers: three rows of a turn and a shift.
function mul(a, b) {
  const m = new Array(12);
  for (let r = 0; r < 12; r += 4) for (let c = 0; c < 4; c++) m[r + c] = a[r] * b[c] + a[r + 1] * b[4 + c] + a[r + 2] * b[8 + c] + (c === 3 ? a[r + 3] : 0);
  return m;
}
function turn([x, y, z], at) {
  const [sx, cx, sy, cy, sz, cz] = [x, y, z].flatMap((d) => [Math.sin(d * RAD), Math.cos(d * RAD)]);
  return [cy * cz + sy * sx * sz, sy * sx * cz - cy * sz, sy * cx, at[3], cx * sz, cx * cz, -sx, at[7], cy * sx * sz - sy * cz, sy * sz + cy * sx * cz, cy * cx, at[11]];
}
function palm(rest, next, deg) {
  const p = [next[3], next[7], next[11]], ax = rest[0] * p[0] + rest[1] * p[1] + rest[2] * p[2], az = rest[8] * p[0] + rest[9] * p[1] + rest[10] * p[2];
  const n = Math.hypot(ax, az), x = az / n, z = -ax / n, s = Math.sin(deg * RAD), c = Math.cos(deg * RAD), t = 1 - c;
  const m = mul([c + x * x * t, -z * s, x * z * t, 0, z * s, c, -x * s, 0, x * z * t, x * s, c + z * z * t, 0], rest);
  m[3] = rest[3]; m[7] = rest[7]; m[11] = rest[11];
  return m;
}
const movement = (m, k) => ({ deg: [m[0], ...m[1], ...m.slice(2).flatMap((f) => f.map((d) => [d, 0, 0]))].map((d) => d.map((v) => v * k)), palm: 0 });
const standard = (v) => ({ deg: FULL.map((d, j) => j === 0 ? d.map((x, i) => x * v[6 + i]) : j < 4 ? [d[0] * v[0], d[1] * v[0], d[2] * v[1]] : [d[0] * v[2 + Math.floor((j - 4) / 3)], 0, 0]), palm: Math.max(v[1], 0) * 45 });
const values = (pose) => DOFS.map(([j, a]) => pose.deg[j][a] / FULL[j][a]);

// tools/hand/web.py describes the file.
function unpack(file) {
  const [bones, binds, verts, tris] = new Uint32Array(file, 0, 4);
  let at = 16;
  const take = (Kind, n) => { const a = new Kind(file, at, n); at += a.byteLength; return a; };
  const list = (n) => Array.from({ length: n }, () => [take(Uint32Array, 1)[0], Array.from(take(Float32Array, 12))]);
  return { bones: list(bones), binds: list(binds), vert: take(Float32Array, verts * 3), norm: take(Float32Array, verts * 3), joint: take(Uint32Array, verts * 4), weight: take(Float32Array, verts * 4), tri: take(Uint16Array, tris * 3) };
}
// Where every corner and its normal are when the hand is in `pose`.
function corners(model, pose, side) {
  const local = model.bones.map((b) => b[1]), place = [], root = [0, 0, -3.7332897, side, 0, -3.7332897, 0, 0, -3.7332897, 0, 0, 0];
  local[META] = palm(local[META], local[JOINT[1]], pose.palm);
  JOINT.forEach((b, j) => { local[b] = turn(pose.deg[j], local[b]); });
  local.forEach((m, i) => { const up = model.bones[i][0]; place.push(up < i ? mul(place[up], m) : m); });
  const move = model.binds.map(([b, m]) => mul(root, mul(place[b], m))), { vert, norm, joint, weight } = model, out = new Float32Array(vert.length * 2);
  for (let v = 0, o = 0; v < vert.length; v += 3, o += 6) for (let k = 0; k < 4; k++) {
    const i = v / 3 * 4 + k, w = weight[i];
    if (w > 0) for (let r = 0, m = move[joint[i]]; r < 3; r++) {
      const [a, b, c, d] = [m[r * 4], m[r * 4 + 1], m[r * 4 + 2], m[r * 4 + 3]];
      out[o + r] += w * (a * vert[v] + b * vert[v + 1] + c * vert[v + 2] + d);
      out[o + 3 + r] += w * (a * norm[v] + b * norm[v + 1] + c * norm[v + 2]);
    }
  }
  return out;
}
const VERTEX = 'attribute vec3 p,n;uniform vec3 v;varying vec3 P,N;void main(){P=p;N=n;gl_Position=vec4((-p.x-v.x)/v.y,(p.z-.09948146)/v.z,-p.y*.5,1.);}';
const LIGHT = 'precision highp float;varying vec3 P,N;uniform vec3 a;uniform float r;float f(float c){return pow(1.-clamp(c,0.,1.),5.);}void main(){vec3 n=normalize(N),e=normalize(vec3(0.,1.,.09948146)-P),l=vec3(.25,.866025,.433013);float g=(1.+dot(l,e))*r-.5,d=max(dot(n,l),0.);float L=d*(1.+g*f(d))*(1.+g*f(dot(n,e)));vec3 c=min(pow((a+.055)/1.055,vec3(2.4))*(.15+.6*L)*1.31,1.);c=((1.055*pow(c,vec3(1./2.4))-.055)*.85-.5)*1.25+.5;gl_FragColor=vec4(clamp(c,0.,1.),1.);}';
// `view` is where the picture's middle is, and half its width and height, all in hand sizes.
function painter(canvas, model, side, colour, rough, view = [0.34, 0.43, 0.4216]) {
  const gl = canvas.getContext('webgl', { antialias: true, preserveDrawingBuffer: true });
  if (!gl) return null;
  const program = gl.createProgram();
  [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, LIGHT]].forEach(([kind, text]) => { const s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s); gl.attachShader(program, s); });
  gl.linkProgram(program); gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, model.tri, gl.STATIC_DRAW);
  ['p', 'n'].forEach((name, i) => { const a = gl.getAttribLocation(program, name); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 3, gl.FLOAT, false, 24, i * 12); });
  gl.uniform3f(gl.getUniformLocation(program, 'v'), view[0] - side, view[1], view[2]); gl.uniform3fv(gl.getUniformLocation(program, 'a'), colour); gl.uniform1f(gl.getUniformLocation(program, 'r'), rough);
  gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE); gl.frontFace(gl.CW);
  return (pose) => {
    fit(canvas); gl.viewport(0, 0, canvas.width, canvas.height); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.bufferData(gl.ARRAY_BUFFER, corners(model, pose, side), gl.DYNAMIC_DRAW); gl.drawElements(gl.TRIANGLES, model.tri.length, gl.UNSIGNED_SHORT, 0);
  };
}
function fit(canvas) {
  const k = Math.min(window.devicePixelRatio || 1, 2), w = Math.round(canvas.clientWidth * k), h = Math.round(canvas.clientHeight * k);
  if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  return k;
}
const seen = (e) => { const r = e.getBoundingClientRect(); return r.bottom > 0 && r.top < window.innerHeight; };

// Closing, holding, opening and resting, in seconds.
const spans = () => [1 / set.speed, set.hold, 1 / set.speed, set.rest], sum = (list) => list.reduce((a, b) => a + b, 0);
// Which of the four it is at time `at`, and how much of it is over.
function phase(at, parts) {
  for (let i = 0; i < 4; i++) { if (at < parts[i]) return [i, at / parts[i]]; at -= parts[i]; }
  return [3, 1];
}

const set = { speed: 0.5, hold: 1, rest: 1, smoothing: true, delay: 0.2 };
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const picks = [...$('moves').children], streams = [...$('streams').children], bars = [...$('bars').children];
// `t` is the time since this round began. `auto` goes on to the next movement, until someone picks one.
let t = 2.4, clock = 0, move = 0, auto = true, now = [1, 0.4], pose, predicted = Array(9).fill(0), log = [];
let dof = 2, single = DOFS.map((_, i) => (i === dof ? 1 : 0)), hands = null, last = performance.now();

function step(dt) {
  const parts = spans(), total = sum(parts);
  t += dt; clock += dt;
  while (t >= total) { t -= total; if (auto) move = (move + 1) % MOVES.length; }
  now = phase(t, parts);
  const [i, over] = now, k = Math.sin([over, 1, 1 - over, 0][i] * Math.PI / 2);
  pose = movement(MOVES[move], k);
  // The stand-in for a model: closed or open, nothing between.
  const aim = values(movement(MOVES[move], k > 0.5 ? 1 : 0));
  predicted = predicted.map((v, j) => set.smoothing ? v + (aim[j] - v) * (1 - Math.exp(-dt / set.delay)) : aim[j]);
  log.push([clock, values(pose), predicted]);
  while (log[0][0] < clock - 12) log.shift();
}
// Fills the plot with the 12 seconds before now. With Reduce Motion on it all stays there.
function settle() {
  const parts = spans(), total = sum(parts), from = parts[0] + 0.4 * parts[1] - 12, rounds = Math.floor(from / total);
  log = []; t = from - rounds * total; predicted.fill(0);
  if (auto) move = (((move + rounds) % MOVES.length) + MOVES.length) % MOVES.length;
  for (let i = 0; i < 720; i++) step(1 / 60);
}
// The hand goes on from where it is, as in the program.
function change(key, value) {
  const [i, over] = phase(t, spans());
  set[key] = value;
  const parts = spans();
  t = sum(parts.slice(0, i)) + over * parts[i];
  if (calm.matches) settle();
  settings();
}

const write = (id, text) => { if ($(id).textContent !== text) $(id).textContent = text; };
const press = (buttons, one) => buttons.forEach((b, i) => b.setAttribute('aria-pressed', i === one));
function settings() {
  const parts = spans();
  document.querySelectorAll('[data-set]').forEach((dial) => {
    const value = set[dial.dataset.set], text = `${value.toFixed(dial.dataset.digits)} ${dial.dataset.unit}`, box = dial.closest('.dial');
    dial.value = value; dial.setAttribute('aria-valuetext', text);
    box.querySelector('b').textContent = text; box.style.setProperty('--at', (value - dial.min) / (dial.max - dial.min));
  });
  document.querySelector('[data-set=delay]').disabled = !set.smoothing;
  $('smoothing').setAttribute('aria-checked', set.smoothing);
  $('note').hidden = !set.smoothing;
  write('live', set.smoothing ? 'Live, smoothed' : 'Live');
  write('half', parts[0].toFixed(1)); write('round', sum(parts).toFixed(1));
  $('bars').style.gridTemplateColumns = parts.filter((p) => p > 0).map((p) => p + 'fr').join(' ');
  bars.forEach((bar, i) => { bar.hidden = parts[i] === 0; });
}
function stream() {
  const { address, low } = streams[dof].dataset, value = Number($('value').value);
  press(streams, dof);
  write('part', streams[dof].textContent); write('address', address); $('value').min = low;
  write('sample', value.toFixed(2)); write('number', value.toFixed(2).replace('-', '−'));
}

function trace(canvas) {
  const k = fit(canvas), g = canvas.getContext('2d'), w = canvas.width, row = canvas.height / 9, start = clock - 12;
  g.clearRect(0, 0, w, canvas.height);
  for (let i = 0; i < 9; i++) {
    const y = (v) => (i + 0.5 - v * 0.38) * row;
    g.strokeStyle = '#c5d2da'; g.lineWidth = k; g.beginPath(); g.moveTo(0, y(0)); g.lineTo(w, y(0)); g.stroke();
    [['#e08b52', 1, 5], ['#2c3e4a', 2, 1.75]].forEach(([ink, which, thick]) => {
      g.strokeStyle = ink; g.lineWidth = thick * k; g.lineJoin = 'round'; g.beginPath();
      log.forEach((s) => g.lineTo((s[0] - start) / 12 * w, y(s[which][i]))); g.stroke();
    });
  }
}
function frame(time) {
  const dt = Math.min(0.1, (time - last) / 1000), goal = DOFS.map((_, i) => (i === dof ? Number($('value').value) : 0));
  last = time;
  if (!calm.matches) step(dt);
  single = calm.matches ? goal : single.map((v, i) => v + (goal[i] - v) * (1 - Math.exp(-dt / 0.1)));
  write('word', ['Close', 'Hold', 'Open', 'Rest'][now[0]]);
  if ($('name').textContent !== picks[move].textContent) { write('name', picks[move].textContent); press(picks, move); }
  bars.forEach((bar, i) => bar.style.setProperty('--full', `${(i < now[0] ? 1 : i === now[0] ? now[1] : 0) * 100}%`));
  if (hands) [['copy', pose], ['predicted', standard(predicted)], ['single', standard(single)]].forEach(([id, p], i) => { if (seen($(id))) hands[i](p); });
  if (seen($('plot'))) trace($('plot'));
  requestAnimationFrame(frame);
}

$('moves').onclick = (e) => {
  const i = picks.indexOf(e.target);
  if (i < 0) return;
  move = i; t = 0; auto = false;
  if (calm.matches) settle();
};
$('streams').onclick = (e) => {
  const i = streams.indexOf(e.target);
  if (i < 0) return;
  dof = i; $('value').value = 1; stream();
};
$('value').oninput = stream;
$('smoothing').onclick = () => change('smoothing', !set.smoothing);
$('ground').onclick = () => { write('ground', $('hero').classList.toggle('dark') ? 'Blue background' : 'Dark background'); };
document.querySelectorAll('[data-set]').forEach((dial) => { dial.oninput = () => change(dial.dataset.set, Number(dial.value)); });
calm.onchange = settle;

settle(); settings(); stream();
requestAnimationFrame(frame);

const model = unpack(await (await fetch(new URL('hand.bin', import.meta.url))).arrayBuffer()), grey = [0.6652, 0.6652, 0.6652];
hands = [painter($('copy'), model, 0.75758225, [0.95, 0.76, 0.65], 0.7), painter($('predicted'), model, -0.17892405, grey, 1), painter($('single'), model, -0.17892405, grey, 1, [0.31, 0.5, 0.5])];
if (hands.every(Boolean)) $('hero').classList.add('ready'); else hands = null;
