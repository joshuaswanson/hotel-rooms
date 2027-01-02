import * as THREE from 'three';
import GUESTS from './guests.json';

const INK = '#8fe3ff';
const DIM = '#2d6f8a';
const WARM = '#ffb057';
const NUMBER = Object.keys(GUESTS).find((number) => GUESTS[number] === 'space');

export const cabin = { gravity: 1, on: true };

const PAINTERS = {
  screen_orbit: { size: [1024, 576], paint: paintOrbit },
  screen_systems: { size: [640, 512], paint: paintSystems },
  screen_comms: { size: [640, 512], paint: paintComms },
  screen_status: { size: [600, 400], paint: paintStatus },
  screen_gravity: { size: [1040, 768], paint: paintGravity },
};

function frame(g, w, h, title) {
  const wash = g.createLinearGradient(0, 0, 0, h);
  wash.addColorStop(0, '#04141d');
  wash.addColorStop(1, '#020a10');
  g.fillStyle = wash;
  g.fillRect(0, 0, w, h);
  g.strokeStyle = '#0d3546';
  g.lineWidth = 1;
  for (let x = 0; x < w; x += 32) line(g, x, 0, x, h);
  for (let y = 0; y < h; y += 32) line(g, 0, y, w, y);
  g.fillStyle = INK;
  g.font = '600 22px "Helvetica Neue", Arial';
  g.fillText(title, 24, 38);
  g.fillStyle = DIM;
  g.fillRect(24, 50, w - 48, 2);
}

function line(g, x0, y0, x1, y1) {
  g.beginPath();
  g.moveTo(x0, y0);
  g.lineTo(x1, y1);
  g.stroke();
}

function text(g, value, x, y, size = 15, colour = INK, align = 'left') {
  g.fillStyle = colour;
  g.textAlign = align;
  g.font = `500 ${size}px "Helvetica Neue", Arial`;
  g.fillText(value, x, y);
  g.textAlign = 'left';
}

function paintOrbit(g, w, h, t) {
  frame(g, w, h, 'ORBITAL TRACK');
  const cx = w * 0.42;
  const cy = h * 0.55;
  const body = g.createRadialGradient(cx - 40, cy - 46, 10, cx, cy, 104);
  body.addColorStop(0, '#ffd8a0');
  body.addColorStop(0.55, '#a5673a');
  body.addColorStop(1, '#1a1014');
  const ring = (front) => {
    for (let k = 0; k < 9; k++) {
      g.strokeStyle = `rgba(230,205,165,${0.16 + 0.09 * (k % 3)})`;
      g.lineWidth = 5;
      g.beginPath();
      g.ellipse(cx, cy, 138 + k * 9, 30 + k * 2, -0.22, front ? 0 : Math.PI, front ? Math.PI : Math.PI * 2);
      g.stroke();
    }
  };
  ring(false);
  g.fillStyle = body;
  g.beginPath();
  g.arc(cx, cy, 100, 0, 7);
  g.fill();
  ring(true);
  [[300, 104, 0.12, INK], [360, 150, -0.05, WARM]].forEach(([rx, ry, speed, colour], index) => {
    g.strokeStyle = colour;
    g.globalAlpha = 0.5;
    g.setLineDash([6, 8]);
    g.lineWidth = 1.5;
    g.beginPath();
    g.ellipse(cx, cy, rx, ry, -0.22, 0, 7);
    g.stroke();
    g.setLineDash([]);
    g.globalAlpha = 1;
    const a = t * speed + index * 2;
    const x = cx + Math.cos(a) * rx * Math.cos(-0.22) - Math.sin(a) * ry * Math.sin(-0.22);
    const y = cy + Math.cos(a) * rx * Math.sin(-0.22) + Math.sin(a) * ry * Math.cos(-0.22);
    g.fillStyle = colour;
    g.beginPath();
    g.arc(x, y, 6, 0, 7);
    g.fill();
    text(g, index ? 'EMBER' : `SUITE ${NUMBER}`, x + 14, y + 5, 15, colour);
  });
  const rows = [['ALTITUDE', `${(41820 + 6 * Math.sin(t * 0.2)).toFixed(1)} km`], ['VELOCITY', `${(7.412 + 0.003 * Math.sin(t * 0.7)).toFixed(3)} km/s`], ['INCLINATION', '12.6°'], ['PERIOD', '9h 51m'], ['PHASE', `${((t * 0.7) % 360).toFixed(1)}°`]];
  rows.forEach(([label, value], k) => {
    text(g, label, w - 220, 112 + k * 76, 13, DIM);
    text(g, value, w - 220, 142 + k * 76, 27);
  });
}

function paintSystems(g, w, h, t) {
  frame(g, w, h, 'LIFE SUPPORT');
  ['OXYGEN', 'NITROGEN', 'WATER', 'THERMAL', 'POWER'].forEach((label, k) => {
    const level = 0.72 + 0.18 * Math.sin(k * 2.1) + 0.02 * Math.sin(t * (0.8 + k * 0.3));
    const y = 86 + k * 50;
    text(g, label, 28, y + 14, 15, DIM);
    g.fillStyle = '#0c3444';
    g.fillRect(150, y, 360, 16);
    g.fillStyle = k === 3 ? WARM : INK;
    for (let s = 0; s < 36 * level; s++) g.fillRect(150 + s * 10, y, 7, 16);
    text(g, `${Math.round(level * 100)}`, 600, y + 15, 18, INK, 'right');
  });
  g.strokeStyle = INK;
  g.lineWidth = 2;
  g.beginPath();
  for (let x = 0; x < w - 56; x += 3) {
    const p = x * 0.045 - t * 3;
    const beat = Math.exp(-(((((p % 9) + 9) % 9) - 4) ** 2) * 6) * 46;
    g.lineTo(28 + x, 430 - beat + Math.sin(p * 1.7) * 3);
  }
  g.stroke();
}

function paintComms(g, w, h, t) {
  frame(g, w, h, 'GUEST SERVICES');
  const items = [['07:30', 'Breakfast, zero-g terrace'], ['10:00', 'Ring transit, starboard side'], ['13:15', 'EVA orientation, airlock 2'], ['19:00', 'Dinner, observation deck'], ['23:40', 'Eclipse']];
  items.forEach(([hour, label], k) => {
    const y = 104 + k * 56;
    if (k === 1) {
      g.fillStyle = '#0e4257';
      g.fillRect(20, y - 28, w - 40, 44);
    }
    text(g, hour, 34, y, 21, k === 1 ? WARM : INK);
    text(g, label, 130, y, 20, k === 1 ? '#fff' : INK);
  });
  for (let k = 0; k < 58; k++) {
    const level = 8 + 34 * Math.abs(Math.sin(k * 0.6 + t * 2.1) * Math.sin(k * 0.23 - t * 1.3));
    g.fillStyle = k % 9 === 0 ? WARM : DIM;
    g.fillRect(30 + k * 10, 440 - level / 2, 5, level);
  }
}

/** Lies under the lever, which stands up through the middle of it. */
function paintGravity(g, w, h) {
  const { on, gravity } = cabin, ground = g.createRadialGradient(w / 2, h / 2, 60, w / 2, h / 2, 620);
  ground.addColorStop(0, '#0a151b'), ground.addColorStop(1, '#03070a');
  g.fillStyle = ground;
  g.fillRect(0, 0, w, h);
  for (const [label, y, lit, colour] of [['ON', 176, on, '#58ff9a'], ['OFF', 592, !on, '#ffb057']]) {
    g.fillStyle = lit ? colour : '#16222a';
    g.beginPath(), g.roundRect(44, y - 92, 290, 184, 20), g.fill();
    g.fillStyle = lit ? '#04110a' : '#3d5361';
    Object.assign(g, { textAlign: 'center', textBaseline: 'middle', font: '700 112px "Helvetica Neue", Arial' });
    g.fillText(label, 189, y + 8);
  }
  g.strokeStyle = on ? '#58ff9a' : '#ffb057', g.lineWidth = 7, g.lineCap = g.lineJoin = 'round';
  const tip = on ? 92 : h - 92, way = on ? 1 : -1;
  g.beginPath(), g.moveTo(w / 2 - 34, tip + 30 * way), g.lineTo(w / 2, tip), g.lineTo(w / 2 + 34, tip + 30 * way), g.stroke();
  for (let k = 0; k <= 20; k++) {
    const level = k / 20, y = 640 - 512 * level, long = k % 5 ? 26 : 54;
    g.fillStyle = level <= gravity + 0.01 && gravity > 0.01 ? '#58ff9a' : '#29404d';
    g.fillRect(950 - long, y - 4, long, 8);
  }
  const mark = 640 - 512 * gravity;
  g.fillStyle = '#eaf4ff';
  g.beginPath(), g.moveTo(962, mark), g.lineTo(1004, mark - 22), g.lineTo(1004, mark + 22), g.fill();
  Object.assign(g, { textAlign: 'right', textBaseline: 'middle', font: '600 88px "Helvetica Neue", Arial' });
  g.fillText(gravity.toFixed(1), 872, h / 2 - 8);
  g.fillStyle = '#7fa0b3', g.font = '600 52px "Helvetica Neue", Arial';
  g.fillText('g', 872, h / 2 + 70);
  Object.assign(g, { textAlign: 'left', textBaseline: 'alphabetic', lineCap: 'butt', lineJoin: 'miter' });
}

function paintStatus(g, w, h, t) {
  frame(g, w, h, 'CABIN');
  text(g, '21.5°', 36, 170, 92, '#fff');
  text(g, 'PRESSURE', 36, 236, 14, DIM);
  text(g, `${(101.3 + 0.04 * Math.sin(t)).toFixed(2)} kPa`, 36, 266, 25);
  text(g, 'GRAVITY', 36, 316, 14, DIM);
  text(g, `${cabin.gravity.toFixed(2)} g`, 36, 346, 25, cabin.gravity ? INK : WARM);
  g.lineWidth = 14;
  g.strokeStyle = '#0c3444';
  g.beginPath();
  g.arc(440, 220, 92, 0, 7);
  g.stroke();
  g.strokeStyle = WARM;
  g.beginPath();
  g.arc(440, 220, 92, -Math.PI / 2, -Math.PI / 2 + 4.4 + 0.1 * Math.sin(t * 0.6));
  g.stroke();
  text(g, 'AIR', 440, 212, 16, DIM, 'center');
  text(g, '98', 440, 250, 40, '#fff', 'center');
}

/** Animated canvases on every console display. */
export class Screens {
  constructor(root) {
    this.items = [];
    this.next = 0;
    root.traverse((node) => {
      const spec = node.isMesh && PAINTERS[node.material.name];
      if (!spec) return;
      const canvas = Object.assign(document.createElement('canvas'), { width: spec.size[0], height: spec.size[1] });
      const texture = new THREE.CanvasTexture(canvas);
      texture.colorSpace = THREE.SRGBColorSpace;
      texture.flipY = false;
      texture.anisotropy = 8;
      node.material = new THREE.MeshBasicMaterial({ map: texture, name: node.material.name });
      node.material.color.setScalar(1.5);
      this.items.push({ g: canvas.getContext('2d'), texture, ...spec });
    });
    this.update(0, true);
  }

  update(time, all = false) {
    const due = all ? this.items : [this.items[this.next++ % this.items.length]];
    for (const { g, texture, size, paint } of due) {
      paint(g, ...size, time);
      texture.needsUpdate = true;
    }
  }
}
