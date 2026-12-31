import * as THREE from 'three';
import { CAUSTICS, NOISE } from './glsl.js';

const DEPTH = 0.17, FLOW = 1.05, LEAP = 1.2, FALL = 9.81, SPIN = 1.35, DROPS = 7000;
const vector = (list) => new THREE.Vector3(...list), UP = new THREE.Vector3(0, 1, 0);
const LIGHT = 'const vec3 DAY = vec3(1.0, 0.95, 0.87) * 0.80;';

/** One ribbon of water from the trough under the wheel, twice round and upwards, to the lip it falls from. */
function ribbon({ corners, inner }, wheel) {
  const spots = corners.map((p) => vector(p).addScaledVector(UP, DEPTH)), places = [], flat = [], faces = [], across = 6;
  let s = 0, rows = 0;
  const row = (at) => {
    for (let i = 0; i <= across; i++) {
      const x = -inner + (2 * inner * i) / across;
      places.push(...at(x).toArray()), flat.push(x, s);
      if (rows && i < across) { const k = (rows - 1) * (across + 1) + i; faces.push(k, k + 1, k + across + 2, k, k + across + 2, k + across + 1); }
    }
    rows++;
  };
  const straight = (from, to, way, count) => {
    const right = new THREE.Vector3().crossVectors(way, UP), long = from.distanceTo(to), start = s;
    for (let k = 0; k <= count; k++) {
      s = start + (long * k) / count;
      const mid = from.clone().lerp(to, k / count);
      row((x) => mid.clone().addScaledVector(right, x));
    }
  };
  const corner = (p, a, b) => {
    const right = new THREE.Vector3().crossVectors(a, UP), bend = Math.sign(b.dot(right)), pivot = p.clone().addScaledVector(a, -inner).addScaledVector(b, inner), start = s;
    for (let k = 1; k < 12; k++) {
      const turn = (k / 12) * (Math.PI / 2), c = Math.cos(turn), d = Math.sin(turn);
      s = start + 0.85 * inner * turn;
      row((x) => pivot.clone().addScaledVector(b, (-c * (inner - bend * x)) / Math.max(c, d)).addScaledVector(a, (d * (inner - bend * x)) / Math.max(c, d)));
    }
  };
  const ways = spots.slice(1).map((p, k) => p.clone().sub(spots[k]).setY(0).normalize()), first = ways[0];
  ways.push(first.clone().negate());
  straight(spots[0].clone().addScaledVector(first, -(spots[0].x - wheel.at[0] + 1.26)), spots[0].clone().addScaledVector(first, inner), first, 16);
  for (let k = 0; k < 8; k++) {
    const from = spots[k].clone().addScaledVector(ways[k], inner), to = spots[k + 1].clone().addScaledVector(ways[k], -inner);
    straight(from, to, ways[k], Math.round(from.distanceTo(to) / 0.25));
    corner(spots[k + 1], ways[k], ways[k + 1]);
  }
  const lip = spots[8].clone().addScaledVector(ways[8], 0.61);
  straight(spots[8].clone().addScaledVector(ways[8], inner), lip, ways[8], 2);
  const middle = (j) => new THREE.Vector3().fromArray(places, (j * (across + 1) + across / 2) * 3), runs = [];
  for (let j = 0; j < rows; j++) {
    const way = middle(Math.min(j + 1, rows - 1)).sub(middle(Math.max(j - 1, 0))).normalize().toArray();
    for (let i = 0; i <= across; i++) runs.push(...way);
  }
  const geometry = new THREE.BufferGeometry().setIndex(faces);
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(places, 3)).setAttribute('aFlat', new THREE.Float32BufferAttribute(flat, 2)).setAttribute('aRun', new THREE.Float32BufferAttribute(runs, 3));
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { uCube: { value: null }, uTime: { value: 0 }, uEnd: { value: s }, uLand: { value: new THREE.Vector3(wheel.at[0] - 0.5, spots[0].y, wheel.at[2]) } },
    vertexShader: /* glsl */ `
      attribute vec2 aFlat; attribute vec3 aRun; varying vec2 vFlat; varying vec3 vWorld, vRun;
      void main() { vFlat = aFlat; vRun = mat3(modelMatrix) * aRun; vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }`,
    fragmentShader: /* glsl */ `
      varying vec2 vFlat; varying vec3 vWorld, vRun; uniform samplerCube uCube; uniform float uTime, uEnd; uniform vec3 uLand; ${NOISE} ${CAUSTICS} ${LIGHT}
      float swell(vec2 p) {
        float s = p.y - ${FLOW.toFixed(2)} * uTime, t = uTime;
        float x = p.x + 0.05 * sin(p.y * 2.1);
        return 0.50 * noise3(vec3(x * 5.0, s * 2.2, t * 0.55)) + 0.32 * noise3(vec3(x * 11.0 + 7.0, s * 5.5, t * 0.9)) + 0.18 * noise3(vec3(x * 25.0, s * 14.0 + 3.0, t * 1.4));
      }
      void main() {
        vec3 along = normalize(vRun);
        vec3 side = normalize(cross(along, vec3(0.0, 1.0, 0.0))), up = normalize(cross(side, along)), eye = normalize(cameraPosition - vWorld);
        float e = 0.012, here = swell(vFlat), away = distance(cameraPosition, vWorld);
        vec2 slope = vec2(swell(vFlat + vec2(e, 0.0)) - here, swell(vFlat + vec2(0.0, e)) - here) / e;
        float landed = exp(-1.1 * length((vWorld - uLand).xz)), churn = max(landed, 0.55 * smoothstep(3.8, 0.4, vFlat.y));
        vec3 normal = normalize(up - (side * slope.x + along * slope.y) * mix(0.075, 0.035, smoothstep(3.0, 14.0, away)) * (1.0 + 1.6 * churn));
        if (dot(normal, eye) < 0.0) normal = reflect(normal, eye);
        float shine = 0.025 + 0.975 * pow(1.0 - max(dot(normal, eye), 0.0), 5.0);
        vec3 mirrored = min(textureCube(uCube, reflect(-eye, normal)).rgb, 2.5);
        float edge = ${inner.toFixed(2)} - abs(vFlat.x), going = vFlat.y - ${FLOW.toFixed(2)} * uTime;
        vec2 bent = vec2(vFlat.x, going) + 0.09 * (vec2(noise3(vec3(vFlat.x * 9.0, going * 7.0, uTime * 0.8)), noise3(vec3(vFlat.x * 9.0 + 20.0, going * 7.0, uTime * 0.8))) - 0.5);
        float rough = 0.5 * noise3(vec3(bent * vec2(19.0, 13.0), uTime)) + 0.3 * noise3(vec3(mat2(0.8, -0.6, 0.6, 0.8) * bent * 41.0, uTime * 1.7)) + 0.2 * noise3(vec3(mat2(0.6, 0.8, -0.8, 0.6) * bent * 87.0, uTime * 2.3));
        float web = caustics(bent * vec2(1.5, 1.2), uTime * 0.9);
        float lace = smoothstep(0.66, 0.84, here + 0.62 * (rough - 0.5) + 0.46 * churn + 0.07 * smoothstep(0.09, 0.0, edge) + 0.10 * smoothstep(0.7, 0.0, uEnd - vFlat.y));
        vec3 body = vec3(0.045, 0.115, 0.110) * (0.7 + 0.6 * here) + DAY * web * 0.42;
        gl_FragColor = vec4(mix(mirrored * shine * 0.85 + body * 0.55, DAY * (0.72 + 0.4 * rough), lace * 0.85), clamp(0.46 + shine + lace, 0.0, 1.0));
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.renderOrder = 4;
  mesh.frustumCulled = false;
  return { mesh, lip, way: ways[8] };
}

/** Everything about the fall is told by when a piece of water left the lip, so the sheet stretches, tears and comes apart as it speeds up. */
const PLUNGE = /* glsl */ `
uniform vec3 uLip, uWay, uSide; uniform float uTime, uHalf, uLast;
vec3 fallen(float x, float t, float out_) { return uLip + uWay * (${LEAP.toFixed(2)} * t + out_) + uSide * x * uHalf * (1.0 - 0.16 * smoothstep(0.0, 0.7, t)) - vec3(0.0, ${(FALL / 2).toFixed(3)} * t * t, 0.0); }`;

function curtain(shared, layer) {
  const geometry = new THREE.PlaneGeometry(2, 1, 40, 90).translate(0, 0.5, 0);
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { ...shared, uLayer: { value: layer } },
    vertexShader: /* glsl */ `
      varying vec2 vSheet; varying vec3 vWorld; uniform float uLayer; ${PLUNGE} ${NOISE}
      void main() {
        float t = position.y * uLast, x = position.x, left_ = uTime - t;
        float bulge = (noise3(vec3(x * 2.2 + uLayer * 9.0, left_ * 3.4, 1.0)) - 0.5) * 0.34 * smoothstep(0.05, 0.9, t) + (uLayer - 0.8) * 0.13 * smoothstep(0.1, 0.8, t);
        float sway = (noise3(vec3(x * 1.7 + 31.0, left_ * 2.6, uLayer * 5.0)) - 0.5) * 0.42 * smoothstep(0.1, 1.0, t);
        vSheet = vec2(x, t); vWorld = (modelMatrix * vec4(fallen(x + sway, t, bulge), 1.0)).xyz;
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vSheet; varying vec3 vWorld; uniform float uTime, uLast, uLayer; uniform samplerCube uCube; ${NOISE} ${LIGHT}
      float thick(float x, float t, float left_) {
        x += 0.10 * (noise3(vec3(x * 4.0, left_ * 5.0, uLayer * 7.0)) - 0.5);
        float broad = noise3(vec3(x * 3.0 + uLayer * 13.0, left_ * 5.0, t * 1.2)), rope = noise3(vec3(x * 8.0 + 5.0, left_ * 13.0, t * 2.4 + uLayer * 3.0)), clot = noise3(vec3(x * 17.0, left_ * 34.0, t * 4.0)), bead = noise3(vec3(x * 38.0 + 3.0, left_ * 80.0, t * 6.0));
        float late = smoothstep(0.15, 0.75, t);
        return broad * mix(0.62, 0.34, late) + rope * mix(0.30, 0.30, late) + clot * mix(0.08, 0.24, late) + bead * 0.12 * late;
      }
      void main() {
        float x = vSheet.x, t = vSheet.y, left_ = uTime - t, h = thick(x, t, left_), e = 0.02;
        float slope = (thick(x + e, t, left_) - h) / e, steep = (thick(x, t, left_ + 0.004) - h) / 0.004;
        vec3 eye = normalize(cameraPosition - vWorld), flat_ = normalize(cross(dFdx(vWorld), dFdy(vWorld))); if (dot(flat_, eye) < 0.0) flat_ = -flat_;
        vec3 aside = normalize(cross(vec3(0.0, 1.0, 0.0), flat_)), normal = normalize(flat_ - aside * slope * 0.16 + vec3(0.0, 1.0, 0.0) * steep * 0.008);
        float edge = 1.0 - abs(x), tear = mix(-0.2, 0.42 + 0.05 * uLayer, smoothstep(0.02 + 0.12 * uLayer, 0.55, t)) + 0.20 * smoothstep(0.22, 0.0, edge) * smoothstep(0.03, 0.4, t);
        float body = smoothstep(tear, tear + mix(0.05, 0.16, smoothstep(0.1, 0.9, t)), h);
        float white = smoothstep(0.10, 0.62, t + 0.45 * (h - 0.5)), shine = 0.03 + 0.97 * pow(1.0 - max(dot(normal, eye), 0.0), 5.0);
        vec3 mirrored = min(textureCube(uCube, reflect(-eye, normal)).rgb, 2.5), through = textureCube(uCube, normalize(-eye - normal * 0.35)).rgb;
        vec3 glassy = through * vec3(0.62, 0.74, 0.72) * 0.55 + mirrored * (shine + 0.05), foam = DAY * mix(0.55, 1.12, smoothstep(tear, tear + 0.34, h)) * (0.86 + 0.14 * normal.y);
        gl_FragColor = vec4(mix(glassy, foam, white * 0.88), body * mix(0.86, 0.80, smoothstep(0.3, 1.0, t)) * smoothstep(uLast, uLast * 0.93, t));
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.renderOrder = 6 + layer;
  mesh.frustumCulled = false;
  return mesh;
}

/** Drops shed by the curtain, thrown off the wheel and tossed up from the trough, and the fine spray that hangs there. */
function spray(shared, wheel, pool) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(DROPS * 3), 3));
  geometry.setAttribute('aSeed', new THREE.BufferAttribute(Float32Array.from({ length: DROPS * 4 }, Math.random), 4));
  const points = new THREE.Points(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { ...shared, uTall: { value: 900 }, uWheel: { value: vector(wheel.at) } },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; varying float vThick; varying vec3 vSmear; uniform float uTall; uniform vec3 uWheel; ${PLUNGE}
      float roll(float k) { return fract(sin(dot(aSeed, vec4(12.9 + k, 78.2, 37.7 - k, 5.1))) * 43758.5453); }
      void main() {
        float kind = aSeed.x, mist = step(0.95, kind), life = kind < 0.40 ? uLast : kind < 0.80 ? 0.42 + 0.5 * roll(1.0) : mist > 0.5 ? 2.6 : 0.55;
        float beat = uTime / life + aSeed.y * 7.0, t = fract(beat) * life; float again = floor(beat); float a = fract(aSeed.z + again * 0.618), b = fract(aSeed.w + again * 0.755), c = fract(roll(2.0) + again * 0.569);
        vec3 p, way; float size_ = mix(0.0022, 0.0075, c * c);
        if (kind < 0.40) {
          vec3 stray = uSide * (a - 0.5) * 0.9 + uWay * (b - 0.4) * 0.9; float x = (a * 2.0 - 1.0) * 1.02;
          p = fallen(x, t, 0.0) + stray * max(t - 0.15, 0.0) * c; way = uWay * ${LEAP.toFixed(2)} + stray * c - vec3(0.0, ${FALL.toFixed(2)} * t, 0.0);
        } else if (kind < 0.80) {
          float turn = 1.5708 + (a - 0.35) * 1.3; vec3 out_ = uWay * -cos(turn) + vec3(0.0, sin(turn), 0.0);
          vec3 from = uWheel + out_ * ${(wheel.radius - 0.04).toFixed(2)} + uSide * (b - 0.5) * 0.7; way = (out_ * (0.6 + 2.6 * c * c) + uSide * (b - 0.5) * 2.4 + uWay * (0.5 + 0.8 * roll(3.0)));
          p = from + way * t - vec3(0.0, ${(FALL / 2).toFixed(3)} * t * t, 0.0); way.y -= ${FALL.toFixed(2)} * t;
        } else if (mist < 0.5) {
          vec3 from = vec3(uWheel.x, ${pool.toFixed(3)}, uWheel.z) + uWay * (a * 1.5 - 0.35) + uSide * (b - 0.5) * 0.8; way = vec3(0.0, 1.0 + 1.7 * c, 0.0) + uWay * (a - 0.5) * 0.9 + uSide * (roll(4.0) - 0.5) * 0.9;
          p = from + way * t - vec3(0.0, ${(FALL / 2).toFixed(3)} * t * t, 0.0); way.y -= ${FALL.toFixed(2)} * t;
        } else {
          p = uWheel + vec3(0.0, mix(-0.9, 1.25, b), 0.0) + uWay * ((a - 0.2) * 0.9 + 0.25 * t) + uSide * (roll(5.0) - 0.5) * (0.7 + 0.35 * t) + vec3(0.0, 0.10 * t, 0.0); way = vec3(0.0); size_ = 0.16 + 0.20 * t;
        }
        vec4 clip = projectionMatrix * viewMatrix * vec4(p, 1.0), next = projectionMatrix * viewMatrix * vec4(p + way * 0.010, 1.0);
        vec2 smear = (next.xy / next.w - clip.xy / clip.w) * vec2(projectionMatrix[1][1] / projectionMatrix[0][0], 1.0) * 0.5 * uTall;
        float far = distance(p, cameraPosition), pixel = 2.0 * far / (projectionMatrix[1][1] * uTall), wide = max(size_ / pixel, 0.7), reach = min(wide + length(smear) * 0.5 * (1.0 - mist), wide * 2.4);
        vSmear = vec3(length(smear) > 0.01 ? normalize(smear) : vec2(1.0, 0.0), reach / wide);
        vThick = (mist > 0.5 ? 0.055 * sin(3.1416 * t / life) * smoothstep(0.4, 2.0, far) : 0.75 * min(1.0, pow(size_ / pixel / 0.7, 1.3)) * smoothstep(1.0, 0.8, t / life)) * (kind < 0.40 ? smoothstep(0.15, 0.5, t) : 1.0);
        if (mist < 0.5 && p.y < ${pool.toFixed(3)}) vThick = 0.0;
        gl_Position = clip; gl_PointSize = min(2.0 * reach + 1.0, 420.0);
      }`,
    fragmentShader: /* glsl */ `
      varying float vThick; varying vec3 vSmear; ${LIGHT}
      void main() {
        vec2 q = vec2(gl_PointCoord.x - 0.5, 0.5 - gl_PointCoord.y) * 2.0 * vSmear.z; q = vec2(dot(q, vSmear.xy) / vSmear.z, dot(q, vec2(-vSmear.y, vSmear.x)));
        float r = dot(q, q); if (r > 1.0 || vThick < 0.002) discard;
        gl_FragColor = vec4(DAY * 1.12, vThick * (1.0 - r) * (vThick < 0.06 ? 1.0 - r : 1.0));
      }`,
  }));
  points.frustumCulled = false;
  points.renderOrder = 9;
  return points;
}

/** Water that climbs to the place it falls from, and turns a wheel for nothing on its way. */
export class Falls {
  constructor({ duct, wheel, mill, interior }) {
    this.group = new THREE.Group();
    this.mill = mill;
    this.axis = vector(wheel.at);
    const { mesh, lip, way } = ribbon(duct, wheel), pool = duct.corners[0][1] + DEPTH, top = wheel.at[1] + Math.sqrt(wheel.radius ** 2 - 0.5 ** 2);
    this.lip = lip, this.pool = pool;
    this.shared = { uLip: { value: lip }, uWay: { value: way }, uSide: { value: new THREE.Vector3().crossVectors(way, UP) }, uTime: { value: 0 }, uHalf: { value: duct.inner }, uLast: { value: Math.sqrt((2 * (lip.y - top)) / FALL) }, uCube: { value: null } };
    this.water = mesh;
    this.spray = spray(this.shared, wheel, pool);
    this.group.add(mesh, curtain(this.shared, 0), curtain(this.shared, 1), this.spray);
    interior.glass.push(mesh.material, { uniforms: this.shared });
  }

  resize(height) {
    this.spray.material.uniforms.uTall.value = height;
  }

  /** How far the nearest part of the falling water is. */
  distance(eye) {
    return Math.hypot(eye.x - this.axis.x, eye.z - this.axis.z, Math.max(eye.y - this.lip.y, this.pool - eye.y, 0));
  }

  update(time) {
    this.shared.uTime.value = this.water.material.uniforms.uTime.value = time;
    this.mill.rotation.z = time * SPIN;
  }
}
