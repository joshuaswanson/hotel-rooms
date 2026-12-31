import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { DOOR_AT, FACET, PARTY, at, glowing, party, place } from './discolight.js';
import { hangFrom, meshesOf } from './geometry.js';
import { NOISE } from './glsl.js';
import { BANDS, NightCity, town } from './nightcity.js';
import { RECORDS, seconds } from './records.js';
import { PILE, shag } from './shag.js';

const { clamp, lerp } = THREE.MathUtils;
const REACH = 2.3, GROOVE = (33.3 / 60) * Math.PI * 2;
const rgb = (...c) => new THREE.Vector3(...c);

/** What a record does to the lights: the floor's colours, the four beams, and every lamp that can change. */
const MOODS = {
  gold: { tiles: [rgb(1, 0.42, 0.03), rgb(1, 0.03, 0.34), rgb(0.03, 0.42, 1), rgb(0.42, 0.06, 1)], pins: [rgb(1, 0.86, 0.60), rgb(1, 0.30, 0.55), rgb(0.35, 0.65, 1), rgb(1, 0.62, 0.22)], neon: rgb(1, 0.06, 0.36), ring: rgb(0.10, 0.42, 1), bed: rgb(1, 0.10, 0.45), par: rgb(1, 0.70, 0.40), floor: 1, rush: 0.34, warm: 1, chase: 1 },
  heat: { tiles: [rgb(1, 0.05, 0.02), rgb(1, 0.24, 0.01), rgb(0.62, 0.02, 0.55), rgb(1, 0.52, 0.06)], pins: [rgb(1, 0.36, 0.10), rgb(1, 0.12, 0.16), rgb(1, 0.66, 0.28), rgb(0.75, 0.20, 0.90)], neon: rgb(1, 0.05, 0.12), ring: rgb(1, 0.16, 0.02), bed: rgb(1, 0.10, 0.06), par: rgb(1, 0.52, 0.22), floor: 1, rush: 0.26, warm: 1.05, chase: 1 },
  slow: { tiles: [rgb(0.10, 0.06, 0.80), rgb(0.50, 0.04, 0.62), rgb(0.02, 0.24, 0.75), rgb(0.85, 0.07, 0.42)], pins: [rgb(0.80, 0.84, 1), rgb(0.62, 0.70, 1), rgb(0.95, 0.72, 0.86), rgb(0.70, 0.80, 1)], neon: rgb(0.85, 0.05, 0.45), ring: rgb(0.16, 0.07, 0.95), bed: rgb(0.50, 0.09, 0.90), par: rgb(0.85, 0.44, 0.40), floor: 0.55, rush: 0.10, warm: 0.7, chase: 0.25 },
  still: { tiles: [rgb(1, 0.46, 0.16), rgb(1, 0.46, 0.16), rgb(1, 0.46, 0.16), rgb(1, 0.46, 0.16)], pins: [rgb(1, 0.90, 0.75), rgb(1, 0.90, 0.75), rgb(1, 0.90, 0.75), rgb(1, 0.90, 0.75)], neon: rgb(1, 0.06, 0.36), ring: rgb(0.30, 0.22, 0.55), bed: rgb(1, 0.22, 0.30), par: rgb(1, 0.72, 0.44), floor: 0.22, rush: 0.03, warm: 1.1, chase: 0.2 },
};

const dice = (a, b, c) => { const x = Math.sin(a * 127.1 + b * 311.7 + c * 74.7) * 43758.5453; return x - Math.floor(x); };

/** How bright tile (i, j) is at a beat, and which of the mood's four colours it has. */
const FIGURES = {
  gold(i, j, beat) {
    const bar = Math.floor(beat / 4), step = Math.floor(beat), hit = Math.exp(-3.2 * (beat % 1)), figure = Math.floor(bar / 2) % 4;
    if (figure === 0) return [(i + j) % 2 === step % 2 ? 0.55 + 0.6 * hit : 0.10, (Math.floor((i + j) / 2) + bar + step) % 4];
    if (figure === 1) return [(i + j + 14 - Math.floor(beat * 2)) % 4 < 2 ? 0.95 : 0.12, Math.floor((i + j) / 4 + bar) % 4];
    const ring = Math.max(Math.abs(i - 3), Math.abs(j - 3));
    if (figure === 2) return [0.12 + 1.0 * Math.exp(-1.6 * ((beat * 2 - ring + 40) % 4)), (ring + bar) % 4];
    return [dice(i, j, step) > 0.45 ? 0.45 + 0.7 * hit : 0.10, Math.floor(4 * dice(j, i, step))];
  },
  heat(i, j, beat) {
    const bar = Math.floor(beat / 4), half = Math.floor(beat * 2), hit = Math.exp(-2.4 * ((beat * 2) % 1)), wide = [3, 1, 2, 0, 3, 2, 1, 2][half % 8];
    if (Math.floor(bar / 2) % 2) return [Math.min(Math.abs(i - 3), Math.abs(j - 3)) <= wide / 2 ? 0.5 + 0.65 * hit : 0.10, (Math.max(Math.abs(i - 3), Math.abs(j - 3)) + bar) % 4];
    const tall = 3.5 + 3.2 * Math.sin(j * 1.7 + half * 2.1) * (0.6 + 0.4 * hit);
    return [6 - i < tall ? 1 : 0.08, clamp(Math.floor((6 - i) / 2), 0, 3)];
  },
  slow(i, j, beat) {
    const wave = Math.sin(i * 0.7 + beat * 0.55) + Math.sin(j * 0.8 - beat * 0.37) + Math.sin((i + j) * 0.5 + beat * 0.21);
    return [0.55 + 0.22 * wave, (1.6 + 0.75 * wave + 4) % 4];
  },
  still: () => [0.8, 0],
};

/** Seven tiles by seven, each with its own lamps, warm to the touch of a shoe. */
class DanceFloor {
  constructor({ from, tile, count }) {
    Object.assign(this, { from, tile, count, warmth: new Float32Array(count * count), under: -1 });
    this.data = new Float32Array(count * count * 4);
    this.texture = new THREE.DataTexture(this.data, count, count, THREE.RGBAFormat, THREE.FloatType);
  }

  cell(u, v) {
    const i = Math.floor((u - this.from[0]) / this.tile), j = Math.floor((v - this.from[1]) / this.tile);
    return i >= 0 && j >= 0 && i < this.count && j < this.count ? i + j * this.count : -1;
  }

  dress(material) {
    material.color.setScalar(0.10);
    glowing(material, { uTiles: { value: this.texture } }, 'uniform sampler2D uTiles;', /* glsl */ `
      vec2 grid = (vec2(vWorld.x - ${DOOR_AT.x.toFixed(3)}, ${DOOR_AT.z.toFixed(3)} - vWorld.z) - vec2(${this.from.map((x) => x.toFixed(4)).join(', ')})) / ${this.tile.toFixed(4)};
      vec2 cell = clamp(floor(grid), 0.0, ${(this.count - 1).toFixed(1)}), spot = fract(grid) - 0.5;
      vec3 lit = texelFetch(uTiles, ivec2(cell), 0).rgb;
      vec2 bulb = (abs(spot) - 0.24) * 6.0, rim = smoothstep(0.5, 0.40, abs(spot));
      float frost = 0.94 + 0.12 * speck(floor(vWorld.xz * 900.0)), pool = 0.42 + 0.75 * exp(-dot(bulb, bulb)) + 0.5 * exp(-18.0 * dot(spot, spot));
      glow = 0.42 * (lit * pool + max(lit.r, max(lit.g, lit.b)) * lit * 0.35 * exp(-3.0 * dot(bulb, bulb))) * (0.45 + 0.55 * rim.x * rim.y) * frost;`);
  }

  /** Lights the tiles and hands back what each sixth of the floor gives off. */
  play(figures, mood, beat, delta, [u, v], zones) {
    const { count, data, warmth } = this, under = this.cell(u, v);
    if (under >= 0 && under !== this.under) for (let k = 0; k < warmth.length; k++) if (Math.abs((k % count) - (under % count)) + Math.abs(Math.floor(k / count) - Math.floor(under / count)) === 1) warmth[k] = Math.max(warmth[k], 0.35);
    this.under = under;
    const colour = rgb(), tally = [0, 0, 0, 0, 0, 0];
    for (const zone of zones) zone.set(0, 0, 0);
    for (let j = 0; j < count; j++) for (let i = 0; i < count; i++) {
      const k = i + j * count;
      warmth[k] = k === under ? Math.min(1, warmth[k] + delta * 9) : warmth[k] * Math.exp(-delta * 1.7);
      colour.set(0, 0, 0);
      for (const [name, share] of figures) {
        if (share < 0.004) continue;
        const [level, hue] = FIGURES[name](i, j, beat), low = Math.floor(hue) % 4, { tiles } = MOODS[name], blend = hue - Math.floor(hue);
        colour.addScaledVector(tiles[low], level * share * (1 - blend)).addScaledVector(tiles[(low + 1) % 4], level * share * blend);
      }
      colour.multiplyScalar(mood.floor).addScalar(1.15 * warmth[k]);
      const ease = 1 - Math.exp(-delta * 22);
      for (const [c, value] of colour.toArray().entries()) data[4 * k + c] += (value - data[4 * k + c]) * ease;
      const zone = (i < 4 ? 0 : 3) + (j < 2 ? 0 : j < 5 ? 1 : 2);
      zones[zone].x += data[4 * k], zones[zone].y += data[4 * k + 1], zones[zone].z += data[4 * k + 2];
      tally[zone]++;
    }
    zones.forEach((zone, k) => zone.divideScalar(tally[k]));
    this.texture.needsUpdate = true;
  }
}

/** Hundreds of little flat mirrors, the same ones that throw the light about. */
function ball(where, radius) {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(radius, 128, 96), new THREE.ShaderMaterial({
    uniforms: { ...party, uCube: { value: null } },
    vertexShader: 'varying vec3 vSide, vWorld; void main() { vSide = normalize(position); vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vSide, vWorld; uniform samplerCube uCube; ${PARTY}
      void main() {
        vec3 n = normalize(vSide), view = normalize(vWorld - cameraPosition);
        float up = asin(clamp(n.y, -1.0, 1.0)), row = floor(up / ${FACET}), level = (row + 0.5) * ${FACET}, around = max(floor(6.2831853 * cos(level) / ${FACET}), 3.0);
        float turn = (atan(n.z, n.x) + uSpin) / 6.2831853 * around, column = floor(turn), lon = (column + 0.5) / around * 6.2831853 - uSpin;
        vec2 name = vec2(row, mod(column, around)), tile = abs(vec2(turn - column, up / ${FACET} - row) - 0.5), tilt = (vec2(speck(name), speck(name + 31.7)) - 0.5) * 0.045;
        vec3 face = normalize(vec3(cos(level + tilt.y) * cos(lon + tilt.x), sin(level + tilt.y), cos(level + tilt.y) * sin(lon + tilt.x)));
        vec3 away = reflect(view, face), colour = min(textureLod(uCube, away * vec3(-1.0, 1.0, 1.0), 0.0).rgb, 3.0) * 0.86 * (0.80 + 0.30 * speck(name + 2.0));
        for (int k = 0; k < 4; k++) {
          vec3 lamp = normalize(uPins[k] - vWorld);
          colour += uPinColours[k] * (4.0 * smoothstep(0.9965, 0.9990, dot(away, lamp)) + 0.07 * pow(max(dot(away, lamp), 0.0), 60.0));
        }
        float blur = fwidth(up) / ${FACET}, gap = smoothstep(0.475 + blur, 0.455 - blur, max(tile.x, tile.y));
        gl_FragColor = vec4(colour * mix(0.10, 1.0, gap), 1.0);
      }`,
  }));
  mesh.position.copy(where);
  return mesh;
}

/** Smoke in the air, where the four beams cross it on their way to the ball. */
function beams(from, to, radius) {
  const group = new THREE.Group();
  from.forEach((pin, k) => {
    const way = to.clone().sub(pin), long = way.length() - radius * 0.8;
    const cone = new THREE.Mesh(new THREE.CylinderGeometry(0.035, radius * 0.92, long, 40, 1, true).translate(0, -long / 2, 0), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: party,
      vertexShader: 'varying vec3 vWorld; varying float vEdge, vAlong; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; vAlong = -position.y; vEdge = abs(dot(normalize(mat3(modelMatrix) * normal), normalize(cameraPosition - vWorld))); gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
      fragmentShader: `varying vec3 vWorld; varying float vEdge, vAlong; ${PARTY} ${NOISE} void main() { float smoke = 0.35 + 1.1 * noise3(vWorld * 3.2 + vec3(0.0, -0.10 * uPartyTime, 0.16 * uPartyTime)); gl_FragColor = vec4(uPinColours[${k}] * 0.020 * smoke * vEdge * vEdge * smoothstep(0.0, 0.5, ${long.toFixed(3)} - vAlong) / (0.5 + 0.55 * vAlong), 1.0); }`,
    }));
    cone.position.copy(pin);
    cone.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), way.normalize());
    const lens = new THREE.Mesh(new THREE.CircleGeometry(0.044, 28), new THREE.ShaderMaterial({ uniforms: party, vertexShader: 'varying vec2 vUv; void main() { vUv = uv - 0.5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: `varying vec2 vUv; ${PARTY} void main() { gl_FragColor = vec4(uPinColours[${k}] * (0.3 + 1.6 * smoothstep(0.42, 0.0, length(vUv))), 1.0); }` }));
    lens.position.copy(pin).addScaledVector(way, 0.060);
    lens.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), way);
    group.add(cone, lens);
  });
  return group;
}

const LAVA = [{ wax: [1.0, 0.16, 0.03], oil: [0.75, 0.10, 0.22] }, { wax: [1.0, 0.45, 0.04], oil: [0.55, 0.12, 0.02] }, { wax: [0.95, 0.08, 0.45], oil: [0.20, 0.06, 0.50] }];

/** Wax that warms, lets go, floats up, cools and comes back down. */
function lavaLamp(where, k) {
  const { wax, oil } = LAVA[k], glass = new THREE.Mesh(new THREE.CylinderGeometry(0.0285, 0.050, 0.231, 48).translate(0, 0.27, 0), new THREE.ShaderMaterial({
    uniforms: { ...party, uWax: { value: rgb(...wax) }, uOil: { value: rgb(...oil) }, uSeed: { value: k * 17.3 } },
    vertexShader: 'varying vec3 vLocal, vEye, vSide; void main() { vLocal = position; vSide = normal; vEye = (inverse(modelMatrix) * vec4(cameraPosition, 1.0)).xyz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vLocal, vEye, vSide; uniform vec3 uWax, uOil; uniform float uSeed, uPartyTime;
      float girth(float y) { return mix(0.047, 0.0265, clamp((y - 0.155) / 0.23, 0.0, 1.0)); }
      float melt(float a, float b, float k) { float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0); return mix(b, a, h) - k * h * (1.0 - h); }
      float lump(vec3 p) {
        float t = uPartyTime * 0.055 + uSeed, d = p.y - 0.164 - 0.004 * sin(p.x * 60.0 + t * 9.0);
        d = melt(d, 0.379 - p.y, 0.008);
        for (int k = 0; k < 6; k++) {
          float n = float(k), phase = t * (0.7 + 0.13 * n) + n * 2.4, y = 0.268 + 0.094 * sin(phase) + 0.014 * sin(phase * 2.3), room = girth(y);
          vec2 at = vec2(sin(phase * 1.7 + n), cos(phase * 1.3 + n * 2.0)) * room * 0.36;
          float size = 0.0085 + 0.0065 * fract(n * 0.618), slow = 1.0 + 0.35 * cos(phase);
          vec3 q = p - vec3(at.x, y, at.y); q.y /= slow;
          d = melt(d, length(q) - size, 0.017);
        }
        return d;
      }
      void main() {
        vec3 ray = normalize(vLocal - vEye), p = vLocal + ray * 0.002; float hit = 0.0, went = 0.0;
        for (int k = 0; k < 40; k++) { float d = lump(p); if (d < 0.0004) { hit = 1.0; break; } p += ray * max(d * 0.8, 0.0006); went += max(d * 0.8, 0.0006); if (length(p.xz) > girth(p.y) || p.y < 0.155 || p.y > 0.385) break; }
        float heat = 1.0 - smoothstep(0.16, 0.40, vLocal.y);
        vec3 colour = uOil * (0.18 + 0.95 * heat * heat) * (0.7 + went * 9.0);
        if (hit > 0.5) {
          vec2 e = vec2(0.0012, 0.0); vec3 n = normalize(vec3(lump(p + e.xyy) - lump(p - e.xyy), lump(p + e.yxy) - lump(p - e.yxy), lump(p + e.yyx) - lump(p - e.yyx)));
          float below = 0.5 - 0.5 * n.y, warm = 1.0 - smoothstep(0.16, 0.42, p.y);
          colour = uWax * (0.35 + 1.5 * below * (0.35 + warm) + 0.9 * warm * warm) + vec3(1.0, 0.7, 0.3) * 0.35 * below * warm;
        }
        vec3 side = normalize(vSide), view = normalize(vEye - vLocal); float edge = 1.0 - abs(dot(side, view));
        float window_ = smoothstep(0.985, 0.997, dot(reflect(-view, side), normalize(vec3(0.75, 0.25, 0.5)))) + 0.6 * smoothstep(0.985, 0.995, dot(reflect(-view, side), normalize(vec3(-0.6, 0.3, -0.7))));
        gl_FragColor = vec4(colour * (1.0 - 0.55 * pow(edge, 3.0)) + vec3(0.5) * window_ + vec3(0.10, 0.06, 0.09) * pow(edge, 4.0), 1.0);
      }`,
  }));
  glass.position.copy(where);
  return glass;
}

/** A fountain of glass threads with light only at their ends. */
function fibreLamp(where) {
  const threads = 340, steps = 7, lines = [], tips = [], hues = [], shine = [];
  for (let k = 0; k < threads; k++) {
    const turn = k * 2.39996, lean = Math.sqrt((k + 0.5) / threads), long = 0.20 + 0.05 * dice(k, 1, 1), spot = (t) => [Math.cos(turn) * lean * long * 0.95 * t ** 1.5, long * (t * (1 - 0.18 * lean) - 0.62 * lean * lean * t * t * t), Math.sin(turn) * lean * long * 0.95 * t ** 1.5];
    for (let s = 0; s < steps; s++) for (const t of [s / steps, (s + 1) / steps]) lines.push(...spot(t)), shine.push(t);
    tips.push(...spot(1)), hues.push(dice(k, 2, 2));
  }
  const thread = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(lines, 3)).setAttribute('aAlong', new THREE.Float32BufferAttribute(shine, 1)), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: party,
    vertexShader: 'attribute float aAlong; varying float vAlong; void main() { vAlong = aAlong; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying float vAlong; ${PARTY} void main() { gl_FragColor = vec4((uBlue * 0.10 + 0.012) * (0.4 + vAlong), 1.0); }`,
  }));
  const ends = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(tips, 3)).setAttribute('aHue', new THREE.Float32BufferAttribute(hues, 1)), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: party,
    vertexShader: `attribute float aHue; varying vec3 vHue; uniform float uPartyTime; void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); float size = 4.2 / gl_Position.w; gl_PointSize = max(size, 1.5); vec3 wheel = 0.5 + 0.5 * cos(6.2831853 * (0.10 * uPartyTime + 0.22 * position.y / 0.2 + vec3(0.0, 0.33, 0.67))); vHue = mix(wheel, vec3(1.0), 0.18) * (0.6 + 1.6 * pow(0.5 + 0.5 * sin(uPartyTime * 2.0 + aHue * 40.0), 3.0)) * min(size / 1.5, 1.0); }`,
    fragmentShader: 'varying vec3 vHue; void main() { gl_FragColor = vec4(vHue * 1.6 * smoothstep(0.5, 0.1, length(gl_PointCoord - 0.5)), 1.0); }',
  }));
  const lamp = new THREE.Group();
  lamp.position.copy(where);
  lamp.add(thread, ends);
  return lamp;
}

/** Light from the shelf comes up through a bottle, more where there is more to look through. */
function spirits(material) {
  const tint = rgb(...material.name.match(/\d\.\d\d/g).map(Number));
  material.color.setRGB(tint.x * 0.05, tint.y * 0.05, tint.z * 0.05);
  Object.assign(material, { roughness: 0.05, metalness: 0 });
  glowing(material, { uTint: { value: tint } }, 'uniform vec3 uTint;', /* glsl */ `
    float facing = abs(dot(normalize(vNormal), normalize(vViewPosition))), rise = fract(vWorld.y * 2.9);
    glow = uTint * (0.05 + 0.62 * pow(facing, 2.6)) * (0.55 + 0.45 * smoothstep(0.8, 0.0, rise)) * uWarm.r * 0.36 + uTint * uTint * 0.10 * smoothstep(0.45, 0.2, facing);`);
}

/** Every sequin hangs its own way and catches a lamp when it can. */
function sequins(material) {
  const tint = material.name === 'rubysequin' ? rgb(1, 0.10, 0.22) : rgb(1, 0.66, 0.24);
  glowing(material, { uTint: { value: tint } }, 'uniform vec3 uTint;', /* glsl */ `
    vec3 cell = floor(vWorld * 210.0), look = normalize(cameraPosition - vWorld);
    vec3 way = normalize(vec3(speck(cell.xy + cell.z), speck(cell.yz + cell.x * 1.7), speck(cell.zx + cell.y * 2.3)) - 0.5);
    float lean = dot(reflect(-look, way), normalize(vec3(sin(uSpin * 2.0 + cell.y), 1.2, cos(uSpin * 2.0 + cell.x))));
    glow = uTint * (0.035 + 3.2 * smoothstep(0.93, 0.995, lean)) * (0.6 + 0.4 * uPar);`);
}

/**
 * The whole of one wall, showing whoever looks the room twice over. Reflector tilts its near plane to hide what is behind the
 * glass, which leaves too little depth for a floor two fingers high; nothing stands behind this wall, so it looks straight.
 */
function lookingGlass([back, front, right, , high], city) {
  const pane = new Reflector(new THREE.PlaneGeometry(front - back, high), { textureWidth: 1600, textureHeight: 1000, multisample: 4, clipBias: 0.001, color: 0x9a918c });
  pane.position.copy(at((back + front) / 2, right + 0.001, high / 2));
  pane.rotation.y = Math.PI;
  const reflect = pane.onBeforeRender;
  pane.onBeforeRender = (...given) => {
    const [, scene, camera] = given;
    pane.getReflectionCamera(camera).layers.mask = camera.layers.mask;
    scene.onBeforeRender = (renderer, seen, twin) => twin.projectionMatrix.copy(camera.projectionMatrix);
    const { uDirect } = city.river.material.uniforms;
    uDirect.value = 0;
    reflect.apply(pane, given);
    scene.onBeforeRender = () => {};
    uDirect.value = 1;
  };
  return pane;
}

/** A turntable. Touching a still one puts on what is lying there; touching the one that plays lifts the needle. */
class Deck {
  constructor(index, booth, hub, record, labels) {
    Object.assign(this, { index, booth, colliders: [], ray: new THREE.Raycaster(), hit: new THREE.Vector3(), speed: 0, turn: 0, shown: -1 });
    this.where = new THREE.Box3().setFromCenterAndSize(hub.clone().setY(hub.y + 0.03), new THREE.Vector3(0.52, 0.22, 0.44));
    this.record = hangFrom(record, hub);
    this.label = new THREE.Mesh(new THREE.CircleGeometry(0.050, 56).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
      uniforms: { ...party, uLabels: { value: labels }, uWhich: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `varying vec2 vUv; uniform sampler2D uLabels; uniform float uWhich; ${PARTY} void main() { gl_FragColor = vec4(texture2D(uLabels, vec2((vUv.x + uWhich) / 3.0, 1.0 - vUv.y)).rgb * (0.30 + 0.10 * uPar + 0.06 * uPink), 1.0); }`,
    }));
    this.label.position.copy(hub).setY(hub.y + 0.0042);
  }

  aimed(camera) {
    this.ray.setFromCamera({ x: 0, y: 0 }, camera);
    return this.ray.ray.intersectBox(this.where, this.hit) && this.hit.distanceTo(camera.position) < REACH ? this : null;
  }

  use() { this.booth.touch(this.index); }

  block() {}

  close() {}

  spin(delta, wanted, record) {
    this.speed += (wanted * GROOVE - this.speed) * (1 - Math.exp(-delta * (wanted ? 3.5 : 1.8)));
    this.turn -= this.speed * delta;
    this.record.rotation.y = this.label.rotation.y = this.turn;
    if (this.shown !== record && (this.shown < 0 || this.speed < 0.25)) this.shown = record;
    this.label.material.uniforms.uWhich.value = this.shown;
  }
}

/** Two decks and three records: whichever is not being played is waiting on the other side. */
class Booth {
  constructor(sounds, onNeedle) {
    Object.assign(this, { sounds, onNeedle, decks: [], lying: [0, 1], playing: 0, since: 0 });
    sounds.deck.put(RECORDS[0]);
  }

  touch(index) {
    if (this.playing === index) {
      this.playing = -1;
      this.sounds.deck.put(null);
    } else {
      if (this.playing >= 0) this.lying[this.playing] = (this.lying[index] + 1) % RECORDS.length;
      this.playing = index;
      this.sounds.deck.put(RECORDS[this.lying[index]]);
    }
    this.since = this.now;
    this.onNeedle();
  }

  get record() { return this.playing < 0 ? null : RECORDS[this.lying[this.playing]]; }

  /** Where in its bars the music is. Without sound the record still turns, and the lights follow that. */
  beat(time) {
    this.now = time;
    const { record } = this;
    if (!record) return time * 0.9;
    return ((this.sounds.deck.groove(record) ?? (time - this.since) % seconds(record)) * record.bpm) / 60;
  }
}

const mixed = (into, moods, pick) => {
  into.set(0, 0, 0);
  for (const [name, share] of moods) into.addScaledVector(pick(MOODS[name]), share);
  return into;
};

/** A suite where it is always a quarter to four in the morning in 1977. */
export class Disco {
  constructor({ suite, files, sounds }) {
    const { facts } = files, rooted = (name) => suite.getObjectByName(name), spot = (p) => new THREE.Vector3(...p);
    Object.assign(this, { sounds, facts, group: new THREE.Group(), last: null, shares: { gold: 1, heat: 0, slow: 0, still: 0 }, bands: new Float32Array(BANDS), kick: 0, push: 0 });
    sounds.deck.collect(files.tapes);
    party.uBallAt.value.copy(spot(facts.ball));
    facts.pins.forEach((pin, k) => party.uPins.value[k].copy(spot(pin)));
    this.floor_ = new DanceFloor(facts.floor);
    this.glows = {};
    const dressed = new Set();
    for (const mesh of meshesOf(suite)) {
      const { material } = mesh, { name } = material;
      const special = (dress) => dressed.has(material) || (dressed.add(material), dress(material));
      if (name.startsWith('dancetile')) special((tile) => this.floor_.dress(tile));
      else if (name.startsWith('liquor')) special(spirits);
      else if (name.endsWith('sequin')) special(sequins);
      else if (/^(neonpink|bedglow|neonring|shelfglow|mushroom|chasebulb|parglow|meter)/.test(name)) (this.glows[name] ??= new Set()).add(material);
      else if (name === 'papercone') material.color.setRGB(0.20, 0.17, 0.15);
      else if (name === 'wallmirror') mesh.visible = false;
      else if (name === 'lavaglow') mesh.visible = false;
    }
    this.booth = new Booth(sounds, () => sounds.needle());
    files.labels.colorSpace = THREE.SRGBColorSpace;
    this.booth.decks = facts.decks.map((hub, k) => new Deck(k, this.booth, spot(hub), rooted(`record_${k}`), files.labels));
    this.partitions = this.booth.decks;
    this.cones = [0, 1, 2, 3, 4, 5].map((k) => {
      const cone = rooted(`cone_${k}`), pivot = hangFrom(cone, new THREE.Box3().setFromObject(cone).getCenter(new THREE.Vector3()));
      return { pivot, home: pivot.position.z, deep: k % 3 === 2 ? 0.002 : 0.014 };
    });
    this.city = new NightCity();
    this.ball = ball(party.uBallAt.value, facts.radius);
    this.beams = beams(party.uPins.value, party.uBallAt.value, facts.radius);
    this.glass = lookingGlass(facts.room, this.city);
    const { from, tile, count } = facts.floor, { at: bed, radius, high } = facts.dais, far = (u, v) => Math.hypot(u - bed[0], v - bed[1]), edge = tile * count;
    const lies = (u, v) => {
      if (u > from[0] - 0.06 && u < from[0] + edge + 0.06 && v > from[1] - 0.06 && v < from[1] + edge + 0.06) return null;
      if (facts.feet.some(([a, b, r]) => Math.hypot(u - a, v - b) < r)) return null;
      if (far(u, v) < radius) return far(u, v) < 1.04 ? null : high;
      return u < facts.room[0] + 0.03 || v > facts.room[3] - 0.06 || v < facts.room[2] + 0.02 ? null : 0;
    };
    this.lamps = [...facts.lava.map((p, k) => lavaLamp(spot(p), k)), fibreLamp(spot(facts.fibre).setY(facts.fibre[1] + 0.16))];
    this.group.add(this.city.group, this.ball, this.beams, this.glass, shag(files, lies), ...this.lamps, ...this.booth.decks.map((deck) => deck.label));
  }

  floor(x, z) {
    const [u, v] = place(x, z), { dais, floor } = this.facts, off = Math.hypot(u - dais.at[0], v - dais.at[1]) - dais.radius;
    if (off < 0.12) return dais.high * THREE.MathUtils.smoothstep(-off, -0.12, 0.02);
    return this.floor_.cell(u, v) >= 0 ? floor.step : 0;
  }

  underfoot(x, z) {
    return this.floor_.cell(...place(x, z)) >= 0 ? 'glass' : 'carpet';
  }

  glow(name, colour, level) {
    for (const [key, materials] of Object.entries(this.glows)) if (key.startsWith(name)) for (const material of materials) material.emissive.setRGB(colour.x, colour.y, colour.z), (material.emissiveIntensity = level);
  }

  update(time, eye) {
    const delta = this.last === null ? 0.05 : clamp(time - this.last, 0, 0.05), { booth, shares, sounds, bands } = this;
    this.last = time;
    const beat = booth.beat(time), record = booth.record, chosen = record?.name ?? 'still', ease = 1 - Math.exp(-delta * 2.6);
    for (const name of Object.keys(shares)) shares[name] += ((name === chosen ? 1 : 0) - shares[name]) * ease;
    const moods = Object.entries(shares), blend = (key) => moods.reduce((sum, [name, share]) => sum + share * MOODS[name][key], 0);
    const hit = !record ? 0 : record.name === 'slow' ? 0.35 * Math.exp(-3 * ((beat % 2) / 2) * 2) : Math.exp(-4.5 * (beat % 1));
    this.kick = hit;
    if (!sounds.deck.listen(bands)) for (let k = 0; k < BANDS; k++) bands[k] = !record ? 0.04 : (0.75 - 0.05 * k) * (0.35 + 0.65 * Math.exp(-(2 + 0.6 * k) * ((beat * (k < 3 ? 1 : k < 6 ? 2 : 4) + 0.13 * k) % 1))) * (0.7 + 0.3 * dice(k, Math.floor(beat * 2), 3));
    for (let k = 0; k < BANDS; k++) town.uBands.value[k] += (bands[k] - town.uBands.value[k]) * (1 - Math.exp(-delta * (bands[k] > town.uBands.value[k] ? 30 : 7)));
    town.uGlee.value = lerp(town.uGlee.value, record ? (record.name === 'slow' ? 0.6 : 1) : 0, ease);
    party.uPartyTime.value = time;
    party.uKick.value = hit, party.uBeat.value = beat;
    party.uSpin.value = (party.uSpin.value + delta * blend('rush')) % (Math.PI * 2);

    const mood = { floor: blend('floor') };
    this.floor_.play(moods, mood, beat, delta, place(eye.x, eye.z), party.uZones.value);
    for (const zone of party.uZones.value) zone.multiplyScalar(GAIN.floor);
    party.uPinColours.value.forEach((pin, k) => mixed(pin, moods, ({ pins }) => pins[k]).multiplyScalar(GAIN.flecks * (0.92 + 0.16 * hit)));
    const neon = mixed(rgb(), moods, (m) => m.neon), ring = mixed(rgb(), moods, (m) => m.ring), bed = mixed(rgb(), moods, (m) => m.bed), par = mixed(rgb(), moods, (m) => m.par), warm = blend('warm'), hum = 0.96 + 0.04 * Math.sin(time * 43) * Math.sin(time * 7.1), chase = blend('chase');
    const swell = 0.62 + 0.55 * hit, step = Math.floor(beat * 2);
    party.uWarm.value.set(1, 0.52, 0.20).multiplyScalar(GAIN.warm * warm);
    party.uPink.value.copy(bed).lerp(neon, 0.4).multiplyScalar(GAIN.pink * hum);
    party.uBlue.value.copy(ring).multiplyScalar(GAIN.blue * swell);
    party.uPar.value.copy(par).multiplyScalar(GAIN.par * warm);
    party.uCity.value.set(0.42, 0.34, 0.85).multiplyScalar(GAIN.city * (0.85 + 0.3 * town.uGlee.value * town.uBands.value[0]));
    this.glow('neonpink', neon, 3.4 * hum), this.glow('bedglow', bed, 3.0), this.glow('neonring', ring, 1.25 * swell);
    this.glow('shelfglow', rgb(1, 0.50, 0.17), 1.5 * warm), this.glow('mushroom', rgb(1, 0.30, 0.06), 1.35 * warm), this.glow('parglow', par, 2.4 * warm);
    for (let k = 0; k < 3; k++) this.glow(`chasebulb_${k}`, rgb(1, 0.60, 0.24), lerp(1.1, (step + k) % 3 ? 0.22 : 3.6, clamp(chase, 0, 1)));
    for (let k = 0; k < 2; k++) this.glow(`meter_${k}`, rgb(0.12, 1, 0.22), 0.1 + 2.4 * town.uBands.value[1 + k]);

    this.push += (hit - this.push) * (1 - Math.exp(-delta * 40));
    for (const { pivot, home, deep } of this.cones) pivot.position.z = home - deep * this.push * (record ? 1 : 0);
    booth.decks.forEach((deck, k) => deck.spin(delta, booth.playing === k ? 1 : 0, booth.lying[k]));
    this.city.update(time);
  }

  paint(renderer, scene, camera) {
    camera.layers.enable(PILE);
    this.city.paint(renderer, scene, camera);
  }

  /** What the ball sees from where it hangs. */
  photograph(renderer, scene) {
    const target = new THREE.WebGLCubeRenderTarget(512, { type: THREE.HalfFloatType }), eye = new THREE.CubeCamera(0.05, 3000, target);
    eye.position.copy(this.ball.position);
    this.ball.visible = this.beams.visible = false;
    eye.update(renderer, scene);
    this.ball.visible = this.beams.visible = true;
    this.ball.material.uniforms.uCube.value = target.texture;
  }
}

/** How strongly each kind of lamp lights the room. */
const GAIN = { floor: 1.0, flecks: 5.5, warm: 3.0, pink: 0.7, blue: 0.36, par: 3.2, city: 0.25 };
