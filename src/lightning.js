import * as THREE from 'three';
import { storm } from './gale.js';

const MOST = 900;
const { clamp, lerp } = THREE.MathUtils;
const between = (a, b) => a + (b - a) * Math.random();

/** A crooked line from one point to another, by nudging the middle of every stretch sideways. */
function crooked([x0, y0], [x1, y1], splits, wander) {
  let line = [[x0, y0], [x1, y1]];
  for (let k = 0; k < splits; k++) {
    line = line.flatMap((p, i) => {
      if (!i) return [p];
      const q = line[i - 1], dx = p[0] - q[0], dy = p[1] - q[1], nudge = (Math.random() + Math.random() - 1) * wander, slip = between(0.38, 0.62);
      return [[q[0] + dx * slip - dy * nudge, q[1] + dy * slip + dx * nudge], p];
    });
  }
  return line;
}

/** A whole flash as stretches of channel, across and up in the sky: [from, to, how far down it is, how strong]. */
function forked(start, end, spread) {
  const stretches = [];
  const grow = (from, to, splits, strength, begins, lasts) => {
    const line = crooked(from, to, splits, 0.42);
    line.slice(1).forEach((p, i) => stretches.push([line[i], p, begins + lasts * i / line.length, strength * (strength > 0.9 ? 1 : 1 - 0.75 * i / line.length)]));
    if (strength < 0.15) return;
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]), limbs = strength > 0.9 ? Math.round(between(5, 11)) : Math.round(between(0, 3));
    for (let k = 0; k < limbs; k++) {
      const i = Math.floor(line.length * between(0.08, 0.86)), root = line[i], on = line[Math.min(i + 3, line.length - 1)], heading = Math.atan2(on[1] - root[1], on[0] - root[0]) * 0.4 + Math.atan2(to[1] - from[1], to[0] - from[0]) * 0.6;
      const turn = heading + (Math.random() < 0.5 ? -1 : 1) * between(0.3, 0.95), reach = long * between(0.12, 0.42) * (1 - 0.5 * i / line.length) * spread;
      grow(root, [root[0] + Math.cos(turn) * reach, root[1] + Math.sin(turn) * reach], Math.max(splits - 2, 3), strength * between(0.28, 0.5), begins + lasts * i / line.length, lasts * 0.4);
    }
  };
  grow(start, end, 7, 1, 0, 1);
  return stretches.slice(0, MOST);
}

/** Lightning over the sea: its channel in the sky, the light it throws, and when its thunder arrives. */
export class Lightning {
  constructor() {
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)).setIndex([0, 1, 2, 0, 2, 3]);
    for (const name of ['aFrom', 'aTo']) geometry.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(MOST * 4), 4));
    geometry.instanceCount = 0;
    this.uniforms = { uLight: { value: 0 }, uLimbs: { value: 0 }, uGrown: { value: 0 }, uWide: { value: 0.001 }, uBase: { value: 0.3 } };
    this.mesh = Object.assign(new THREE.Mesh(geometry, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: this.uniforms,
      blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
      vertexShader: /* glsl */ `
        attribute vec4 aFrom, aTo; uniform float uWide, uLight, uLimbs, uGrown; varying vec2 vPoint; varying float vShine, vWide, vHigh; flat varying vec2 vA, vB;
        void main() {
          vec3 a = mat3(viewMatrix) * vec3(cos(aFrom.x), aFrom.y, sin(aFrom.x)), b = mat3(viewMatrix) * vec3(cos(aTo.x), aTo.y, sin(aTo.x));
          vShine = aFrom.w * (aFrom.w > 0.9 ? uLight : uLimbs) * step(aFrom.z, uGrown); vWide = uWide * (0.45 + 0.55 * aFrom.w); vHigh = mix(aFrom.y, aTo.y, 0.5);
          if (a.z > -0.08 || b.z > -0.08 || vShine < 0.004) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
          vA = a.xy / -a.z; vB = b.xy / -b.z; vec2 way = normalize(vB - vA + 1e-7), side = vec2(-way.y, way.x); float glow = vWide * 11.0;
          vPoint = (position.x < 0.0 ? vA - way * glow : vB + way * glow) + side * position.y * glow;
          gl_Position = vec4(vPoint.x * projectionMatrix[0][0], vPoint.y * projectionMatrix[1][1], 1.0, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        uniform float uBase; varying vec2 vPoint; varying float vShine, vWide, vHigh; flat varying vec2 vA, vB;
        void main() {
          vec2 along = vB - vA; float off = distance(vPoint, vA + along * clamp(dot(vPoint - vA, along) / max(dot(along, along), 1e-12), 0.0, 1.0)) / vWide;
          float core = exp(-off * off * 0.9), halo = 0.05 * exp(-off * 0.55) * smoothstep(11.0, 6.0, off);
          float seen = smoothstep(uBase, uBase * 0.72, vHigh) * mix(0.45, 1.0, smoothstep(0.0, 0.10, vHigh));
          gl_FragColor = vec4((vec3(0.86, 0.90, 1.0) * core * 15.0 + vec3(0.42, 0.50, 1.0) * halo * 7.0) * vShine * seen, 0.0);
        }`,
    })), { frustumCulled: false, renderOrder: -9 });
    Object.assign(this, { at: -99, next: 0, strokes: [[0, 1]], power: 1, claps: [] });
  }

  /** `far` in metres; `turn` is which way, seen from the tower. */
  strike(time, far = Math.random() < 0.6 ? between(3200, 7500) : between(1100, 2600), turn = Math.PI + (Math.random() + Math.random() - 1) * 1.7) {
    const near = clamp(1 - (far - 1000) / 5000, 0.05, 1), base = 900 / far, crawls = Math.random() < 0.22, lean = between(-0.35, 0.35) * base;
    const stretches = crawls ? forked([turn - base * between(0.8, 1.6), base * between(0.6, 0.85)], [turn + base * between(0.8, 1.6), base * between(0.35, 0.8)], 0.7) : forked([turn, base], [turn + lean, -0.01], 1);
    const { geometry } = this.mesh, { aFrom, aTo } = geometry.attributes;
    stretches.forEach(([a, b, order, strength], k) => { aFrom.setXYZW(k, ...a, order, strength); aTo.setXYZW(k, ...b, order, strength); });
    aFrom.needsUpdate = aTo.needsUpdate = true;
    geometry.instanceCount = stretches.length;
    let beat = 0;
    this.strokes = [[0, 1], ...Array.from({ length: Math.floor(between(1, 5)) }, () => [beat += between(0.05, 0.15), between(0.45, 1)])];
    Object.assign(this, { at: time, near, power: lerp(0.12, 0.85, near ** 1.3), next: time + between(2.5, 9) });
    Object.assign(this.uniforms.uWide, { value: lerp(0.0009, 0.0021, near) });
    this.uniforms.uBase.value = crawls ? base * 1.4 : base;
    storm.uBolt.value.set(Math.cos(turn), base * 0.8, Math.sin(turn)).normalize();
    this.claps.push({ due: time + far / 340, near });
  }

  /** Lights the storm, and gives back how near any thunder is that is due now. */
  update(time) {
    if (time > this.next) this.strike(time);
    const since = time - this.at, last = this.strokes.at(-1)[0];
    const light = since < 0 ? 0 : this.strokes.reduce((sum, [beat, strength]) => sum + (since > beat ? strength * Math.exp(-(since - beat) * 17) : 0), 0) + (since > 0 ? 0.3 * Math.exp(-Math.max(since - last, 0) * 5.5) : 0);
    this.uniforms.uLight.value = Math.min(light, 1.2);
    this.uniforms.uLimbs.value = since < 0 ? 0 : Math.exp(-since * 7);
    this.uniforms.uGrown.value = since / 0.045;
    this.mesh.visible = light > 0.004;
    storm.uFlash.value = light * this.power;
    storm.uGlow.value = light * lerp(0.55, 1, this.near ?? 0);
    const clap = this.claps.find(({ due }) => time > due);
    this.claps = this.claps.filter((other) => other !== clap);
    return clap?.near ?? null;
  }
}
