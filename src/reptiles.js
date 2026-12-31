import * as THREE from 'three';
import { meshesOf, plainGeometry } from './geometry.js';

const JOINTS = 16, SPEED = 0.075, REST = 6, EACH = 2;
const { smoothstep } = THREE.MathUtils;
const BACKBONE = /* glsl */ `
attribute vec3 aAlong; uniform vec3 uSpine[${JOINTS}], uUps[${JOINTS}]; uniform float uRaised[${JOINTS}]; uniform float uLong, uStride; varying float vRaised;
void backbone(out vec3 spot, out vec3 ahead, out vec3 left, out vec3 up) {
  float k = clamp(aAlong.x / uLong, 0.0, 1.0) * ${(JOINTS - 1).toFixed(1)}; int i = min(int(k), ${JOINTS - 2});
  float f = k - float(i); int before = max(i - 1, 0), after = min(i + 2, ${JOINTS - 1});
  ahead = normalize(mix(uSpine[i + 1] - uSpine[before], uSpine[after] - uSpine[i], f));
  up = mix(uUps[i], uUps[i + 1], f); up = normalize(up - ahead * dot(up, ahead)); left = cross(up, ahead);
  vRaised = mix(uRaised[i], uRaised[i + 1], f);
  spot = mix(uSpine[i], uSpine[i + 1], f) + ahead * (aAlong.x - clamp(aAlong.x, 0.0, uLong));
  float body = aAlong.x / uLong, out_ = abs(aAlong.y) / uLong, limb = smoothstep(0.09, 0.26, out_) * vRaised;
  float phase = uStride + (aAlong.y > 0.0 ? 0.0 : 3.1416) + (body > 0.55 ? 3.1416 : 0.0);
  spot += ahead * limb * sin(phase) * 0.075 * uLong + left * (aAlong.y + vRaised * 0.022 * uLong * sin(uStride - body * 6.3)) + up * limb * max(cos(phase), 0.0) * 0.035 * uLong;
}`;

/** Where each corner of a lizard lies: how far along its backbone, how far to the left and how high. */
function measured(mesh, spine, scale) {
  const geometry = plainGeometry(mesh).clone(), { position, normal } = geometry.attributes, points = spine.map(([x, y]) => new THREE.Vector2(x, y)), starts = [0];
  for (let k = 1; k < points.length; k++) starts.push(starts[k - 1] + points[k].distanceTo(points[k - 1]));
  const along = new Float32Array(position.count * 3), leaning = new Float32Array(position.count * 3), p = new THREE.Vector2(), way = new THREE.Vector2(), gap = new THREE.Vector2();
  for (let v = 0; v < position.count; v++) {
    p.set(position.getX(v), -position.getZ(v));
    let best = Infinity;
    for (let k = 0; k < points.length - 1; k++) {
      way.subVectors(points[k + 1], points[k]);
      const long = way.length();
      way.divideScalar(long);
      gap.subVectors(p, points[k]);
      const on = gap.dot(way), held = THREE.MathUtils.clamp(on, k === 0 ? -1 : 0, k === points.length - 2 ? 1 : long), side = way.x * gap.y - way.y * gap.x, off = Math.hypot(on - held, side);
      if (off >= best) continue;
      best = off;
      along.set([(starts[k] + held) * scale, side * scale, position.getY(v) * scale], v * 3);
      const nx = normal.getX(v), ny = -normal.getZ(v);
      leaning.set([nx * way.x + ny * way.y, way.x * ny - way.y * nx, normal.getY(v)], v * 3);
    }
  }
  geometry.setAttribute('aAlong', new THREE.BufferAttribute(along, 3)).setAttribute('aLean', new THREE.BufferAttribute(leaning, 3));
  return { geometry, long: starts.at(-1) * scale };
}

/** Lizards that get up out of a drawing, climb over what lies on the desk and lie down in it again. */
export class Reptiles {
  constructor({ lizards, plan, crawl, interior }) {
    this.group = new THREE.Group();
    this.crawlers = [];
    const over = crawl.map((p) => new THREE.Vector3(...p));
    lizards.forEach((lizard, k) => {
      const [mesh] = meshesOf(lizard), { geometry, long } = measured(mesh, plan.spine, plan.scale), home = plan.homes[k].map((p) => new THREE.Vector3(...p));
      const lift = home.map((p) => p.clone().setY(p.y + 0.0004));
      const path = new THREE.CatmullRomCurve3([...lift, ...over], true, 'centripetal');
      path.arcLengthDivisions = 900;
      const round = path.getLength(), still = { at: long };
      const flat = (colour, alpha, wider, high) => new THREE.ShaderMaterial({
        transparent: alpha < 1, depthWrite: false, side: THREE.DoubleSide, uniforms: this.bones(long),
        vertexShader: `${BACKBONE}\nvoid main() { vec3 spot, ahead, left, up; backbone(spot, ahead, left, up); spot += left * aAlong.y * ${wider.toFixed(2)} + up * ${high}; gl_Position = projectionMatrix * viewMatrix * vec4(spot, 1.0); }`,
        fragmentShader: `varying float vRaised; void main() { gl_FragColor = vec4(${colour}, ${alpha < 1 ? `${alpha} * vRaised` : '1.0'}); }`,
      });
      const gap = new THREE.Mesh(geometry, flat('vec3(0.52, 0.49, 0.43)', 1, 0, '0.0001'));
      gap.renderOrder = 1;
      this.lie(gap.material.uniforms, path, round, still, long);
      gap.frustumCulled = false;
      this.group.add(gap);
      for (let n = 0; n < EACH; n++) {
        const uniforms = this.bones(long), skin = mesh.material.clone();
        skin.onBeforeCompile = (shader) => {
          Object.assign(shader.uniforms, uniforms);
          shader.vertexShader = shader.vertexShader
            .replace('#include <common>', `#include <common>\nattribute vec3 aLean;\n${BACKBONE}`)
            .replace('#include <beginnormal_vertex>', 'vec3 spot, ahead, left_, up_; backbone(spot, ahead, left_, up_);\nvec3 lean = normalize(vec3(aLean.xy * mix(0.05, 1.0, vRaised), aLean.z)); vec3 objectNormal = ahead * lean.x + left_ * lean.y + up_ * lean.z;')
            .replace('#include <begin_vertex>', 'vec3 transformed = spot + up_ * (aAlong.z * mix(0.02, 1.0, vRaised) + 0.0006);');
          shader.fragmentShader = shader.fragmentShader
            .replace('#include <common>', '#include <common>\nvarying float vRaised;')
            .replace('#include <map_fragment>', '#include <map_fragment>\nfloat drawn = dot(diffuseColor.rgb, vec3(0.3, 0.55, 0.15));\ndiffuseColor.rgb = mix(vec3(0.80, 0.77, 0.69) * mix(0.42, 1.0, smoothstep(0.02, 0.55, drawn)), diffuseColor.rgb, smoothstep(0.05, 0.9, vRaised));');
        };
        skin.customProgramCacheKey = () => 'reptile';
        interior.probeMaterials.add(skin);
        const body = new THREE.Mesh(geometry, skin), shade = new THREE.Mesh(geometry, flat('vec3(0.02)', 0.34, 0.22, '0.0008'));
        shade.renderOrder = 2;
        body.frustumCulled = shade.frustumCulled = false;
        shade.material.uniforms = uniforms;
        this.group.add(body, shade);
        this.crawlers.push({ uniforms, path, round, long, share: (k + 3 * n) / (3 * EACH) });
      }
      lizard.removeFromParent();
    });
  }

  bones(long) {
    const many = () => Array.from({ length: JOINTS }, () => new THREE.Vector3());
    return { uSpine: { value: many() }, uUps: { value: many() }, uRaised: { value: new Array(JOINTS).fill(0) }, uLong: { value: long }, uStride: { value: 0 } };
  }

  /** Lays a backbone along the path with the nose `at` metres from where the tail lies in the drawing. */
  lie({ uSpine, uUps, uRaised, uStride }, path, round, { at }, long) {
    for (let j = 0; j < JOINTS; j++) {
      const s = at - long + (long * j) / (JOINTS - 1), u = (((s % round) + round) % round) / round;
      path.getPointAt(u, uSpine.value[j]);
      path.getTangentAt(u, _way);
      uUps.value[j].set(0, 1, 0).addScaledVector(_way, -_way.y).normalize();
      const beyond = u * round;
      uRaised.value[j] = smoothstep(beyond, long * 1.02, long * 1.7) * (1 - smoothstep(beyond, round - long * 0.6, round - 0.001));
    }
    uStride.value = (at / (long * 0.42)) * 2 * Math.PI;
  }

  update(time) {
    for (const { uniforms, path, round, long, share } of this.crawlers) {
      const cycle = round / SPEED + REST, clock = (time + share * cycle) % cycle, walk = Math.max(0, clock - REST), ease = Math.min(walk, 1.5), left = round / SPEED - walk, slow = Math.min(left, 1.5);
      const gone = (walk - 0.75 * smoothstep(ease, 0, 1.5) + 0.75 * (1 - smoothstep(slow, 0, 1.5))) * SPEED;
      this.lie(uniforms, path, round, { at: long + Math.min(Math.max(gone, 0), round) }, long);
    }
  }
}
const _way = new THREE.Vector3();
