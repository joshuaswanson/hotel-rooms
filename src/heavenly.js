import * as THREE from 'three';
import { SUN_WORLD } from './cloudsea.js';
import { NOISE as noise } from './glsl.js';

const TAU = Math.PI * 2;
const rand = (low, high) => low + Math.random() * (high - low);
const LIGHT = /* glsl */ `
uniform vec3 uSun;
vec3 skyAt(vec3 way) { float up = max(way.y, 0.0); return mix(mix(vec3(0.86, 0.80, 0.80), vec3(0.42, 0.62, 0.90), smoothstep(0.02, 0.45, up)), vec3(0.16, 0.36, 0.74), smoothstep(0.4, 1.0, up)); }
`;
const suns = () => ({ uSun: { value: SUN_WORLD }, uTime: { value: 0 } });

/** Sheer silk gathered at the columns, breathing with the morning. */
export class Curtains {
  constructor(columns, centre, floor) {
    const across = 34, down = 44, places = [], indices = [], sides = [];
    const tall = 4.42;
    for (const bay of [1, 11, 5, 7, 4, 8]) {
      const ends = [columns[(bay + 11) % 12], columns[bay % 12]];
      for (const end of [0, 1]) {
        const start = places.length / 3, from = ends[end], to = ends[1 - end], way = to.clone().sub(from).normalize(), inward = centre.clone().sub(from.clone().add(to).multiplyScalar(0.5)).setY(0).normalize();
        for (let j = 0; j <= down; j++) for (let i = 0; i <= across; i++) {
          places.push(from.x + way.x * 0.30, floor + tall, from.z + way.z * 0.30);
          sides.push(i / across, j / down, way.x, way.z, inward.x, inward.z, bay * 2 + end);
        }
        for (let j = 0; j < down; j++) for (let i = 0; i < across; i++) { const a = start + j * (across + 1) + i; indices.push(a, a + 1, a + across + 1, a + 1, a + across + 2, a + across + 1); }
      }
    }
    const geometry = new THREE.BufferGeometry().setIndex(indices), packed = new THREE.InterleavedBuffer(new Float32Array(sides), 7);
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(places, 3));
    geometry.setAttribute('aCloth', new THREE.InterleavedBufferAttribute(packed, 2, 0)).setAttribute('aWays', new THREE.InterleavedBufferAttribute(packed, 4, 2)).setAttribute('aSeed', new THREE.InterleavedBufferAttribute(packed, 1, 6));
    this.mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
      side: THREE.DoubleSide, transparent: true, depthWrite: false, uniforms: suns(),
      vertexShader: /* glsl */ `
        attribute vec2 aCloth; attribute vec4 aWays; attribute float aSeed; uniform float uTime; varying vec3 vSpot; varying vec2 vCloth; varying float vFold;
        vec3 laid(vec2 q) {
          float down = q.y * ${tall.toFixed(2)}, waist = exp(-pow((q.y - 0.62) / 0.16, 2.0)), breath = 0.5 + 0.5 * sin(uTime * 0.42 + aSeed * 1.9), gust = 0.5 + 0.5 * sin(uTime * 0.23 + aSeed);
          float wide = mix(1.05, 0.26, waist) * (1.0 + 0.10 * gust * smoothstep(0.65, 1.0, q.y));
          float fold = sin(q.x * 34.0 + aSeed * 2.0 + 0.9 * sin(q.y * 3.0 + aSeed)) * mix(0.045, 0.028, waist) + sin(q.x * 13.0 + aSeed) * 0.035;
          float loose = smoothstep(0.66, 1.0, q.y), belly = sin(q.y * 1.6) * (1.0 - waist);
          float out_ = fold + 0.10 * breath * belly * q.x + loose * loose * (0.42 * breath + 0.10 * sin(uTime * 1.1 + q.x * 3.0 + aSeed)) * (0.3 + q.x) - 0.22 * waist * 0.0;
          vec2 flat_ = aWays.xy * q.x * wide + aWays.zw * out_;
          return position + vec3(flat_.x, -down + 0.05 * loose * breath, flat_.y);
        }
        void main() { vec3 p = laid(aCloth); vSpot = p; vCloth = aCloth; vFold = sin(aCloth.x * 34.0 + aSeed * 2.0 + 0.9 * sin(aCloth.y * 3.0 + aSeed)); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); }`,
      fragmentShader: /* glsl */ `
        varying vec3 vSpot; varying vec2 vCloth; varying float vFold; ${LIGHT}
        void main() {
          vec3 n = normalize(cross(dFdx(vSpot), dFdy(vSpot))), eye = normalize(cameraPosition - vSpot);
          float facing = abs(dot(n, eye)), lit = abs(dot(n, uSun));
          float hem = smoothstep(0.985, 0.992, vCloth.y) + smoothstep(0.985, 0.995, vCloth.x);
          float veil = 1.0 - pow(0.60, 1.0 / max(facing, 0.12));
          vec3 colour = vec3(0.98, 0.95, 0.91) * (vec3(0.50, 0.52, 0.60) + vec3(1.0, 0.84, 0.64) * (0.30 + 0.42 * lit) + 0.05 * vFold);
          gl_FragColor = vec4(mix(colour, vec3(0.92, 0.70, 0.36), 0.55 * clamp(hem, 0.0, 1.0)), clamp(veil + 0.3 * hem, 0.0, 0.94));
        }`,
    }));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 6;
  }

  update(time) {
    this.mesh.material.uniforms.uTime.value = time;
  }
}

/** White doves on the wing round the dome. */
export class Doves {
  constructor(centre, count = 11) {
    const places = [], parts = [], indices = [];
    const patch = (rows, part) => {
      const start = places.length / 3, wide = rows[0].length;
      for (const row of rows) for (const [x, y, z, reach = 0] of row) places.push(x, y, z), parts.push(part, reach);
      for (let j = 0; j + 1 < rows.length; j++) for (let i = 0; i + 1 < wide; i++) { const a = start + j * wide + i; indices.push(a, a + 1, a + wide, a + 1, a + wide + 1, a + wide); }
    };
    const body = [[0.165, 0.002, 0.012], [0.150, 0.010, 0.010], [0.138, 0.019, 0.010], [0.120, 0.023, 0.008], [0.100, 0.022, 0.003], [0.070, 0.033, -0.004], [0.030, 0.043, -0.010], [-0.02, 0.040, -0.008], [-0.07, 0.024, 0.0], [-0.11, 0.010, 0.004]];
    patch(body.map(([x, r, y]) => Array.from({ length: 13 }, (_, k) => [x, y + r * Math.cos((k / 12) * TAU), r * Math.sin((k / 12) * TAU)])), 0);
    patch([0, 0.5, 1].map((t) => Array.from({ length: 15 }, (_, k) => { const a = (k / 14 - 0.5) * 1.15, r = t * (0.125 + 0.007 * Math.cos(k * Math.PI)); return [-0.085 - r * Math.cos(a), 0.004, r * Math.sin(a)]; })), 0);
    for (const side of [-1, 1]) patch(Array.from({ length: 19 }, (_, k) => {
      const s = k / 18, x = 0.052 - 0.055 * s * s + 0.055 * Math.sin(Math.min(s * 2.2, 1) * Math.PI) * 0.5, chord = (0.125 - 0.02 * s) * Math.sqrt(1 - Math.max(0, (s - 0.72) / 0.29) ** 2) * (1 + 0.07 * Math.cos(k * Math.PI));
      return [0, 0.35, 1].map((t) => [x - chord * t, 0.018 * (1 - t) - 0.004, side * (0.022 + 0.30 * s), side * s]);
    }), 1);
    const geometry = new THREE.BufferGeometry().setIndex(indices);
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(places, 3)).setAttribute('aPart', new THREE.Float32BufferAttribute(parts, 2));
    this.phases = new THREE.InstancedBufferAttribute(new Float32Array(2 * count), 2);
    geometry.setAttribute('aFlight', this.phases);
    this.mesh = new THREE.InstancedMesh(geometry, new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: suns(),
      vertexShader: /* glsl */ `
        attribute vec2 aPart, aFlight; varying vec3 vSpot;
        void main() {
          vec3 p = position;
          if (aPart.x > 0.5) {
            float s = abs(aPart.y), lift = aFlight.y * sin(aFlight.x) + 0.16, tip = aFlight.y * sin(aFlight.x - 0.9);
            p.y += 0.32 * (lift * s + 0.55 * (tip - lift) * s * s);
            p.z *= 1.0 - 0.22 * s * abs(lift);
            p.x -= 0.03 * s * cos(aFlight.x) * aFlight.y;
          }
          vec4 w = modelMatrix * instanceMatrix * vec4(p, 1.0); vSpot = w.xyz; gl_Position = projectionMatrix * viewMatrix * w;
        }`,
      fragmentShader: /* glsl */ `
        varying vec3 vSpot; ${LIGHT}
        void main() {
          vec3 n = normalize(cross(dFdx(vSpot), dFdy(vSpot))), eye = normalize(cameraPosition - vSpot);
          if (dot(n, eye) < 0.0) n = -n;
          float lit = dot(n, uSun);
          gl_FragColor = vec4(vec3(0.95, 0.94, 0.92) * (mix(vec3(0.58, 0.52, 0.54), vec3(0.50, 0.60, 0.80), n.y * 0.5 + 0.5) * 0.72 + vec3(1.0, 0.86, 0.68) * (0.85 * max(lit, 0.0) + 0.40 * max(-lit, 0.0))), 1.0);
        }`,
    }), count);
    this.mesh.frustumCulled = false;
    this.paths = Array.from({ length: count }, (_, k) => ({ centre: centre.clone().add(new THREE.Vector3(rand(-5, 8), rand(-3.2, 5), rand(-9, 9))), radius: rand(8, 17), rate: rand(0.26, 0.42) * (k % 3 ? 1 : -1), phase: rand(0, TAU), beat: rand(9, 12) }));
    this.frame = { ahead: new THREE.Vector3(), up: new THREE.Vector3(), side: new THREE.Vector3(), spot: new THREE.Vector3(), matrix: new THREE.Matrix4() };
  }

  update(time) {
    const { ahead, up, side, spot, matrix } = this.frame;
    this.paths.forEach(({ centre, radius, rate, phase, beat }, k) => {
      const a = phase + rate * time, sense = Math.sign(rate);
      spot.set(centre.x + radius * Math.cos(a), centre.y + 1.4 * Math.sin(a * 1.7 + phase), centre.z + radius * 0.8 * Math.sin(a));
      ahead.set(-Math.sin(a) * sense, 0.14 * Math.cos(a * 1.7 + phase), 0.8 * Math.cos(a) * sense).normalize();
      up.set(-Math.cos(a) * 0.45, 1, -Math.sin(a) * 0.45).normalize();
      side.crossVectors(ahead, up).normalize(), up.crossVectors(side, ahead);
      this.mesh.setMatrixAt(k, matrix.makeBasis(ahead, up, side).setPosition(spot));
      const gliding = THREE.MathUtils.smoothstep(Math.sin(time * 0.55 + phase * 5), 0.2, 0.75);
      this.phases.setXY(k, time * beat + phase * 9, 0.85 * (1 - gliding) + 0.04);
    });
    this.phases.needsUpdate = this.mesh.instanceMatrix.needsUpdate = true;
  }
}

/** Down that is always falling and never lands. */
export class Plumes {
  constructor(count = 46) {
    const geometry = new THREE.InstancedBufferGeometry().setIndex([0, 1, 2, 1, 3, 2, 2, 3, 4, 3, 5, 4]);
    geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, -1, 1, 0, 1, 1, 0, -1, 2, 0, 1, 2, 0], 3));
    geometry.setAttribute('aSeed', new THREE.InstancedBufferAttribute(new Float32Array(Array.from({ length: 4 * count }, Math.random)), 4));
    geometry.instanceCount = count;
    this.mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
      side: THREE.DoubleSide, transparent: true, depthWrite: false, uniforms: { ...suns(), uAround: { value: new THREE.Vector3() } },
      vertexShader: /* glsl */ `
        attribute vec4 aSeed; uniform vec3 uAround; uniform float uTime; varying vec2 vUv; varying vec3 vSpot; varying float vFade;
        void main() {
          vec3 size = vec3(15.0, 8.0, 15.0), drift = vec3(0.10, -0.17 - 0.09 * aSeed.w, 0.07) * uTime + 0.35 * sin(uTime * (0.5 + aSeed.w) * vec3(1.0, 0.0, 0.8) + aSeed.wxy * 30.0);
          vec3 low = uAround - size * 0.5, spot = low + fract((aSeed.xyz * size + drift - low) / size) * size;
          float a = aSeed.w * 40.0 + 0.7 * sin(uTime * 0.7 + aSeed.x * 20.0), b = 1.2 * sin(uTime * (0.6 + 0.5 * aSeed.y) + aSeed.z * 20.0), span_ = 0.022 + 0.026 * aSeed.y;
          vec3 along = normalize(vec3(cos(a), 0.45 * sin(b), sin(a))), side = normalize(cross(along, vec3(0.3 * sin(b), 1.0, 0.3 * cos(b)))), over = cross(side, along);
          float t = position.y - 1.0;
          vec3 p = spot + along * t * span_ + side * position.x * span_ * 0.42 + over * (t * t * 0.35 * span_ - abs(position.x) * 0.10 * span_);
          vUv = vec2(position.x, position.y * 0.5); vSpot = p;
          vec3 off = abs(spot - uAround) / (size * 0.5);
          vFade = smoothstep(1.0, 0.75, max(off.x, max(off.y, off.z))) * smoothstep(0.35, 0.9, distance(p, cameraPosition));
          gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        varying vec2 vUv; varying vec3 vSpot; varying float vFade; ${LIGHT}
        void main() {
          float t = vUv.y, x = abs(vUv.x), wide = 0.92 * pow(sin(3.14159 * pow(t, 0.62)), 0.8) + 0.02, quill = smoothstep(0.05, 0.02, x);
          float barbs = 0.75 + 0.25 * sin((t * 70.0 - x * 16.0)), fluff = smoothstep(0.32, 0.05, t);
          float body = smoothstep(wide, wide - mix(0.10, 0.55, fluff), x) * mix(barbs, 0.65, fluff);
          float alpha = max(body, quill * step(t, 0.9)) * vFade;
          if (alpha < 0.02) discard;
          vec3 n = normalize(cross(dFdx(vSpot), dFdy(vSpot)));
          gl_FragColor = vec4(vec3(0.62, 0.62, 0.68) + vec3(0.62, 0.52, 0.40) * abs(dot(n, uSun)), alpha);
        }`,
    }));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 7;
  }

  update(time, eye) {
    this.mesh.material.uniforms.uTime.value = time;
    this.mesh.material.uniforms.uAround.value.copy(eye);
  }
}

/** Warm water in the marble, and what spills over the shell into it. */
export class Fountain {
  constructor(centre, radius, level) {
    const uniforms = { ...suns(), uCentre: { value: centre } }, spouts = 9;
    const water = new THREE.Mesh(new THREE.CircleGeometry(radius + 0.004, 96).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
      transparent: true, uniforms,
      vertexShader: 'varying vec3 vSpot; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vSpot = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: /* glsl */ `
        varying vec3 vSpot; uniform float uTime; uniform vec3 uCentre; ${LIGHT}${noise}
        float height(vec2 p) {
          float h = 0.0;
          for (int k = 0; k < ${spouts}; k++) {
            float a = float(k) / ${spouts}.0 * 6.2831853 + 0.35, d = distance(p, vec2(cos(a), sin(a)) * 0.68);
            h += 0.0052 * sin(d * 46.0 - uTime * 11.0 + float(k) * 1.7) * exp(-d * 3.4) / (0.35 + d);
          }
          return h + 0.004 * noise3(vec3(p * 5.0, uTime * 0.6)) + 0.002 * noise3(vec3(p * 13.0, uTime * 1.1));
        }
        void main() {
          vec2 p = vSpot.xz - uCentre.xz; float e = 0.006, h = height(p);
          vec3 n = normalize(vec3(h - height(p + vec2(e, 0.0)), e, h - height(p + vec2(0.0, e)))), way = normalize(vSpot - cameraPosition), back = reflect(way, n);
          float mirror = 0.02 + 0.98 * pow(clamp(1.0 - dot(-way, n), 0.0, 1.0), 5.0), glint = pow(max(dot(back, uSun), 0.0), 900.0) * 26.0;
          float net = pow(1.0 - abs(noise3(vec3(p * 4.2 + n.xz * 0.6, uTime * 0.5)) * 2.0 - 1.0) * 0.999, 5.0) + pow(1.0 - abs(noise3(vec3(p * 6.7 - n.xz, uTime * 0.4 + 7.0)) * 2.0 - 1.0) * 0.999, 6.0);
          vec3 body = vec3(0.42, 0.72, 0.80) * 0.62 + vec3(0.85, 0.88, 0.76) * 0.32 * net;
          gl_FragColor = vec4(mix(body, skyAt(back), mirror) + vec3(1.0, 0.86, 0.66) * glint, mix(0.46, 1.0, mirror));
        }`,
    }));
    water.position.copy(centre).setY(level);
    water.renderOrder = 4;
    const falls = new THREE.Mesh(Fountain.sheets(spouts, level), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms,
      vertexShader: 'attribute vec3 aFall; varying vec3 vFall, vSpot; void main() { vFall = aFall; vec4 w = modelMatrix * vec4(position, 1.0); vSpot = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: /* glsl */ `
        varying vec3 vFall, vSpot; uniform float uTime; ${LIGHT}${noise}
        void main() {
          float s = clamp(vFall.x, -1.0, 1.0), t = clamp(vFall.y, 0.0, 1.0), fell = sqrt(t + 0.02), run = fell * 5.5 - uTime * 3.1;
          float thread = noise3(vec3(s * 5.0 + vFall.z * 9.0, run * 0.9, vFall.z)), fine = noise3(vec3(s * 17.0, run * 3.0, vFall.z * 3.0));
          float edge = 1.0 - smoothstep(0.55, 1.0, abs(s)), torn = smoothstep(0.24 + 0.36 * t, 0.62 + 0.30 * t, thread * 0.75 + fine * 0.35 + 0.18);
          vec3 n = normalize(cross(dFdx(vSpot), dFdy(vSpot)) + vec3(0.0, 1e-4, 0.0) + 0.6 * vec3(thread - 0.5, fine - 0.5, 0.2)), way = normalize(vSpot - cameraPosition);
          float glint = pow(max(dot(reflect(way, n), uSun), 0.0), 60.0) * 3.0;
          gl_FragColor = vec4(vec3(0.72, 0.82, 0.90) + 0.45 * fine + vec3(1.0, 0.88, 0.7) * glint, edge * torn * mix(0.42, 0.66, t));
        }`,
    }));
    falls.position.copy(centre);
    falls.renderOrder = 5;
    this.uniforms = uniforms;
    this.group = new THREE.Group().add(water, falls);
  }

  static sheets(spouts, level) {
    const places = [], falls = [], indices = [], top = 1.40;
    for (let k = 0; k < spouts; k++) {
      const a = (k / spouts) * TAU + 0.35, start = places.length / 3;
      for (let j = 0; j <= 18; j++) for (let i = 0; i <= 6; i++) {
        const t = j / 18, s = i / 3 - 1, r = 0.47 + 0.21 * Math.sqrt(t), wide = 0.062 * (1 - 0.45 * t), turn = a + (s * wide) / r;
        places.push(Math.cos(turn) * r, top + 0.02 * (1 - (2 * t - 0) ** 2) * (t < 0.5 ? 1 : 0) - (top - level) * t * t * 1.0, Math.sin(turn) * r), falls.push(s, t, k);
      }
      for (let j = 0; j < 18; j++) for (let i = 0; i < 6; i++) { const b = start + j * 7 + i; indices.push(b, b + 1, b + 7, b + 1, b + 8, b + 7); }
    }
    return new THREE.BufferGeometry().setIndex(indices).setAttribute('position', new THREE.Float32BufferAttribute(places, 3)).setAttribute('aFall', new THREE.Float32BufferAttribute(falls, 3));
  }

  update(time) {
    this.uniforms.uTime.value = time;
  }
}

/** Seven notes to the octave, from the longest string to the shortest. */
const SCALE = [0, 2, 4, 5, 7, 9, 11];
const STRUM = 0.030;

/** Strings to be run along with the eye while the button is held. */
export class HarpStrings {
  constructor(pairs, sounds) {
    const { length: count } = pairs, geometry = new THREE.InstancedBufferGeometry(), rungs = 24;
    this.lines = pairs.map(([a, b]) => new THREE.Line3(new THREE.Vector3(...a), new THREE.Vector3(...b)));
    this.lines.sort((a, b) => b.distance() - a.distance());
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(Array.from({ length: 2 * (rungs + 1) }, (_, k) => [k % 2 ? 1 : -1, Math.floor(k / 2) / rungs, 0]).flat(), 3));
    geometry.setIndex(Array.from({ length: rungs }, (_, k) => [2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 1, 2 * k + 3, 2 * k + 2]).flat());
    geometry.setAttribute('aFrom', new THREE.InstancedBufferAttribute(new Float32Array(this.lines.flatMap(({ start }) => start.toArray())), 3));
    geometry.setAttribute('aTo', new THREE.InstancedBufferAttribute(new Float32Array(this.lines.flatMap(({ end }) => end.toArray())), 3));
    geometry.setAttribute('aHue', new THREE.InstancedBufferAttribute(new Float32Array(this.lines.map((_, k) => (k % 7 === 0 ? 1 : k % 7 === 3 ? 2 : 0))), 1));
    this.ringing = new THREE.InstancedBufferAttribute(new Float32Array(count), 1);
    geometry.setAttribute('aRing', this.ringing);
    geometry.instanceCount = count;
    this.mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: suns(),
      vertexShader: /* glsl */ `
        attribute vec3 aFrom, aTo; attribute float aRing, aHue; varying float vAcross, vRing, vHue, vThin;
        void main() {
          vec3 spot = mix(aFrom, aTo, position.y), eye = cameraPosition - spot, side = normalize(cross(aTo - aFrom, eye));
          float least = length(eye) * 0.0011, belly = sin(3.14159265 * position.y), half_ = max(0.0016, least) + 0.013 * aRing * belly;
          vThin = min(1.0, 0.0016 / least); vAcross = position.x; vRing = 0.013 * aRing * belly / half_; vHue = aHue;
          gl_Position = projectionMatrix * viewMatrix * vec4(spot + side * position.x * half_, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        varying float vAcross, vRing, vHue, vThin;
        void main() {
          vec3 gut = vHue > 1.5 ? vec3(0.10, 0.14, 0.34) : vHue > 0.5 ? vec3(0.72, 0.10, 0.07) : vec3(1.05, 0.98, 0.86);
          float blur = 0.22 + 0.55 * pow(abs(vAcross), 4.0);
          gl_FragColor = vec4(gut + 0.5 * vRing, mix(smoothstep(1.0, 0.6, abs(vAcross)), blur * smoothstep(1.0, 0.92, abs(vAcross)), smoothstep(0.1, 0.6, vRing)) * mix(vThin, 1.0, 0.45));
        }`,
    }));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 6;
    Object.assign(this, { sounds, colliders: [], ray: new THREE.Raycaster(), string: -1, held: false });
    addEventListener('pointerup', () => (this.held = false));
    addEventListener('keyup', ({ code }) => code === 'KeyE' && (this.held = false));
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    const { origin, direction } = this.ray.ray, end = origin.clone().addScaledVector(direction, 2.6), near = new THREE.Vector3(), on = new THREE.Vector3();
    let best = STRUM, string = -1;
    this.lines.forEach(({ start, end: stop }, k) => {
      const ray = this.ray.ray, off = Math.sqrt(ray.distanceSqToSegment(start, stop, near, on));
      if (near.distanceTo(origin) < origin.distanceTo(end) && off < best) (best = off), (string = k);
    });
    if (this.held && string >= 0 && string !== this.string) this.run(this.string, string);
    this.string = string;
    return string >= 0 ? this : null;
  }

  /** Every string between two glances, so that a quick look does not skip any. */
  run(from, to) {
    if (from < 0) return this.pluck(to, 0.7);
    const step = Math.sign(to - from);
    for (let k = from + step, n = 0; k !== to + step; k += step, n++) this.pluck(k, 0.6, n * 0.012);
    return undefined;
  }

  use() {
    this.held = true;
    if (this.string >= 0) this.pluck(this.string, 1);
  }

  pluck(k, loud, delay = 0) {
    this.ringing.setX(k, Math.min(1, this.ringing.getX(k) + loud));
    this.sounds.harpString(12 * Math.floor(k / 7) + SCALE[k % 7], loud, delay);
  }

  block() {}

  close() {}

  update(time, delta) {
    for (let k = 0; k < this.ringing.count; k++) this.ringing.setX(k, this.ringing.getX(k) * Math.exp(-delta * (1.0 + 0.05 * k)));
    this.ringing.needsUpdate = true;
  }
}
