// Hero 3D: corredor (escultura branca) que acompanha as 4 dobras da home.
// O scroll gera um "t" contínuo (0..3); a câmera, o ritmo da passada e a FC interpolam entre KEYS.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const canvas = document.getElementById('stage');
const folds = [...document.querySelectorAll('[data-fold]')];
const hudBpm = document.getElementById('hud-bpm');
const hudFold = document.getElementById('hud-fold');
const ecg = document.getElementById('hud-ecg');
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

// pace: 0 parado · 1 caminhada · 2 trote · 3 sprint
const CLIPS = ['Idle_Loop', 'Walk_Loop', 'Jog_Fwd_Loop', 'Sprint_Loop'];
const BPM = [66, 98, 134, 168];
const SPEED = [0, 1.4, 3.6, 7]; // m/s aproximados das marcas de pista
// az: graus em volta do corredor (0 = de frente) · sx: posição do corredor na tela (-1 esq, 1 dir)
const KEYS = [
  { az: 68, dist: 4.4, camY: 1.05, lookY: 0.98, sx: 0.52, pace: 2, heart: 0.0 },
  { az: 22, dist: 3.7, camY: 1.4, lookY: 1.2, sx: -0.58, pace: 2, heart: 1.0 },
  { az: 118, dist: 6.4, camY: 1.75, lookY: 0.95, sx: 0.55, pace: 3, heart: 0.35 },
  { az: -28, dist: 4.8, camY: 1.15, lookY: 1.0, sx: -0.62, pace: 0, heart: 0.6 },
];
const MOBILE = { sx: 0, lookY: 0.85, dist: 1.4 }; // no celular o corredor fica centralizado e mais baixo

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
} catch (e) { canvas.remove(); throw e; }
renderer.setClearColor(0xffffff, 0);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100);

// Luz de estúdio: céu branco, chave quente, recorte frio por trás
scene.add(new THREE.HemisphereLight(0xffffff, 0xdfe4ea, 1.6));
const key = new THREE.DirectionalLight(0xfff6ee, 2.4);
key.position.set(3, 6, 4);
key.castShadow = true;
key.shadow.mapSize.set(1024, 1024);
Object.assign(key.shadow.camera, { left: -3, right: 3, top: 3, bottom: -3, near: 1, far: 20 });
key.shadow.radius = 6;
key.shadow.bias = -0.0005;
scene.add(key);
const rim = new THREE.DirectionalLight(0xcfe0ff, 2.2);
rim.position.set(-4, 3, -5);
scene.add(rim);

const ground = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ opacity: 0.13 }));
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

// Marcas de pista que passam sob o corredor (dão a sensação de deslocamento)
const dashGeo = new THREE.PlaneGeometry(0.035, 0.7);
const dashMat = new THREE.MeshBasicMaterial({ color: 0xd9dee3, transparent: true, opacity: 0.9 });
const dashes = [];
for (let i = 0; i < 46; i++) {
  const d = new THREE.Mesh(dashGeo, dashMat);
  d.rotation.x = -Math.PI / 2;
  d.position.set((Math.random() - 0.5) * 7, 0.002, (Math.random() - 0.5) * 24);
  if (Math.abs(d.position.x) < 0.5) d.position.x += Math.sign(d.position.x || 1) * 0.6;
  scene.add(d); dashes.push(d);
}
// Duas linhas de raia contínuas
const laneMat = new THREE.MeshBasicMaterial({ color: 0xe8ebee });
for (const x of [-0.9, 0.9]) {
  const l = new THREE.Mesh(new THREE.PlaneGeometry(0.04, 40), laneMat);
  l.rotation.x = -Math.PI / 2; l.position.set(x, 0.001, 0); scene.add(l);
}

// Brilho do coração (sprite aditivo preso ao peito)
function glowTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d');
  const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grd.addColorStop(0, 'rgba(255,90,90,1)'); grd.addColorStop(0.25, 'rgba(229,56,59,.65)'); grd.addColorStop(1, 'rgba(229,56,59,0)');
  g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}
const heart = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), color: 0xffffff, transparent: true, depthTest: false, blending: THREE.AdditiveBlending }));
heart.scale.setScalar(0.32);
heart.renderOrder = 10;

const runner = new THREE.Group();
scene.add(runner);
let mixer = null, actions = [], phase = 0, loaded = false;

new GLTFLoader().load(window.SITE?.HERO_MODEL_URL || 'assets/3d/corredor.glb', (gltf) => {
  const model = gltf.scene;
  const mat = new THREE.MeshPhysicalMaterial({ color: 0xf4f3ef, roughness: 0.48, metalness: 0, clearcoat: 0.35, clearcoatRoughness: 0.6, sheen: 0.6, sheenColor: new THREE.Color(0xdfe8ff) });
  let chest = null;
  model.traverse((o) => {
    if (o.isMesh) { o.material = mat; o.castShadow = true; o.frustumCulled = false; }
    if (o.isBone && /spine.?0?3|chest|upper.?chest/i.test(o.name)) chest = chest || o;
  });
  // Normaliza para 1,8 m de altura com os pés no chão
  const box = new THREE.Box3().setFromObject(model);
  const s = 1.8 / (box.max.y - box.min.y);
  model.scale.setScalar(s);
  model.position.y = -box.min.y * s;
  runner.add(model);
  if (chest) { heart.position.set(0, 0.02 / s, 0.06 / s); heart.scale.setScalar(0.32 / s); chest.add(heart); }
  else { heart.position.set(0, 1.35, 0.08); runner.add(heart); }

  mixer = new THREE.AnimationMixer(model);
  actions = CLIPS.map((n) => {
    const clip = THREE.AnimationClip.findByName(gltf.animations, n);
    if (!clip) return null;
    const a = mixer.clipAction(clip); a.play(); a.setEffectiveWeight(0); return a;
  });
  loaded = true;
  canvas.classList.add('is-ready');
  if (reduce) renderOnce();
}, undefined, () => canvas.remove());

// Scroll → t contínuo
let tTarget = 0, t = 0;
function readScroll() {
  const vh = innerHeight;
  let v = 0;
  for (let i = 1; i < folds.length; i++) {
    const top = folds[i].getBoundingClientRect().top;
    v += Math.min(1, Math.max(0, (vh - top) / (vh * 0.85)));
  }
  tTarget = v;
}
addEventListener('scroll', readScroll, { passive: true });

const lerp = (a, b, k) => a + (b - a) * k;
const smooth = (k) => k * k * (3 - 2 * k);
function sample(tv) {
  const i = Math.min(KEYS.length - 2, Math.floor(tv));
  const k = smooth(Math.min(1, Math.max(0, tv - i)));
  const A = KEYS[i], B = KEYS[i + 1], out = {};
  for (const p in A) out[p] = lerp(A[p], B[p], k);
  return out;
}

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setPixelRatio(Math.min(devicePixelRatio, w < 760 ? 1.5 : 2));
  renderer.setSize(w, h, false);
  camera.aspect = w / h; camera.updateProjectionMatrix();
  if (reduce) renderOnce();
}
addEventListener('resize', resize);

const tmp = new THREE.Vector3(), right = new THREE.Vector3(), target = new THREE.Vector3();
function place(st) {
  const mobile = innerWidth < 760;
  const dist = st.dist * (mobile ? MOBILE.dist : 1);
  const az = THREE.MathUtils.degToRad(st.az);
  camera.position.set(Math.sin(az) * dist, st.camY, Math.cos(az) * dist);
  target.set(0, mobile ? st.lookY + MOBILE.lookY : st.lookY, 0);
  camera.lookAt(target);
  // Desloca o alvo para o lado oposto: o corredor aparece em sx na tela
  right.setFromMatrixColumn(camera.matrixWorld, 0);
  const halfW = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * dist * camera.aspect;
  target.addScaledVector(right, -(mobile ? MOBILE.sx : st.sx) * halfW * 0.62);
  camera.lookAt(target);
}

function setPace(p, dt) {
  // Pesos entre os dois clips vizinhos; fase compartilhada mantém as passadas em sincronia
  const lo = Math.floor(Math.min(2.999, p)), k = p - lo;
  actions.forEach((a, i) => a && a.setEffectiveWeight(i === lo ? 1 - k : i === lo + 1 ? k : 0));
  const durA = actions[lo]?.getClip().duration || 1, durB = actions[lo + 1]?.getClip().duration || 1;
  const cycle = lerp(durA, durB, k);
  phase = (phase + dt / cycle) % 1;
  actions.forEach((a) => a && (a.time = phase * a.getClip().duration));
  mixer.update(0);
}

// ECG do HUD (canvas 2D pequeno), batimento a cada 60/bpm s
const ectx = ecg?.getContext('2d');
const ecgBuf = new Array(120).fill(0);
let beatT = 0;
function ecgShape(x) { // x em [0,1) dentro de um batimento
  if (x < 0.08) return Math.sin(x / 0.08 * Math.PI) * 0.12;          // P
  if (x > 0.14 && x < 0.16) return -0.15;                              // Q
  if (x >= 0.16 && x < 0.19) return 1;                                 // R
  if (x >= 0.19 && x < 0.22) return -0.28;                             // S
  if (x > 0.34 && x < 0.5) return Math.sin((x - 0.34) / 0.16 * Math.PI) * 0.26; // T
  return 0;
}
function drawEcg(bpm, dt) {
  if (!ectx) return;
  beatT = (beatT + dt * bpm / 60) % 1;
  ecgBuf.push(ecgShape(beatT)); ecgBuf.shift();
  const w = ecg.width, h = ecg.height;
  ectx.clearRect(0, 0, w, h);
  ectx.strokeStyle = '#E5383B'; ectx.lineWidth = 2; ectx.lineJoin = 'round';
  ectx.beginPath();
  ecgBuf.forEach((v, i) => { const x = i / (ecgBuf.length - 1) * w, y = h * 0.62 - v * h * 0.5; i ? ectx.lineTo(x, y) : ectx.moveTo(x, y); });
  ectx.stroke();
}

let last = performance.now(), visible = true, shownBpm = 0;
document.addEventListener('visibilitychange', () => { visible = !document.hidden; last = performance.now(); });

function frame(now) {
  requestAnimationFrame(frame);
  if (!visible) return;
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  t += (tTarget - t) * (1 - Math.exp(-dt * 3.2));
  const st = sample(t);
  place(st);
  if (loaded) setPace(st.pace, dt);
  const lo = Math.floor(Math.min(2.999, st.pace)), pk = st.pace - lo;
  const speed = lerp(SPEED[lo], SPEED[lo + 1], pk);
  for (const d of dashes) { d.position.z -= speed * dt; if (d.position.z < -12) d.position.z += 24; }
  const bpm = lerp(BPM[lo], BPM[lo + 1], pk);
  const beat = Math.pow(Math.max(0, Math.sin(beatT * Math.PI * 2)), 6);
  heart.material.opacity = st.heart * (0.55 + beat * 0.45);
  drawEcg(bpm, dt);
  const b = Math.round(bpm);
  if (b !== shownBpm && hudBpm) { hudBpm.textContent = b; shownBpm = b; }
  if (hudFold) hudFold.textContent = String(Math.min(4, Math.round(t) + 1)).padStart(2, '0');
  renderer.render(scene, camera);
}

function renderOnce() {
  const st = KEYS[0];
  place(st);
  if (loaded) { actions.forEach((a, i) => a && a.setEffectiveWeight(i === 2 ? 1 : 0)); actions[2] && (actions[2].time = actions[2].getClip().duration * 0.3); mixer.update(0); }
  renderer.render(scene, camera);
}

resize();
readScroll();
t = tTarget;
if (!reduce) requestAnimationFrame(frame);
