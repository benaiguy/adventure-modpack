// Renders views of a mesh made by mcmesh.py in headless Chromium (three.js + Playwright).
//
// node render.mjs <mesh dir> <views.json> <out dir>
// views.json: [{"name": "hall", "eye": [x,y,z], "target": [x,y,z], "fov": 70, "clip_y": 12, "ortho": 40,
//               "width": 1280, "height": 720}]
// Coordinates are structure block coordinates. clip_y hides everything above that height (cutaway).
// THREE_PATH: folder holding three.module.js (default: node_modules/three/build next to this file).
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const [meshDir, viewsFile, outDir] = process.argv.slice(2);
const here = path.dirname(fileURLToPath(import.meta.url));
const threePath = process.env.THREE_PATH || path.join(here, 'node_modules/three/build');
const views = JSON.parse(fs.readFileSync(viewsFile, 'utf8'));
fs.mkdirSync(outDir, { recursive: true });

const html = `<!doctype html><html><body style="margin:0;background:#000">
<script type="importmap">{"imports":{"three":"/three/three.module.js"}}</script>
<script type="module">
import * as THREE from 'three';
const mesh = await (await fetch('/mesh/mesh.json')).json();
const tex = await new THREE.TextureLoader().loadAsync('/mesh/atlas.png');
tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter; tex.generateMipmaps = false;
tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false;
const [cols, rows] = mesh.atlas;
const n = mesh.pos.length / 3;
const uv = new Float32Array(n * 2);
const e = 0.5 / 32;
for (let i = 0; i < n; i++) {
  const idx = mesh.uv[i * 3], u = Math.min(1 - e, Math.max(e, mesh.uv[i * 3 + 1])), v = Math.min(1 - e, Math.max(e, mesh.uv[i * 3 + 2]));
  uv[i * 2] = ((idx % cols) + u) / cols;
  uv[i * 2 + 1] = (Math.floor(idx / cols) + v) / rows;
}
function geo(index) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(mesh.pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  const c = new THREE.Float32BufferAttribute(mesh.col, 3);
  g.setAttribute('color', c);
  g.setIndex(index);
  return g;
}
const scene = new THREE.Scene();
const clip = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e9);
const mk = (transparent) => new THREE.MeshBasicMaterial({ map: tex, vertexColors: true, side: THREE.DoubleSide,
  alphaTest: 0.1, transparent: false, clippingPlanes: [clip] });
scene.add(new THREE.Mesh(geo(mesh.opaque), mk(false)));
scene.add(new THREE.Mesh(geo(mesh.cutout), mk(true)));
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.localClippingEnabled = true;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
window.renderView = (v) => {
  const w = v.width || 1280, h = v.height || 720;
  renderer.setSize(w, h);
  renderer.setClearColor(v.background ?? 0x000000);
  let cam;
  if (v.ortho) {
    const s = v.ortho;
    cam = new THREE.OrthographicCamera(-s * w / h, s * w / h, s, -s, 0.1, 2000);
  } else {
    cam = new THREE.PerspectiveCamera(v.fov || 70, w / h, 0.05, 2000);
  }
  cam.position.set(...v.eye);
  cam.lookAt(new THREE.Vector3(...v.target));
  clip.constant = v.clip_y ?? 1e9;
  renderer.render(scene, cam);
  return renderer.domElement.toDataURL('image/png');
};
window.ready = true;
</script></body></html>`;

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage();
page.on('console', (m) => { if (m.type() === 'error') console.error('page:', m.text()); });
page.on('pageerror', (e) => console.error('page error:', e.message));
await page.route('**/*', async (route) => {
  const url = new URL(route.request().url());
  if (url.pathname === '/index.html') return route.fulfill({ body: html, contentType: 'text/html' });
  if (url.pathname.startsWith('/three/')) return route.fulfill({ path: path.join(threePath, url.pathname.slice(7)), contentType: 'text/javascript' });
  if (url.pathname.startsWith('/mesh/')) return route.fulfill({ path: path.join(meshDir, url.pathname.slice(6)) });
  return route.abort();
});
await page.goto('http://preview.local/index.html');
await page.waitForFunction(() => window.ready === true, null, { timeout: 120000 });
for (const v of views) {
  const data = await page.evaluate((view) => window.renderView(view), v);
  fs.writeFileSync(path.join(outDir, `${v.name}.png`), Buffer.from(data.split(',')[1], 'base64'));
  console.log('rendered', v.name);
}
await browser.close();
