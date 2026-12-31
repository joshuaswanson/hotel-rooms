import * as THREE from 'three';
import { at } from './discolight.js';
import { meshesOf } from './geometry.js';
import { NOISE } from './glsl.js';

const { clamp } = THREE.MathUtils;
/** What the pictures from pipeline/make_paris.py are of: how far round and up they go in degrees, where they were seen from, and the brightest thing in them. */
const SKY = { around: 110, low: -6 }, CITY = { around: 100, low: -13, high: 7 }, EYE = at(8.6, 0, 1.62), BRIGHTEST = 2.5;
const GROUND = -21, TOWER = { far: 860, tall: 330, frame: 340, foot: 5, wide: 340 * 1133 / 2720 };
const rad = THREE.MathUtils.degToRad;

/** Shared by all there is outside: the time, how much the tower glitters, and where the street lamps are. */
export const evening = { uParisTime: { value: 0 }, uGlitter: { value: 0 }, uPosts: { value: [] } };

/** Far things are drawn behind everything whatever their distance. */
const BEHIND = 'gl_Position.z = gl_Position.w * 0.99999;';

function sky(picture) {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: { uSky: { value: picture }, ...evening },
    vertexShader: `varying vec3 vWay; void main() { vWay = position; gl_Position = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); ${BEHIND} }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWay; uniform sampler2D uSky; uniform float uParisTime;
      float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      void main() {
        vec3 way = normalize(vWay); float turn = degrees(atan(-way.z, way.x)), up = degrees(asin(way.y));
        vec2 uv = vec2(0.5 - turn / ${(2 * SKY.around).toFixed(1)}, (up - ${SKY.low.toFixed(1)}) / ${(90 - SKY.low).toFixed(1)});
        vec3 colour = textureLod(uSky, clamp(uv, 0.001, 0.999), 0.0).rgb * ${BRIGHTEST.toFixed(2)};
        vec2 cell = vec2(turn * cos(radians(up)), up) * 2.2, id = floor(cell), off = fract(cell) - 0.2 - 0.6 * vec2(hash(id), hash(id + 7.0));
        float star = step(0.93, hash(id + 3.0)) * smoothstep(0.055, 0.0, length(off)) * smoothstep(24.0, 55.0, up) * (0.7 + 0.3 * sin(uParisTime * 2.6 + 40.0 * hash(id)));
        gl_FragColor = vec4(colour + vec3(0.75, 0.82, 1.0) * star * 0.7, 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -10;
  return mesh;
}

/** Three hundred and thirty metres of lit iron, on whose twenty thousand flashbulbs `uGlitter` throws the switch. */
function tower(picture) {
  const geometry = new THREE.PlaneGeometry(TOWER.wide, TOWER.frame).rotateY(-Math.PI / 2).translate(1.35 + 7.4 + TOWER.far, GROUND - TOWER.foot + TOWER.frame / 2, -2);
  const mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uIron: { value: picture }, ...evening },
    vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); ${BEHIND} }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; uniform sampler2D uIron; uniform float uParisTime, uGlitter;
      float hash(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
      void main() {
        vec4 iron = texture2D(uIron, vUv);
        vec2 metres = vUv * vec2(${TOWER.wide.toFixed(2)}, ${TOWER.frame.toFixed(1)}); vec3 flash = vec3(0.0);
        for (int k = 0; k < 2; k++) {
          vec2 grid = metres / 3.4 + float(k) * 0.5, id = floor(grid), off = fract(grid) - 0.5;
          float own = hash(vec3(id, float(k) + 1.0)), beat = floor(uParisTime * 9.0 + own * 9.0), age = fract(uParisTime * 9.0 + own * 9.0);
          flash += vec3(1.0, 0.95, 0.86) * step(0.88, hash(vec3(id, beat + 31.0 * float(k)))) * exp(-dot(off, off) * 16.0) * (1.0 - age);
        }
        float there = smoothstep(0.05, 0.4, texture2D(uIron, vUv, 2.5).a);
        gl_FragColor = vec4(iron.rgb * ${BRIGHTEST.toFixed(2)} * (0.92 - 0.12 * uGlitter) + flash * 16.0 * uGlitter * there, max(iron.a, min(1.0, flash.r * 2.0) * uGlitter * there));
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -9;
  return mesh;
}

/** The two beams that go round from the top of it. */
function beacon() {
  const geometry = new THREE.BufferGeometry(), points = [];
  for (const side of [0, 1]) for (const [s, t] of [[0, -1], [1, -1], [1, 1], [0, -1], [1, 1], [0, 1]]) points.push(s, t, side);
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
  const mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: evening,
    vertexShader: /* glsl */ `
      varying vec2 vSpot; varying float vFace; uniform float uParisTime;
      void main() {
        vec3 lamp = vec3(${(1.35 + 7.4 + TOWER.far).toFixed(1)}, ${(GROUND + 304).toFixed(1)}, -2.0); float turn = uParisTime * 0.42 + position.z * 3.14159;
        vec3 way = vec3(cos(turn), 0.015, sin(turn)), out_ = lamp + way * position.x * 620.0;
        vec3 across = normalize(cross(way, normalize(cameraPosition - lamp)));
        vSpot = position.xy; vFace = 0.35 + 0.65 * pow(max(dot(way, normalize(cameraPosition - lamp)), 0.0), 3.0);
        gl_Position = projectionMatrix * viewMatrix * vec4(out_ + across * position.y * (1.5 + 15.0 * position.x), 1.0); ${BEHIND}
      }`,
    fragmentShader: 'varying vec2 vSpot; varying float vFace; void main() { float a = 1.0 - vSpot.x; gl_FragColor = vec4(vec3(0.92, 0.95, 1.0) * vFace * 0.30 * a * a * exp(-vSpot.y * vSpot.y * 4.0) * smoothstep(1.0, 0.7, abs(vSpot.y)), 1.0); }',
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -8.5;
  return mesh;
}

/** Roofs to the horizon, on the inside of a drum round whoever is looking. */
function city(picture) {
  const points = [], uvs = [], index = [], across = 96;
  for (let k = 0; k <= across; k++) for (const [t, up] of [[0, CITY.low], [0.35, -6], [0.65, 0], [1, CITY.high]]) {
    const turn = rad(CITY.around * (1 - (2 * k) / across));
    points.push(EYE.x + 170 * Math.cos(turn), EYE.y + 170 * Math.tan(rad(up)), EYE.z - 170 * Math.sin(turn)), uvs.push(k / across, t);
  }
  for (let k = 0; k < across; k++) for (let j = 0; j < 3; j++) { const a = 4 * k + j; index.push(a, a + 1, a + 5, a, a + 5, a + 4); }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3)), geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2)), geometry.setIndex(index);
  const mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uCity: { value: picture }, ...evening },
    vertexShader: `varying vec3 vWorld; void main() { vWorld = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); ${BEHIND} }`,
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; uniform sampler2D uCity; uniform float uParisTime;
      void main() {
        vec3 way = vWorld - vec3(${EYE.toArray().map((n) => n.toFixed(3)).join(', ')});
        vec2 uv = vec2(0.5 - degrees(atan(-way.z, way.x)) / ${(2 * CITY.around).toFixed(1)}, (degrees(atan(way.y, length(way.xz))) - ${CITY.low.toFixed(1)}) / ${(CITY.high - CITY.low).toFixed(1)});
        vec4 roofs = texture2D(uCity, uv);
        float lit = smoothstep(0.12, 0.3, roofs.r - roofs.b * 0.7);
        gl_FragColor = vec4(roofs.rgb * ${BRIGHTEST.toFixed(2)} * (1.0 + lit * (0.6 + 0.25 * sin(uParisTime * 1.9 + floor(uv.x * 3000.0) * 2.4))), roofs.a);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -8;
  return mesh;
}

/** Air between here and the end of the street, and rain still lying on the stones with every lamp drawn out in it. */
export const PUDDLES = {
  uniforms: evening,
  code: /* glsl */ `${NOISE}
    uniform float uParisTime, uGlitter; uniform vec3 uPosts[15];
    vec3 streaks(vec3 spot, vec3 tilt, float wet) {
      vec3 way = normalize(spot - cameraPosition), back = reflect(way, normalize(vec3(tilt.x * 0.35, 1.0, tilt.z * 0.35))); vec3 sum = vec3(0.0);
      for (int k = 0; k < 15; k++) {
        vec3 to = uPosts[k] - spot; float far = length(to); to /= far;
        float side = dot(normalize(to.xz), vec2(-back.z, back.x) / max(length(back.xz), 0.05)), facing = max(dot(to.xz, back.xz), 0.0), rise = to.y - back.y;
        sum += vec3(1.0, 0.60, 0.27) * exp(-side * side * 90.0 - rise * rise * 5.5) * facing * 5.0 / (1.0 + far * far * 0.012);
      }
      return sum * wet;
    }`,
  surface: /* glsl */ `
    #ifdef PUDDLED
      float lying = smoothstep(0.38, 0.60, fbm(vWorld * vec3(0.23, 0.0, 0.23) + 3.0, 4)), film = 0.35 + 0.65 * lying;
      normal = normalize(mix(normal, nonPerturbedNormal, 0.9 * lying));
      roughnessFactor = mix(0.30, 0.09, lying);
      diffuseColor.rgb *= mix(0.60, 0.34, lying);
    #endif`,
  light: 'lampLight = max(lampLight, 0.0) * 1.0; windowLight = max(windowLight, 0.0);',
  apply: /* glsl */ `
    #ifdef PUDDLED
      { vec3 tilt = inverseTransformDirection(normal, viewMatrix), way = normalize(vWorld - cameraPosition); float graze = 0.05 + 0.95 * pow(1.0 - max(dot(-way, tilt), 0.0), 5.0);
        gl_FragColor.rgb += streaks(vWorld, tilt, film) * graze + vec3(0.12, 0.16, 0.32) * graze * film; }
    #endif
    gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(0.105, 0.105, 0.135), 1.0 - exp(-distance(vWorld, cameraPosition) / 720.0));`,
};

/** Smoke from the stoves of people who are already home. */
function smoke(spots) {
  const each = 9, count = spots.length * each, geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)), geometry.setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aFrom', new THREE.InstancedBufferAttribute(Float32Array.from({ length: count * 4 }, (_, n) => (n % 4 === 3 ? (Math.floor(n / 4) % each) / each + Math.floor(n / 4 / each) * 7.3 : spots[Math.floor(n / 4 / each)].getComponent(n % 4))), 4));
  geometry.instanceCount = count;
  const mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: evening,
    vertexShader: /* glsl */ `
      attribute vec4 aFrom; varying vec2 vUv; varying float vAge, vSeed; uniform float uParisTime;
      void main() {
        vUv = position.xy; float run = uParisTime * 0.055 + aFrom.w; vAge = fract(run); vSeed = floor(run) + aFrom.w * 5.0;
        vec3 spot = aFrom.xyz + vec3(vAge * 1.6, vAge * 5.2 - vAge * vAge * 1.4, -vAge * 0.8 - vAge * vAge * 6.0);
        float size = 0.12 + 1.25 * vAge;
        vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cameraPosition - spot));
        gl_Position = projectionMatrix * viewMatrix * vec4(spot + side * position.x * size + vec3(0.0, position.y * size, 0.0), 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying float vAge, vSeed; uniform float uParisTime; ${NOISE}
      void main() { float body = smoothstep(1.0, 0.1, length(vUv) + 0.55 * (fbm(vec3(vUv * 1.7, vSeed + uParisTime * 0.12), 4) - 0.5) * 2.0);
        gl_FragColor = vec4(mix(vec3(0.20, 0.19, 0.24), vec3(0.32, 0.26, 0.27), vUv.y * 0.5 + 0.5), body * 0.20 * smoothstep(0.0, 0.08, vAge) * (1.0 - vAge)); }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 3;
  return mesh;
}

const road = (points) => new THREE.CatmullRomCurve3(points.map(([u, v]) => at(u, v, GROUND)), false, 'centripetal');
/** Along the cross street either way, or round the corner and off towards the tower. */
const ROUTES = [
  road([[17.4, -62], [17.4, -30], [17.4, 0], [17.4, 30], [17.4, 62]]),
  road([[13.9, 62], [13.9, 30], [13.9, 0], [13.9, -30], [13.9, -62]]),
  road([[17.4, -62], [17.4, -30], [17.4, -9], [18.5, -4.4], [21.0, -1.2], [25.5, 0], [60, 0], [150, 0]]),
];
const PAINTS = [[0.62, 0.56, 0.42], [0.42, 0.52, 0.58], [0.50, 0.03, 0.03]];
const BODY = /^(lightBack|lightFront|metal|secureB|windows|Bord|plastic|wheel|Chaises|GRAY|edges)/;

/** The light a car carries before it and leaves behind it on a wet road. */
function gleam(front) {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(front ? 9 : 5, front ? 3.4 : 2.0).rotateX(-Math.PI / 2).translate(front ? 6.0 : -4.0, 0.03, 0), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec2 vUv; void main() { float s = ${front ? 'vUv.x' : '1.0 - vUv.x'}, y = abs(vUv.y - 0.5) * 2.0, off = (y - 0.35) * 3.4, two = exp(-off * off); gl_FragColor = vec4(${front ? 'vec3(1.0, 0.80, 0.42) * 0.42' : 'vec3(1.0, 0.05, 0.03) * 0.22'} * two * smoothstep(0.0, 0.12, s) * pow(max(1.0 - s, 0.0), 1.5) * smoothstep(1.0, 0.7, y), 1.0); }`,
  }));
  mesh.renderOrder = 2;
  return mesh;
}

function lampsOf(spots, colour, size) {
  const points = new THREE.Points(new THREE.BufferGeometry().setFromPoints(spots), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `void main() { vec4 view = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * view; gl_PointSize = clamp(${(size * 900).toFixed(1)} / -view.z, 2.0, 60.0); }`,
    fragmentShader: `void main() { float d = length(gl_PointCoord - 0.5) * 2.0; gl_FragColor = vec4(vec3(${colour.join(', ')}) * (1.6 * smoothstep(0.35, 0.0, d) + 0.35 * pow(max(1.0 - d, 0.0), 2.0)), 1.0); }`,
  }));
  points.renderOrder = 4;
  return points;
}

/** Little Renaults on their way home. */
class Traffic {
  constructor(model, interior) {
    this.group = new THREE.Group();
    this.cars = PAINTS.map((paint, k) => {
      const car = new THREE.Group(), body = model.clone(), kept = [];
      for (const mesh of meshesOf(body)) {
        if (!BODY.test(mesh.material.name)) { mesh.visible = false; continue; }
        mesh.material = mesh.material.clone();
        if (mesh.material.name === 'metal') mesh.material.color.setRGB(...paint);
        if (/^windows$|^glass$/.test(mesh.material.name)) mesh.material.color.setRGB(0.02, 0.025, 0.03), (mesh.material.transparent = false), (mesh.material.roughness = 0.1);
        if (/^wheel(?!Wh)|^plastic/.test(mesh.material.name)) mesh.material.color.setRGB(0.02, 0.02, 0.02);
        mesh.material.side = THREE.DoubleSide;
        interior.probeMaterials.add(mesh.material), kept.push(mesh);
      }
      const box = new THREE.Box3(), middleOf = (name) => new THREE.Box3().setFromObject(kept.find((mesh) => mesh.material.name.startsWith(name))).getCenter(new THREE.Vector3());
      for (const mesh of kept) box.expandByObject(mesh);
      const size = box.getSize(new THREE.Vector3()), long = size.x > size.z ? 'x' : 'z', forward = Math.sign(middleOf('lightFront')[long] - middleOf('lightBackRed')[long]), scale = 3.7 / size[long];
      const holder = new THREE.Group(), centre = box.getCenter(new THREE.Vector3());
      body.position.sub(centre.setY(box.min.y)), holder.add(body);
      holder.scale.setScalar(scale), (holder.rotation.y = long === 'x' ? (forward > 0 ? 0 : Math.PI) : forward > 0 ? Math.PI / 2 : -Math.PI / 2);
      const pair = (x, y) => [new THREE.Vector3(x, y, -0.52), new THREE.Vector3(x, y, 0.52)];
      car.add(holder, gleam(true), gleam(false), lampsOf(pair(1.86, 0.62), [1.0, 0.82, 0.45], 0.55), lampsOf(pair(-1.86, 0.60), [1.0, 0.06, 0.03], 0.32));
      this.group.add(car);
      return { car, route: ROUTES[k], fast: 8.5 + k, next: 3 + 9 * k, began: null };
    });
  }

  /** How loud the nearest of them is. */
  update(time, eye) {
    let loud = 0;
    for (const drive of this.cars) {
      const { car, route, fast } = drive, long = route.getLength();
      if (drive.first === undefined) drive.first = time, (drive.next += time);
      if (drive.began === null && time > drive.next) drive.began = time;
      const s = drive.began === null ? 1 : ((time - drive.began) * fast) / long;
      car.visible = s < 1 && drive.began !== null;
      if (drive.began !== null && s >= 1) Object.assign(drive, { began: null, next: time + 6 + 22 * Math.random(), route: ROUTES[Math.floor(3 * Math.random())] });
      if (!car.visible) continue;
      route.getPointAt(s, car.position), route.getTangentAt(s, ahead);
      car.rotation.y = Math.atan2(-ahead.z, ahead.x);
      loud = Math.max(loud, clamp(1 - (car.position.distanceTo(eye) - 20) / 60, 0, 1));
    }
    return loud;
  }
}
const ahead = new THREE.Vector3();

/** They keep to the rail, turn their heads in little jerks, and shuffle off along it when somebody comes close. */
class Pigeons {
  constructor(model, interior, rail) {
    this.group = new THREE.Group();
    const box = new THREE.Box3().setFromObject(model), size = box.getSize(new THREE.Vector3()), centre = box.getCenter(new THREE.Vector3());
    for (const mesh of meshesOf(model)) interior.probeMaterials.add(mesh.material);
    this.birds = [2.7, 2.95, -2.3].map((v, k) => {
      const bird = new THREE.Group(), body = model.clone();
      body.position.sub(centre.clone().setY(box.min.y)), bird.add(body);
      bird.scale.setScalar(0.21 / size.y), this.group.add(bird);
      return { bird, v, aim: v, turn: k * 2, facing: k * 2, next: k };
    });
    this.rail = rail, this.last = null;
  }

  update(time, eye) {
    const delta = Math.min(time - (this.last ?? time), 0.1), near = -2 - eye.z;
    this.last = time;
    let hops = 0;
    this.birds.forEach((one, k) => {
      const [u, up] = this.rail, off = one.v - near, far = Math.hypot(off, 1.35 + u - eye.x);
      if (far < 1.5) one.aim = clamp(one.v + Math.sign(off || 1) * 0.9, -4.6, 4.6);
      const others = this.birds.filter((other) => other !== one && Math.abs(other.aim - one.aim) < 0.22);
      if (others.length) one.aim += 0.24 * Math.sign(one.aim - others[0].aim || k - 0.5);
      const go = one.aim - one.v, walking = Math.abs(go) > 0.01;
      if (walking) one.v += Math.sign(go) * Math.min(Math.abs(go), 0.55 * delta), (one.facing = go > 0 ? Math.PI : 0), hops++;
      else if (time > one.next) (one.next = time + 0.7 + 4 * Math.random()), (one.facing = one.facing + (Math.random() - 0.5) * 2.2), Math.random() < 0.12 && Math.abs(one.v) < 4 && (one.aim += (Math.random() - 0.5) * 0.5);
      one.turn += (one.facing - one.turn) * (1 - Math.exp(-delta * 16));
      one.bird.position.copy(at(u, one.v, up + (walking ? 0.012 * Math.abs(Math.sin(time * 14 + k)) : 0)));
      one.bird.rotation.set(walking ? 0.07 * Math.sin(time * 14) : 0.03 * Math.sin(time * 1.3 + k), one.turn, 0);
    });
    return hops;
  }
}

/** Everything beyond the balcony. */
export class Paris {
  constructor({ files, street, interior, rail }) {
    this.group = new THREE.Group();
    const posts = [];
    for (const v of [-33, -16, 16, 33]) posts.push(at(7.4 + 0.46 + 3.6, v, GROUND + 3.8));
    for (const v of [-42, -25, 26, 43]) posts.push(at(21.9, v, GROUND + 3.8));
    for (let k = 0; k < 7; k++) posts.push(at(31 + 19 * k, 4.75 * (k % 2 ? 1 : -1), GROUND + 3.8));
    evening.uPosts.value = posts;
    for (const { material } of meshesOf(street)) if (/^wet/.test(material.name)) material.defines = { ...material.defines, PUDDLED: '' };
    this.traffic = new Traffic(files.voiture, interior);
    this.pigeons = new Pigeons(files.pigeon, interior, rail);
    this.group.add(sky(files.sky), tower(files.tower), beacon(), city(files.city), smoke([at(31, 13.2, 1.9), at(47, -12.4, 1.7), at(29.6, -40, 1.6), at(76, 12.6, 1.6)]), this.traffic.group, this.pigeons.group);
  }

  update(time, eye) {
    evening.uParisTime.value = time;
    this.passing = this.traffic.update(time, eye);
    this.pigeons.update(time, eye);
  }
}
