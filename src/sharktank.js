import * as THREE from 'three';
import { at } from './discolight.js';
import { plainGeometry, meshesOf } from './geometry.js';
import { CAUSTICS, NOISE } from './glsl.js';

/** The water goes on well past the pane, under the rock beside the suite. */
const POOL = { u: [3.36, 8.9], v: [6.1, 13.2], z: [-1.1, 3.9] }, LENGTH = 2.9;
/** The pane between the water and the suite, frame and all. */
const PANE = { u: [3.54, 8.06], z: [0.49, 2.91] };
const tank = { uTankTime: { value: 0 } };

const DEEP = /* glsl */ `
uniform float uTankTime;
${CAUSTICS}
vec3 submerged(vec3 colour, vec3 spot) {
  vec3 way = spot - cameraPosition; float far = length(way), enter = ${at(0, 6.1, 0).z.toFixed(2)};
  float wet = abs(way.z) < 1e-3 ? far : far * clamp((min(cameraPosition.z, enter) - spot.z) / max(cameraPosition.z - spot.z, 1e-3), 0.0, 1.0);
  if (cameraPosition.z < enter) wet = max(length(way.xz) - 0.3, 0.0);
  vec3 kept = exp(-wet * vec3(0.42, 0.13, 0.10));
  float up = smoothstep(${POOL.z[0].toFixed(1)}, ${POOL.z[1].toFixed(1)}, spot.y);
  return colour * kept + mix(vec3(0.004, 0.030, 0.042), vec3(0.020, 0.15, 0.185), up) * (1.0 - exp(-wet * 0.17));
}`;

function basin() {
  const { u, v, z } = POOL, low = at(u[0], v[1], z[0]), high = at(u[1], v[0], z[1]);
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(high.x - low.x, high.y - low.y, high.z - low.z, 1, 1, 1), new THREE.ShaderMaterial({
    side: THREE.BackSide, uniforms: tank,
    vertexShader: 'varying vec3 vWorld, vFacing; void main() { vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; vFacing = -normal; gl_Position = projectionMatrix * viewMatrix * world; }',
    fragmentShader: `varying vec3 vWorld, vFacing; ${NOISE} ${DEEP}
      void main() {
        vec2 pane = step(vec2(${at(PANE.u[0], 0, 0).x.toFixed(2)}, ${PANE.z[0].toFixed(2)}), vWorld.xy) * step(vWorld.xy, vec2(${at(PANE.u[1], 0, 0).x.toFixed(2)}, ${PANE.z[1].toFixed(2)}));
        if ((vFacing.z < -0.5 && pane.x * pane.y > 0.5) || (vFacing.x > 0.5 && cameraPosition.x < ${at(3.3, 0, 0).x.toFixed(2)})) discard;
        float rough = fbm(vWorld * 1.7, 5), fine = fbm(vWorld * 7.0, 3);
        vec3 stone = vFacing.y > 0.5 ? vec3(0.42, 0.37, 0.29) * (0.7 + 0.5 * fine) : vec3(0.10, 0.12, 0.12) * (0.3 + 1.5 * rough) * (0.6 + 0.7 * fine);
        float light = vFacing.y < -0.5 ? 6.0 : 0.55 + 0.9 * smoothstep(${z[0].toFixed(1)}, ${z[1].toFixed(1)}, vWorld.y);
        float web = caustics((vFacing.y > 0.5 ? vWorld.xz : vWorld.xy + vWorld.zz) * 1.1, uTankTime * 0.8);
        gl_FragColor = vec4(submerged(stone * light * (0.55 + 1.5 * web) * vec3(0.75, 1.5, 1.6), vWorld), 1.0);
      }`,
  }));
  mesh.position.copy(low.add(high).multiplyScalar(0.5));
  return mesh;
}

/** Leaning curtains of light from the lamps over the water. */
function shafts() {
  const group = new THREE.Group(), { u, v, z } = POOL;
  for (let k = 0; k < 6; k++) {
    const sheet = new THREE.Mesh(new THREE.PlaneGeometry(u[1] - u[0], z[1] - z[0]), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: tank,
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `varying vec2 vUv; uniform float uTankTime; ${NOISE} void main() { float x = vUv.x * 9.0 + (1.0 - vUv.y) * 1.3; float ray = smoothstep(0.50, 0.80, noise3(vec3(x, uTankTime * 0.22, ${(k * 3.7).toFixed(1)}))); gl_FragColor = vec4(vec3(0.05, 0.22, 0.25) * ray * vUv.y * vUv.y * smoothstep(0.0, 0.18, vUv.x) * smoothstep(1.0, 0.82, vUv.x) * 0.42, 1.0); }`,
    }));
    sheet.position.copy(at((u[0] + u[1]) / 2, v[0] + 0.7 + k * 1.05, (z[0] + z[1]) / 2));
    group.add(sheet);
  }
  return group;
}

/** The water that lies between the den and the suite. From the suite its back is turned, so it is not there. */
function veil() {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(PANE.u[1] - PANE.u[0], PANE.z[1] - PANE.z[0]).rotateY(Math.PI), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: tank,
    vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
    fragmentShader: `varying vec3 vWorld; ${DEEP} void main() { gl_FragColor = vec4(submerged(vec3(0.0), vWorld), 1.0 - submerged(vec3(1.0), vWorld).g + submerged(vec3(0.0), vWorld).g); }`,
  }));
  mesh.position.copy(at((PANE.u[0] + PANE.u[1]) / 2, POOL.v[0], (PANE.z[0] + PANE.z[1]) / 2));
  mesh.renderOrder = 6;
  return mesh;
}

function hide(map) {
  return new THREE.ShaderMaterial({
    defines: map ? { SKIN: '' } : {}, uniforms: { ...tank, uMap: { value: map }, uBeat: { value: 0 } },
    vertexShader: `varying vec3 vWorld, vFacing; varying vec2 vUv; uniform float uBeat;
      void main() {
        vUv = uv; vec3 p = position, n = normal;
        float s = clamp(0.5 - p.z / ${LENGTH.toFixed(2)}, 0.0, 1.0), bend = ${LENGTH.toFixed(2)} * (0.012 + 0.060 * s * s), wave = 5.2 * s - uBeat;
        p.x += bend * sin(wave), n.z += n.x * cos(wave) * 5.2 * bend / ${LENGTH.toFixed(2)};
        vec4 world = modelMatrix * vec4(p, 1.0); vWorld = world.xyz; vFacing = mat3(modelMatrix) * n; gl_Position = projectionMatrix * viewMatrix * world;
      }`,
    fragmentShader: `varying vec3 vWorld, vFacing; varying vec2 vUv; uniform sampler2D uMap; ${DEEP}
      void main() {
        vec3 skin = vec3(0.012, 0.014, 0.018), n = normalize(vFacing);
        #ifdef SKIN
          skin = texture2D(uMap, vUv).rgb;
        #endif
        float web = caustics(vWorld.xz * 1.6 + vWorld.y * 0.3, uTankTime * 0.8) * max(n.y, 0.0);
        vec3 light = vec3(0.55, 1.15, 1.25) * (0.30 + 0.75 * max(n.y, 0.0) + 0.9 * web) + vec3(0.30, 0.42, 0.42) * max(n.z, 0.0) + vec3(0.10, 0.15, 0.15);
        vec3 eye = normalize(cameraPosition - vWorld); float shine = pow(max(dot(reflect(-eye, n), vec3(0.0, 1.0, 0.0)), 0.0), 24.0);
        gl_FragColor = vec4(submerged(skin * light + vec3(0.10, 0.20, 0.22) * shine, vWorld), 1.0);
      }`,
  });
}

/** A great white that has learnt the whole of its room, and now and then looks into yours. */
export class SharkTank {
  constructor(creatures) {
    this.group = new THREE.Group();
    this.shark = new THREE.Group();
    const node = creatures.getObjectByName('great_white'), box = new THREE.Box3().setFromObject(node), middle = box.getCenter(new THREE.Vector3()), grow = LENGTH / (box.max.z - box.min.z);
    this.skins = meshesOf(node).map((mesh) => {
      const geometry = plainGeometry(mesh).clone().translate(-middle.x, -middle.y, -middle.z).scale(grow, grow, grow), skin = new THREE.Mesh(geometry, hide(mesh.material.map));
      skin.frustumCulled = false;
      this.shark.add(skin);
      return skin.material;
    });
    this.route = new THREE.CatmullRomCurve3([[4.7, 9.2, 1.4], [4.8, 7.6, 1.55], [5.8, 6.95, 1.75], [7.0, 7.3, 1.75], [7.6, 8.8, 1.4], [7.4, 10.8, 0.9], [6.2, 11.9, 1.0], [4.9, 11.0, 1.2]].map((p) => at(...p)), true, 'centripetal');
    this.long = this.route.getLength();
    this.group.add(basin(), veil(), shafts(), this.shark);
  }

  update(time) {
    tank.uTankTime.value = time;
    const pace = time * 0.62 + 0.5 * Math.sin(time * 0.21), share = ((pace / this.long) % 1 + 1) % 1, here = this.route.getPointAt(share), ahead = this.route.getPointAt((share + 0.035) % 1);
    this.shark.position.copy(here);
    this.shark.lookAt(ahead);
    const before = this.route.getTangentAt(share), after = this.route.getTangentAt((share + 0.06) % 1);
    this.shark.rotateZ(THREE.MathUtils.clamp((before.x * after.z - before.z * after.x) * -0.6, -0.3, 0.3));
    for (const skin of this.skins) skin.uniforms.uBeat.value = pace * 5.4;
  }
}
