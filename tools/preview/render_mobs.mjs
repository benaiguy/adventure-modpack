// Renders vanilla mobs wearing a head-slot item model (the Host masks) in headless Chromium.
//
// node render_mobs.mjs <scene.json> <asset dir> <out dir>
// scene.json: {"mobs": [{"kind": "zombie|skeleton|illager", "texture": "husk.png", "overlay": "...",
//              "scale": 1.0625, "x": 0, "z": 0, "yaw": 0, "arms": "forward|down|crossbow",
//              "mirror_limbs": true, "head_item": "host_mask.json"}], "views": [{"name", "eye", "target", "fov", "width", "height"}]}
// Files named in scene.json are read from <asset dir>. Item models use the game's rules for drawing a
// non-armour item on a mob's head (CustomHeadLayer: 16 model units = 10 pixels, centred 4 px up the head).
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const [sceneFile, assetDir, outDir] = process.argv.slice(2);
const here = path.dirname(fileURLToPath(import.meta.url));
const threePath = process.env.THREE_PATH || path.join(here, 'node_modules/three/build');
fs.mkdirSync(outDir, { recursive: true });

const html = `<!doctype html><html><body style="margin:0;background:#000">
<script type="importmap">{"imports":{"three":"/three/three.module.js"}}</script>
<script type="module">
import * as THREE from 'three';
const scene = await (await fetch('/assets/scene.json')).json();
const loader = new THREE.TextureLoader();
const texCache = {};
async function tex(name) {
  if (!texCache[name]) {
    const t = await loader.loadAsync('/assets/' + name);
    t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
    t.colorSpace = THREE.SRGBColorSpace;
    texCache[name] = t;
  }
  return texCache[name];
}
const SHADE = { top: 1.0, bottom: 0.5, front: 0.8, back: 0.8, left: 0.6, right: 0.6 };

// A mesh from quads: each quad = {corners: [TL, TR, BR, BL] (vec3), uv: [u0, v0, u1, v1] in 0..1, shade}
function quadsMesh(quads, texture) {
  const pos = [], uv = [], col = [], idx = [];
  for (const q of quads) {
    const b = pos.length / 3;
    const [u0, v0, u1, v1] = q.uv;
    const uvs = [[u0, v0], [u1, v0], [u1, v1], [u0, v1]];
    for (let i = 0; i < 4; i++) {
      pos.push(...q.corners[i]);
      uv.push(uvs[i][0], 1 - uvs[i][1]);
      col.push(q.shade, q.shade, q.shade);
    }
    idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  return new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: texture, vertexColors: true, side: THREE.DoubleSide, alphaTest: 0.1 }));
}

// An entity model cube in model space (pixels, y down, face towards -z), vanilla UV layout.
function cube(texture, tw, th, o, s, uvo, inflate = 0, mirror = false) {
  const [w, h, d] = s, [u, v] = uvo;
  const x0 = o[0] - inflate, y0 = o[1] - inflate, z0 = o[2] - inflate;
  const x1 = o[0] + w + inflate, y1 = o[1] + h + inflate, z1 = o[2] + d + inflate;
  const R = (a, b, c, e) => [a / tw, b / th, c / tw, e / th];
  let faces = {
    front: { c: [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0]], uv: R(u + d, v + d, u + d + w, v + d + h) },
    right: { c: [[x0, y0, z1], [x0, y0, z0], [x0, y1, z0], [x0, y1, z1]], uv: R(u, v + d, u + d, v + d + h) },
    left: { c: [[x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [x1, y1, z0]], uv: R(u + d + w, v + d, u + 2 * d + w, v + d + h) },
    back: { c: [[x1, y0, z1], [x0, y0, z1], [x0, y1, z1], [x1, y1, z1]], uv: R(u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h) },
    top: { c: [[x0, y0, z1], [x1, y0, z1], [x1, y0, z0], [x0, y0, z0]], uv: R(u + d, v, u + d + w, v + d) },
    bottom: { c: [[x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0]], uv: R(u + d + w, v, u + d + 2 * w, v + d) },
  };
  if (mirror) {
    [faces.left.uv, faces.right.uv] = [faces.right.uv, faces.left.uv];
    for (const f of Object.values(faces)) f.uv = [f.uv[2], f.uv[1], f.uv[0], f.uv[3]];
  }
  return quadsMesh(Object.entries(faces).map(([k, f]) => ({ corners: f.c, uv: f.uv, shade: SHADE[k] })), texture);
}

function part(parent, pivot, rot = [0, 0, 0]) {
  const g = new THREE.Group();
  g.position.set(...pivot);
  g.rotation.set(rot[0], rot[1], rot[2], 'ZYX');
  parent.add(g);
  return g;
}

// A block/item model drawn on a head: item space (0..16, y up) -> head space (pixels, y down).
async function headItem(head, model) {
  const t = await tex(model.texture_file);
  const quads = [];
  const toHead = (p) => [-10 * (p[0] - 8) / 16, -10 * (p[1] - 8) / 16 - 4, 10 * (p[2] - 8) / 16];
  for (const e of model.elements) {
    const [x0, y0, z0] = e.from, [x1, y1, z1] = e.to;
    const F = {
      north: [[x1, y1, z0], [x0, y1, z0], [x0, y0, z0], [x1, y0, z0]],
      south: [[x0, y1, z1], [x1, y1, z1], [x1, y0, z1], [x0, y0, z1]],
      east: [[x1, y1, z1], [x1, y1, z0], [x1, y0, z0], [x1, y0, z1]],
      west: [[x0, y1, z0], [x0, y1, z1], [x0, y0, z1], [x0, y0, z0]],
      up: [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]],
      down: [[x0, y0, z1], [x1, y0, z1], [x1, y0, z0], [x0, y0, z0]],
    };
    const shade = { north: 0.8, south: 0.8, east: 0.6, west: 0.6, up: 1.0, down: 0.5 };
    let rotate = (p) => p;
    if (e.rotation) {
      const a = e.rotation.angle * Math.PI / 180, o = e.rotation.origin, ax = e.rotation.axis;
      const c = Math.cos(a), s = Math.sin(a);
      rotate = (p) => {
        const q = [p[0] - o[0], p[1] - o[1], p[2] - o[2]];
        let r;
        if (ax === 'x') r = [q[0], q[1] * c - q[2] * s, q[1] * s + q[2] * c];
        else if (ax === 'y') r = [q[0] * c + q[2] * s, q[1], -q[0] * s + q[2] * c];
        else r = [q[0] * c - q[1] * s, q[0] * s + q[1] * c, q[2]];
        return [r[0] + o[0], r[1] + o[1], r[2] + o[2]];
      };
    }
    for (const [name, f] of Object.entries(e.faces)) {
      const [u0, v0, u1, v1] = f.uv;
      const t2 = model.texture_size || 16;
      quads.push({ corners: F[name].map((p) => toHead(rotate(p))), uv: [u0 / 16, v0 / 16, u1 / 16, v1 / 16], shade: shade[name] });
    }
  }
  head.add(quadsMesh(quads, t));
}

async function mob(m) {
  const root = new THREE.Group();
  const body = new THREE.Group();          // model space: pixels, y down, feet at y = 24
  root.add(body);
  body.scale.set(-1 / 16, -1 / 16, 1 / 16);
  body.position.y = 24 / 16;
  const t = await tex(m.texture);
  const ov = m.overlay ? await tex(m.overlay) : null;
  const tw = t.image.width, th = t.image.height;
  const fwd = -Math.PI / 2 + 0.1;
  const head = part(body, [0, 0, 0], [m.head_pitch || 0, m.head_yaw || 0, 0]);
  if (m.kind === 'zombie' || m.kind === 'skeleton') {
    const thin = m.kind === 'skeleton';
    head.add(cube(t, tw, th, [-4, -8, -4], [8, 8, 8], [0, 0]));
    head.add(cube(t, tw, th, [-4, -8, -4], [8, 8, 8], [32, 0], 0.5));
    part(body, [0, 0, 0]).add(cube(t, tw, th, [-4, 0, -2], [8, 12, 4], [16, 16]));
    const armRot = m.arms === 'down' ? [0, 0, 0] : [fwd, 0, 0];
    const ra = part(body, [-5, 2, 0], m.arms === 'bow' ? [fwd, -0.1, 0] : armRot);
    const la = part(body, [5, 2, 0], m.arms === 'bow' ? [fwd, 0.5, 0] : armRot);
    const rl = part(body, [-1.9, 12, 0]), ll = part(body, [1.9, 12, 0]);
    if (thin) {
      ra.add(cube(t, tw, th, [-1, -2, -1], [2, 12, 2], [40, 16]));
      la.add(cube(t, tw, th, [-1, -2, -1], [2, 12, 2], [40, 16], 0, true));
      rl.add(cube(t, tw, th, [-1, 0, -1], [2, 12, 2], [0, 16]));
      ll.add(cube(t, tw, th, [-1, 0, -1], [2, 12, 2], [0, 16], 0, true));
    } else {
      ra.add(cube(t, tw, th, [-3, -2, -2], [4, 12, 4], [40, 16]));
      // Zombies and husks mirror their right limbs onto the left (their textures leave the left blank);
      // drowned have real left limbs.
      const mir = m.mirror_limbs;
      la.add(cube(t, tw, th, [-1, -2, -2], [4, 12, 4], mir ? [40, 16] : [32, 48], 0, mir));
      rl.add(cube(t, tw, th, [-2, 0, -2], [4, 12, 4], [0, 16]));
      ll.add(cube(t, tw, th, [-2, 0, -2], [4, 12, 4], mir ? [0, 16] : [16, 48], 0, mir));
    }
    if (ov) {
      const ow = ov.image.width, oh = ov.image.height, inf = m.overlay_inflate ?? 0.25;
      head.add(cube(ov, ow, oh, [-4, -8, -4], [8, 8, 8], [0, 0], inf));
      body.children[1].add(cube(ov, ow, oh, [-4, 0, -2], [8, 12, 4], [16, 16], inf));
      ra.add(cube(ov, ow, oh, [-3, -2, -2], [4, 12, 4], [40, 16], inf));
      la.add(cube(ov, ow, oh, [-1, -2, -2], [4, 12, 4], oh === 32 ? [40, 16] : [32, 48], inf, oh === 32));
      rl.add(cube(ov, ow, oh, [-2, 0, -2], [4, 12, 4], [0, 16], inf));
      ll.add(cube(ov, ow, oh, [-2, 0, -2], [4, 12, 4], oh === 32 ? [0, 16] : [16, 48], inf, oh === 32));
    }
  } else if (m.kind === 'illager') {
    head.add(cube(t, tw, th, [-4, -10, -4], [8, 10, 8], [0, 0]));
    part(head, [0, -2, 0]).add(cube(t, tw, th, [-1, -1, -6], [2, 4, 2], [24, 0]));
    const b = part(body, [0, 0, 0]);
    b.add(cube(t, tw, th, [-4, 0, -3], [8, 12, 6], [16, 20]));
    b.add(cube(t, tw, th, [-4, 0, -3], [8, 20, 6], [0, 38], 0.5));
    part(body, [-2, 12, 0]).add(cube(t, tw, th, [-2, 0, -2], [4, 12, 4], [0, 22]));
    part(body, [2, 12, 0]).add(cube(t, tw, th, [-2, 0, -2], [4, 12, 4], [0, 22], 0, true));
    const ra = part(body, [-5, 2, 0], m.arms === 'down' ? [0, 0, 0] : [fwd, -0.3, 0]);
    const la = part(body, [5, 2, 0], m.arms === 'down' ? [0, 0, 0] : [fwd + 0.3, 0.6, 0]);
    ra.add(cube(t, tw, th, [-3, -2, -2], [4, 12, 4], [40, 46]));
    la.add(cube(t, tw, th, [-1, -2, -2], [4, 12, 4], [40, 46], 0, true));
  }
  if (m.head_item) {
    const model = await (await fetch('/assets/' + m.head_item)).json();
    await headItem(head, model);
  }
  root.scale.setScalar(m.scale || 1);
  root.position.set(m.x || 0, 0, m.z || 0);
  root.rotation.y = (m.yaw || 0) * Math.PI / 180;
  return root;
}

const world = new THREE.Scene();
for (const m of scene.mobs) world.add(await mob(m));
if (scene.ground !== false) {
  const g = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshBasicMaterial({ color: scene.ground_color ?? 0x3b5f2a }));
  g.rotation.x = -Math.PI / 2;
  world.add(g);
}
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
window.renderView = (v) => {
  const w = v.width || 1280, h = v.height || 720;
  renderer.setSize(w, h);
  renderer.setClearColor(v.background ?? 0x1d2433);
  const cam = new THREE.PerspectiveCamera(v.fov || 40, w / h, 0.05, 200);
  cam.position.set(...v.eye);
  cam.lookAt(new THREE.Vector3(...v.target));
  renderer.render(world, cam);
  return renderer.domElement.toDataURL('image/png');
};
window.ready = true;
</script></body></html>`;

const scene = JSON.parse(fs.readFileSync(sceneFile, 'utf8'));
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage();
page.on('console', (m) => { if (m.type() === 'error') console.error('page:', m.text()); });
page.on('pageerror', (e) => console.error('page error:', e.message));
await page.route('**/*', async (route) => {
  const url = new URL(route.request().url());
  if (url.pathname === '/index.html') return route.fulfill({ body: html, contentType: 'text/html' });
  if (url.pathname.startsWith('/three/')) return route.fulfill({ path: path.join(threePath, url.pathname.slice(7)), contentType: 'text/javascript' });
  if (url.pathname === '/assets/scene.json') return route.fulfill({ path: sceneFile, contentType: 'application/json' });
  if (url.pathname.startsWith('/assets/')) return route.fulfill({ path: path.join(assetDir, url.pathname.slice(8)) });
  return route.abort();
});
await page.goto('http://preview.local/index.html');
await page.waitForFunction(() => window.ready === true, null, { timeout: 120000 });
for (const v of scene.views) {
  const data = await page.evaluate((view) => window.renderView(view), v);
  fs.writeFileSync(path.join(outDir, `${v.name}.png`), Buffer.from(data.split(',')[1], 'base64'));
  console.log('rendered', v.name);
}
await browser.close();
