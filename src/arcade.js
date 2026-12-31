import * as THREE from 'three';

const { clamp } = THREE.MathUtils;
const WIDE = 240, TALL = 192, REACH = 2.3, LIVES = 3;

/** Capitals three dots wide and five high, a row to a digit. */
const GLYPHS = { A: 25755, B: 65656, C: 34443, D: 65556, E: 74647, F: 74644, G: 34553, H: 55755, I: 72227, J: 11152, K: 55655, L: 44447, M: 57755, N: 65555, O: 25552, P: 65644, Q: 25563, R: 65655, S: 34216, T: 72222, U: 55557, V: 55552, W: 55775, X: 55255, Y: 55222, Z: 71247, 0: 75557, 1: 26227, 2: 61247, 3: 61216, 4: 55711, 5: 74616, 6: 34757, 7: 71222, 8: 75757, 9: 75716, '-': '00700', '.': '00002', '!': 22202, ':': '02020', "'": 22000, '&': 25253 };

export function type(pen, text, x, y, colour, size = 2, align = 0) {
  const long = text.length * 4 * size - size;
  let left = Math.round(x - long * align);
  pen.fillStyle = colour;
  for (const letter of text) {
    const rows = GLYPHS[letter];
    if (rows !== undefined) [...String(rows)].forEach((bits, j) => { for (let i = 0; i < 3; i++) if (bits & (4 >> i)) pen.fillRect(left + i * size, Math.round(y) + j * size, size, size); });
    left += 4 * size;
  }
}

/** A picture tube: three colours of phosphor, scan lines, a bulging face and the room's light on the glass. */
export class Tube {
  constructor(wide, tall, dots = [WIDE, TALL], gain = 1.7) {
    this.canvas = Object.assign(document.createElement('canvas'), { width: dots[0], height: dots[1] });
    this.pen = this.canvas.getContext('2d');
    this.texture = Object.assign(new THREE.CanvasTexture(this.canvas), { colorSpace: THREE.SRGBColorSpace, magFilter: THREE.LinearFilter, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, anisotropy: 8 });
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), new THREE.ShaderMaterial({
      uniforms: { uPicture: { value: this.texture }, uDots: { value: new THREE.Vector2(...dots) }, uGain: { value: gain }, uTick: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec2 vUv; uniform sampler2D uPicture; uniform vec2 uDots; uniform float uGain, uTick;
        void main() {
          vec2 off = vUv - 0.5, bulged = 0.5 + off * (1.0 + 0.10 * dot(off, off) * 2.0) * 1.015, inside = smoothstep(vec2(0.5), vec2(0.488), abs(bulged - 0.5));
          vec2 dot_ = bulged * uDots; float fine = smoothstep(0.55, 0.18, fwidth(dot_.y));
          vec3 seen = texture2D(uPicture, bulged).rgb, spread = textureLod(uPicture, bulged, 3.2).rgb;
          float line = mix(1.0, 0.62 + 0.55 * pow(sin(3.14159 * fract(dot_.y)), 1.5), fine);
          vec3 mask = mix(vec3(1.0), 0.74 + 0.40 * cos(6.2831853 * (dot_.x + vec3(0.0, -0.333, -0.667))), fine * 0.75);
          float corner = smoothstep(0.0, 0.03, min(0.5 - abs(bulged.x - 0.5), 0.5 - abs(bulged.y - 0.5)));
          gl_FragColor = vec4((seen * line * mask + 0.30 * spread) * uGain * inside.x * inside.y * corner * (1.0 - 0.9 * dot(off, off)) * (0.985 + 0.015 * sin(uTick * 377.0)) + vec3(0.0035, 0.0035, 0.0055), 1.0);
        }`,
    }));
  }

  show() { this.texture.needsUpdate = true; }
}

const PINK = '#ff3f8e', TEAL = '#35f0e0', GOLD = '#ffd23f', WHITE = '#fdf6ff', VIOLET = '#8a4dff';

/** Side on, through the rubble of the outer system, ahead of a tail that gets longer. */
class CometRun {
  constructor(play) { Object.assign(this, { play, name: 'COMET RUN', best: 7600, field: Array.from({ length: 70 }, () => [Math.random() * WIDE, 18 + Math.random() * (TALL - 18), 0.25 + Math.random()]) }), this.reset(); }

  reset() { Object.assign(this, { x: 54, y: 100, vx: 0, vy: 0, rocks: [], motes: [], sparks: [], tail: [], score: 0, lives: LIVES, age: 0, next: 0.5, nextMote: 0.9, safe: 1.5, cool: 0 }); }

  press() { if (this.cool <= 0) this.sparks.push({ x: this.x + 8, y: this.y }), (this.cool = 0.22), this.play.shot(); }

  step(delta, { x, y }, demo) {
    this.age += delta, this.safe -= delta, this.cool -= delta;
    const pace = 70 + Math.min(this.age * 2.2, 130);
    if (demo) {
      const threat = this.rocks.filter((r) => r.x > this.x - 10 && r.x < this.x + 80 && Math.abs(r.y - this.y) < r.r + 14).sort((a, b) => a.x - b.x)[0];
      y = threat ? (threat.y > this.y ? 1 : -1) : clamp((104 + 34 * Math.sin(this.age * 0.8) - this.y) / 20, -1, 1), x = 0, y *= -1;
      if (threat && threat.x < this.x + 60 && Math.abs(threat.y - this.y) < 8) this.press();
    }
    this.vx += (x * 95 - this.vx) * Math.min(1, delta * 7), this.vy += (-y * 115 - this.vy) * Math.min(1, delta * 8);
    this.x = clamp(this.x + this.vx * delta, 14, WIDE - 40), this.y = clamp(this.y + this.vy * delta, 26, TALL - 10);
    this.tail.unshift([this.x, this.y]), (this.tail.length = Math.min(this.tail.length, 40));
    for (const s of this.field) { s[0] -= pace * 0.4 * s[2] * delta; if (s[0] < 0) s[0] += WIDE; }
    if ((this.next -= delta) < 0) this.rocks.push({ x: WIDE + 16, y: 26 + Math.random() * (TALL - 36), r: 5 + Math.random() * 9, drift: (Math.random() - 0.5) * 26, turn: Math.random() * 6, spin: (Math.random() - 0.5) * 3, seed: Math.random() * 9, pace: pace * (0.8 + 0.6 * Math.random()) }), (this.next = Math.max(0.24, 0.85 - this.age * 0.009) * (0.6 + 0.8 * Math.random()));
    if ((this.nextMote -= delta) < 0) { const y0 = 34 + Math.random() * (TALL - 60); for (let k = 0; k < 4; k++) this.motes.push({ x: WIDE + 8 + k * 13, y: y0 + 7 * Math.sin(k * 1.3) }); this.nextMote = 1.9 + Math.random() * 1.6; }
    for (const s of this.sparks) s.x += 260 * delta;
    for (const m of this.motes) m.x -= pace * delta;
    for (const r of this.rocks) {
      r.x -= r.pace * delta, r.y += r.drift * delta, r.turn += r.spin * delta;
      if (r.y < 24 || r.y > TALL - 6) r.drift *= -1;
      for (const s of this.sparks) if (!r.hit && Math.hypot(s.x - r.x, s.y - r.y) < r.r + 3) s.x = 999, (r.hit = 0.001), (this.score += 100), this.play.boom();
      if (!r.hit && this.safe < 0 && Math.hypot(r.x - this.x, r.y - this.y) < r.r + 3.5) r.hit = 0.001, this.lives--, (this.safe = 1.6), this.play.crash();
      if (r.hit) r.hit += delta;
    }
    for (const m of this.motes) if (Math.hypot(m.x - this.x, m.y - this.y) < 10) m.x = -99, (this.score += 50), this.play.chime();
    this.rocks = this.rocks.filter((r) => r.x > -20 && !(r.hit > 0.35)), this.motes = this.motes.filter((m) => m.x > -8), this.sparks = this.sparks.filter((s) => s.x < WIDE);
    this.score += delta * 10;
    return this.lives > 0;
  }

  draw(pen) {
    pen.fillStyle = '#05030f', pen.fillRect(0, 0, WIDE, TALL);
    for (const [x, y, z] of this.field) pen.fillStyle = z > 0.9 ? '#cfd6ff' : z > 0.5 ? '#6f78c8' : '#343a78', pen.fillRect(x | 0, y | 0, 1, 1);
    const px = ((WIDE + 120 - this.age * 6) % (WIDE + 160) + WIDE + 160) % (WIDE + 160) - 60;
    for (let j = -26; j <= 26; j++) { const w = Math.sqrt(26 * 26 - j * j) | 0; pen.fillStyle = ['#3c1a78', '#5a2391', '#7c2c9c', '#4a1f86'][Math.floor((j + 26) / 5) % 4], pen.fillRect((px - w) | 0, 62 + j, w * 2, 1); }
    pen.strokeStyle = '#d06cc4', pen.lineWidth = 2, pen.beginPath(), pen.ellipse(px, 62, 42, 8, -0.25, -0.35, Math.PI + 0.35), pen.stroke();
    this.tail.forEach(([, y], k) => { const s = Math.max(1, 5 - k / 9); pen.fillStyle = [WHITE, TEAL, '#3a9dff', VIOLET, '#4a2aa8'][Math.min(4, k >> 3)]; if ((k + (this.age * 30 | 0)) % 3) pen.fillRect((this.x - 4 - k * 2.1) | 0, (y - s / 2 + Math.sin(k * 0.8 + this.age * 20) * k * 0.05) | 0, 2, s); });
    if (this.safe < 0 || (this.age * 12 | 0) % 2) for (let j = -4; j <= 4; j++) { const w = Math.sqrt(18 - j * j) | 0; pen.fillStyle = Math.abs(j) > 2 ? TEAL : WHITE, pen.fillRect((this.x - w) | 0, (this.y + j) | 0, w * 2, 1); }
    for (const r of this.rocks) {
      if (r.hit) { pen.fillStyle = r.hit < 0.12 ? WHITE : GOLD; for (let k = 0; k < 10; k++) pen.fillRect((r.x + Math.cos(k * 0.63 + r.seed) * r.hit * 70) | 0, (r.y + Math.sin(k * 0.63 + r.seed) * r.hit * 70) | 0, 2, 2); continue; }
      pen.beginPath();
      for (let k = 0; k < 9; k++) { const a = r.turn + (k / 9) * 6.283, d = r.r * (0.78 + 0.3 * Math.abs(Math.sin(k * 2.3 + r.seed))); pen.lineTo(r.x + Math.cos(a) * d, r.y + Math.sin(a) * d); }
      pen.closePath(), (pen.fillStyle = '#4b3a55'), pen.fill(), (pen.strokeStyle = '#b08cc0'), (pen.lineWidth = 1), pen.stroke();
      pen.fillStyle = '#2d2236', pen.fillRect((r.x - r.r * 0.3) | 0, (r.y - r.r * 0.1) | 0, Math.ceil(r.r * 0.4), Math.ceil(r.r * 0.35));
    }
    for (const m of this.motes) { const s = (this.age * 8 + m.x * 0.1) % 2 < 1 ? 1 : 2; pen.fillStyle = GOLD, pen.fillRect((m.x - s) | 0, m.y | 0, s * 2 + 1, 1), pen.fillRect(m.x | 0, (m.y - s) | 0, 1, s * 2 + 1); }
    pen.fillStyle = PINK;
    for (const s of this.sparks) pen.fillRect(s.x | 0, s.y | 0, 7, 2);
  }
}

/** A straight run to a sun that never finishes setting. */
class NeonLanes {
  constructor(play) { Object.assign(this, { play, name: 'NEON LANES', best: 9150 }), this.reset(); }

  reset() { Object.assign(this, { x: 0, far: 0, speed: 0, bend: 0, others: [], next: 1, score: 0, lives: LIVES, age: 0, safe: 1.5, boost: 0, lean: 0 }); }

  press() { if (this.boost <= 0) this.boost = 1.4, this.play.shot(); }

  step(delta, { x, y }, demo) {
    this.age += delta, this.safe -= delta, this.boost -= delta;
    if (demo) { const near = this.others.filter((o) => o.z > 0.1 && o.z < 1.4 && Math.abs(o.lane - this.x) < 0.42)[0], goal = near ? (near.lane > 0 ? near.lane - 0.75 : near.lane + 0.75) : 0.45 * Math.sin(this.age * 0.4); x = clamp((goal - this.x) * 4, -1, 1), y = 0; }
    const top = (1.0 + Math.min(this.age / 90, 0.8)) * (y > 0 ? 1.18 : y < 0 ? 0.6 : 1) * (this.boost > 0 ? 1.5 : 1);
    this.speed += (top - this.speed) * Math.min(1, delta * 2), this.far += this.speed * delta;
    this.bend += (0.9 * Math.sin(this.far * 0.31) * Math.sin(this.far * 0.13 + 1) - this.bend) * Math.min(1, delta);
    this.lean += (x - this.lean) * Math.min(1, delta * 9);
    this.x = clamp(this.x + (this.lean * 1.35 - this.bend * 0.42 * this.speed) * delta, -1.05, 1.05);
    if (Math.abs(this.x) > 0.95) this.speed *= 1 - delta * 1.6;
    if ((this.next -= delta * this.speed) < 0) this.others.push({ lane: [-0.66, 0, 0.66][Math.floor(Math.random() * 3)], z: 6, hue: Math.floor(Math.random() * 3) }), (this.next = Math.max(0.36, 1.0 - this.age * 0.008) * (0.7 + 0.7 * Math.random()));
    for (const o of this.others) {
      const before = o.z;
      o.z -= (this.speed - 0.42) * 1.7 * delta;
      if (before > 0.16 && o.z <= 0.16 && Math.abs(o.lane - this.x) < 0.40 && this.safe < 0) this.lives--, (this.safe = 1.8), (this.speed = 0.15), this.play.crash();
      else if (before > 0 && o.z <= 0) this.score += 100, this.play.chime();
    }
    this.others = this.others.filter((o) => o.z > -0.2);
    this.score += delta * 40 * this.speed;
    return this.lives > 0;
  }

  spot(lane, z) { const s = 1 / (1 + z * 2.6); return [WIDE / 2 + (lane - this.x * 0.55) * 108 * s + this.bend * 46 * (1 - s) ** 2, 84 + 104 * s, s]; }

  draw(pen) {
    const sky = pen.createLinearGradient(0, 0, 0, 86);
    [[0, '#0b0426'], [0.55, '#471062'], [1, '#ff4a7a']].forEach(([t, c]) => sky.addColorStop(t, c));
    pen.fillStyle = sky, pen.fillRect(0, 0, WIDE, 88);
    const sun = WIDE / 2 - this.bend * 26;
    for (let j = -30; j < 22; j++) { const w = Math.sqrt(900 - j * j) | 0; if (j > -6 && (j + 60) % 6 < (j + 6) / 7) continue; pen.fillStyle = `hsl(${46 - (j + 30) * 1.1} 100% 60%)`, pen.fillRect((sun - w) | 0, 66 + j, w * 2, 1); }
    pen.fillStyle = '#1b0838';
    for (let i = 0; i < WIDE; i += 2) { const t = i * 0.05 - this.bend * 1.4; pen.fillRect(i, 88 - (7 + 5 * Math.sin(t) + 4 * Math.sin(t * 2.7 + 1)) | 0, 2, 20); }
    pen.fillStyle = '#0a0320', pen.fillRect(0, 88, WIDE, TALL - 88);
    pen.strokeStyle = '#a0238c', pen.lineWidth = 1;
    for (let k = 0; k < 16; k++) { const z = k * 0.45 - ((this.far * 3) % 0.45), [, y] = this.spot(0, Math.max(z, -0.05)); pen.globalAlpha = clamp(1.3 - z / 6, 0, 1), pen.beginPath(), pen.moveTo(0, y), pen.lineTo(WIDE, y), pen.stroke(); }
    pen.globalAlpha = 1;
    const line = (lane, colour, wide) => { pen.strokeStyle = colour, pen.lineWidth = wide, pen.beginPath(); for (let k = 0; k <= 14; k++) { const [x, y] = this.spot(lane, -0.05 + (k / 14) ** 2 * 7); pen[k ? 'lineTo' : 'moveTo'](x, y); } pen.stroke(); };
    pen.fillStyle = '#12092c', pen.beginPath();
    for (let k = 0; k <= 12; k++) { const [x, y] = this.spot(-1.15, -0.05 + (k / 12) ** 2 * 7); pen.lineTo(x, y); }
    for (let k = 12; k >= 0; k--) { const [x, y] = this.spot(1.15, -0.05 + (k / 12) ** 2 * 7); pen.lineTo(x, y); }
    pen.fill();
    for (const lane of [-2.4, -3.8, -5.6, 2.4, 3.8, 5.6]) line(lane, '#7a1c80', 1);
    line(-1.15, TEAL, 2), line(1.15, TEAL, 2);
    for (const lane of [-0.33, 0.33]) for (let k = 0; k < 10; k++) { const z = k * 0.6 - ((this.far * 1.7) % 0.6); if (z < 0) continue; const [x, y, s] = this.spot(lane, z), [x2, y2] = this.spot(lane, z + 0.2); pen.strokeStyle = WHITE, pen.lineWidth = Math.max(1, 3 * s), pen.beginPath(), pen.moveTo(x, y), pen.lineTo(x2, y2), pen.stroke(); }
    for (const o of [...this.others].sort((a, b) => b.z - a.z)) { const [x, y, s] = this.spot(o.lane, Math.max(o.z, -0.12)); this.car(pen, x, y, s * 0.95, [['#ffb02e', '#a85c00'], ['#3fd2ff', '#0d5f94'], ['#b86bff', '#5a1f9a']][o.hue], 0); }
    if (this.safe < 0 || (this.age * 12 | 0) % 2) this.car(pen, WIDE / 2 + this.x * 48, TALL - 8, 1, ['#ff3f6e', '#8a0f38'], this.lean, this.boost > 0);
  }

  car(pen, x, y, s, [light, dark], lean, flame) {
    const box = (a, b, w, h, c) => { pen.fillStyle = c, pen.fillRect(Math.round(x + a * s), Math.round(y - b * s), Math.max(1, Math.round(w * s)), Math.max(1, Math.round(h * s))); };
    const o = lean * 3;
    box(-22, 6, 9, 7, '#08040f'), box(13, 6, 9, 7, '#08040f'), box(-23, 16, 46, 11, dark), box(-22 + o * 0.4, 20, 44, 7, light), box(-15 + o, 28, 30, 9, '#170b33'), box(-13 + o, 30, 26, 3, light), box(-23, 24, 46, 2, dark);
    box(-20, 14, 9, 4, '#ff2a2a'), box(11, 14, 9, 4, '#ff2a2a'), box(-7, 13, 14, 4, '#e8e2ff');
    if (flame) box(-11, 4, 5, 6, GOLD), box(6, 4, 5, 6, GOLD);
  }
}

/** One upright machine. It plays to itself until somebody stands at it. */
class Machine {
  constructor(Game, where, size, spot, sounds) {
    Object.assign(this, { sounds, spot, colliders: [], ray: new THREE.Raycaster(), hit: new THREE.Vector3(), playing: false, held: 0, over: 0, idle: 0, tick: 0 });
    const loud = (action) => () => this.playing && action();
    this.game = new Game({ shot: loud(() => sounds.zap()), boom: loud(() => sounds.boom()), crash: loud(() => sounds.smash()), chime: loud(() => sounds.pickUp()) });
    this.tube = new Tube(...size);
    const [x, y, z, steep] = where, lean = THREE.MathUtils.degToRad(90 - steep);
    this.facing = new THREE.Vector3(Math.cos(lean), Math.sin(lean), 0);
    this.tube.mesh.position.set(x, y, z);
    this.tube.mesh.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 0, -1), new THREE.Vector3(-Math.sin(lean), Math.cos(lean), 0), this.facing));
    this.eye = this.tube.mesh.position.clone().addScaledVector(this.facing, 0.60).add(new THREE.Vector3(0, 0.05, 0));
    this.gaze = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().lookAt(this.eye, this.tube.mesh.position, new THREE.Vector3(0, 1, 0)));
    this.where = new THREE.Box3().setFromCenterAndSize(this.tube.mesh.position.clone().add(new THREE.Vector3(0.05, -0.16, 0)), new THREE.Vector3(0.5, 0.95, 0.62));
  }

  aimed(camera) {
    if (this.playing) return this;
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    return this.ray.ray.intersectBox(this.where, this.hit) && this.hit.distanceTo(camera.position) < REACH ? this : null;
  }

  block() {}

  close() {}

  use() {
    if (this.over) return;
    if (this.playing) return this.game.press();
    this.playing = true, this.fresh = true;
    this.game.reset();
    this.sounds.coin();
  }

  leave() { this.playing = false, this.over = 0, this.game.reset(); }

  /** Brings the player's eyes to the screen for as long as they play, unless they look away. */
  hold(camera, player, delta) {
    this.held += ((this.playing ? 1 : 0) - this.held) * (1 - Math.exp(-delta * 7));
    if (this.playing) {
      if (this.fresh) this.fresh = false, (player.look.x = Math.PI / 2 + Math.PI * 2 * Math.round((player.yaw - Math.PI / 2) / (Math.PI * 2))), (player.look.y = -0.25), player.velocity.set(0, 0), (this.from = player.look.clone());
      const aside = player.look.clone().sub(this.from);
      if (aside.length() > 1.1) this.leave();
      const held = (...codes) => codes.some((code) => player.keys.has(code)) ? 1 : 0;
      this.input = { x: held('KeyD', 'ArrowRight') - held('KeyA', 'ArrowLeft'), y: held('KeyW', 'ArrowUp') - held('KeyS', 'ArrowDown') };
    }
    if (this.held < 0.002) return;
    camera.position.lerp(this.eye, this.held), camera.quaternion.slerp(this.gaze, this.held);
  }

  update(time, delta, near) {
    this.tube.mesh.material.uniforms.uTick.value = time;
    if (!near && !this.playing) return;
    this.tick += delta;
    if (this.tick < 1 / 61) return;
    const step = Math.min(this.tick, 0.05), { game, tube: { pen } } = this;
    this.tick = 0;
    if (this.over) {
      this.over += step;
      if (this.over > 3.6) this.leave();
    } else if (!game.step(step, this.playing ? this.input ?? { x: 0, y: 0 } : { x: 0, y: 0 }, !this.playing)) {
      if (this.playing) this.over = 0.001, (this.record = game.score > game.best), (game.best = Math.max(game.best, Math.floor(game.score / 10) * 10)), this.sounds.gameOver(this.record);
      else game.reset();
    }
    this.idle += step;
    pen.imageSmoothingEnabled = false;
    game.draw(pen);
    const score = String(Math.floor(game.score / 10) * 10).padStart(6, '0'), blink = this.idle % 1 < 0.6;
    pen.fillStyle = 'rgba(4, 2, 14, 0.72)', pen.fillRect(0, 0, WIDE, 18);
    type(pen, '1UP', 6, 4, PINK), type(pen, this.playing ? score : '000000', 34, 4, WHITE), type(pen, 'HI', 150, 4, TEAL), type(pen, String(game.best).padStart(6, '0'), 170, 4, WHITE);
    if (this.playing) for (let k = 0; k < game.lives; k++) pen.fillStyle = PINK, pen.fillRect(WIDE - 12 - k * 8, TALL - 9, 5, 5);
    if (this.over) type(pen, 'GAME OVER', WIDE / 2, 78, WHITE, 5, 0.5), this.record && blink && type(pen, 'NEW HIGH SCORE!', WIDE / 2, 116, GOLD, 3, 0.5);
    if (!this.playing) {
      type(pen, game.name, WIDE / 2 + 2, 48, VIOLET, 5, 0.5), type(pen, game.name, WIDE / 2, 46, WHITE, 5, 0.5);
      if (blink) type(pen, 'INSERT COIN', WIDE / 2, 112, GOLD, 3, 0.5);
      type(pen, '1986 PERIHELION', WIDE / 2, TALL - 18, TEAL, 2, 0.5);
    }
    this.tube.show();
  }
}

/** The two machines by the jukebox. */
export const arcade = ({ screens, screen, cabinets }, sounds) => [CometRun, NeonLanes].map((Game, k) => new Machine(Game, screens[k], screen, cabinets[k], sounds));
