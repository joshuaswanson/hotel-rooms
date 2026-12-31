import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const DOOR_Z = ROOMS.cabin.doorZ;
const PANE = WALL_BACK + 8.3;
const EYE = new THREE.Vector3(WALL_BACK + 7, 1.64, DOOR_Z);
const LAMP = new THREE.Vector3(WALL_BACK + 12.3, 2.5, DOOR_Z - 2.1);
const PANORAMA = { azimuth: 70, low: -16, high: 38 };
const RADII = [14, 32, 80];
const vec = (v) => `vec3(${v.toArray().map((n) => n.toFixed(4)).join(', ')})`;

export const storm = {
  uTime: { value: 0 },
  uGust: { value: 0.5 },
  uDrift: { value: new THREE.Vector3() },
  uWind: { value: new THREE.Vector3(-1, -1.6, 7) },
  uPixel: { value: 0.001 },
};

/** Driving snow between the window and whatever stands behind it. */
export const SNOW_AIR = /* glsl */ `
uniform vec3 uDrift; uniform float uGust;
${NOISE}
vec3 nightAir(vec3 ray) {
  vec3 tone = mix(vec3(0.021, 0.029, 0.050), vec3(0.008, 0.012, 0.025), smoothstep(-0.05, 0.6, ray.y));
  vec3 lamp = normalize(${vec(LAMP)} - cameraPosition);
  return tone + vec3(0.20, 0.10, 0.037) * pow(max(dot(ray, lamp), 0.0), 60.0) + vec3(0.022, 0.012, 0.005) * exp(-pow(ray.y * 6.0, 2.0));
}
vec3 windowGlow(vec3 world) {
  float reach = max(world.x - ${PANE.toFixed(2)}, 0.0), aside = max(abs(world.z - ${DOOR_Z.toFixed(1)}) - 1.7 - 0.35 * reach, 0.0);
  return vec3(0.5) + vec3(2.3, 1.15, 0.42) * exp(-reach * 0.42 - aside * aside * 1.6);
}
vec3 throughSnow(vec3 colour, vec3 world) {
  vec3 ray = world - cameraPosition;
  float distance_ = length(ray);
  ray /= distance_;
  float indoors = max(${PANE.toFixed(2)} - cameraPosition.x, 0.0) / max(ray.x, 0.05);
  float outside = max(distance_ - indoors, 0.0);
  float sheet = fbm((cameraPosition + ray * (indoors + min(outside, 9.0))) * vec3(0.30, 0.42, 0.22) - uDrift * vec3(0.30, 0.30, 0.22), 3);
  float amount = 1.0 - exp(-outside * (0.006 + 0.022 * uGust) * (0.25 + 2.3 * smoothstep(0.25, 0.65, sheet)));
  return mix(colour, nightAir(ray), amount);
}
`;

const FROM_EYE = 'varying vec3 vRay; varying vec3 vWorld; void main() { vRay = position; vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }';

function sky() {
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: storm,
    vertexShader: FROM_EYE,
    fragmentShader: /* glsl */ `
      varying vec3 vRay; varying vec3 vWorld;
      ${SNOW_AIR}
      void main() {
        if (vRay.x < 0.0) discard;
        vec3 ray = normalize(vRay);
        float billow = fbm(ray * vec3(3.0, 5.0, 3.0) - uDrift * vec3(0.0, 0.02, 0.022), 4);
        gl_FragColor = vec4(nightAir(ray) * (0.65 + 0.8 * billow), 1.0);
      }`,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(200, 32, 24), material);
  dome.position.copy(EYE);
  dome.renderOrder = -30;
  return dome;
}

function painting(index, colour, effects, { near, far }) {
  const { azimuth, low, high } = PANORAMA;
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    transparent: true,
    depthWrite: false,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { ...storm, uColour: { value: colour }, uEffects: { value: effects }, uSpan: { value: new THREE.Vector2(near, far) }, uSway: { value: [0.0016, 0.0008, 0.0002][index] } },
    vertexShader: FROM_EYE,
    fragmentShader: /* glsl */ `
      varying vec3 vRay; varying vec3 vWorld; uniform float uTime, uSway;
      uniform sampler2D uColour, uEffects; uniform vec2 uSpan;
      ${SNOW_AIR}
      void main() {
        if (vRay.x < 0.0) discard;
        vec3 ray = normalize(vRay);
        vec2 uv = vec2((degrees(atan(ray.z, ray.x)) + ${azimuth.toFixed(1)}) / ${(2 * azimuth).toFixed(1)}, (degrees(asin(ray.y)) - ${low.toFixed(1)}) / ${(high - low).toFixed(1)});
        float tall = smoothstep(0.32, 0.8, uv.y);
        uv.x += uSway * tall * (0.4 + uGust) * (sin(uTime * 2.1 + uv.x * 60.0) + 0.5 * sin(uTime * 3.7 + uv.x * 150.0 + uv.y * 40.0) - 0.8);
        if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) discard;
        vec4 painted = texture2D(uColour, uv);
        if (painted.a < 0.004) discard;
        vec3 effects = texture2D(uEffects, uv).rgb;
        float distance_ = mix(uSpan.x, uSpan.y, clamp(pow(effects.g, 0.4545) / painted.a, 0.0, 1.0));
        vec3 colour = painted.rgb * vec3(0.075, 0.088, 0.115) + vec3(1.0, 0.47, 0.16) * effects.b * 2.6;
        colour = throughSnow(colour / painted.a, cameraPosition + normalize(vWorld - cameraPosition) * distance_);
        gl_FragColor = vec4(colour * painted.a, painted.a);
      }`,
  });
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(RADII[index], 64, 40), material);
  mesh.position.copy(EYE);
  mesh.renderOrder = -10 - index * 4;
  return mesh;
}

/** Flakes near enough to follow with the eye, smeared along the wind. */
function flakes(count) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
  geometry.setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSeed', new THREE.InstancedBufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  geometry.instanceCount = count;
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: storm,
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform vec3 uDrift, uWind; uniform float uTime, uPixel;
      varying vec2 vAcross; varying vec4 vColour;
      void main() {
        float near = step(0.45, aSeed.w);
        vec3 size = mix(vec3(19.0, 10.0, 26.0), vec3(5.5, 5.0, 9.0), near);
        float pace = 0.75 + 0.5 * fract(aSeed.w * 17.0);
        vec3 swirl = vec3(sin(uTime * 1.9 + aSeed.x * 40.0), sin(uTime * 2.3 + aSeed.y * 50.0), cos(uTime * 1.7 + aSeed.z * 60.0));
        vec3 p = mod(aSeed.xyz * size + uDrift * pace + swirl * 0.16, size) + vec3(${(PANE + 0.13).toFixed(2)}, -0.9, ${DOOR_Z.toFixed(1)} - size.z * 0.5);
        vec3 travel = uWind * pace + swirl * 0.7;
        vec3 view = normalize(cameraPosition - p);
        vec3 along = travel - view * dot(travel, view);
        float speed = length(along);
        along /= max(speed, 1e-3);
        vec3 side = cross(along, view);
        float distance_ = distance(cameraPosition, p);
        float width = 0.0045 + 0.007 * fract(aSeed.w * 31.0) * fract(aSeed.w * 7.0);
        float drawn = max(width, 0.8 * uPixel * distance_);
        float reach = drawn + speed * 0.0075;
        vAcross = position.xy;
        gl_Position = projectionMatrix * viewMatrix * vec4(p + side * position.x * drawn + along * position.y * reach, 1.0);
        float glow = exp(-(p.x - ${PANE.toFixed(2)}) * 0.55) * smoothstep(4.2, 1.2, abs(p.z - ${DOOR_Z.toFixed(1)}));
        vec3 toLamp = p - ${vec(LAMP)};
        float lamp = 1.0 / (0.35 + dot(toLamp, toLamp));
        vec3 light = vec3(0.06, 0.078, 0.12) + vec3(1.0, 0.58, 0.27) * (0.42 * glow + 1.7 * lamp);
        vColour = vec4(light, 0.95 * min(1.0, width / drawn * 1.6) * smoothstep(20.0, 9.0, p.x - ${PANE.toFixed(2)}));
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vAcross; varying vec4 vColour;
      void main() {
        float soft = smoothstep(1.0, 0.15, length(vAcross));
        gl_FragColor = vec4(vColour.rgb, vColour.a * soft);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 2;
  return mesh;
}

/** Sheets of snow too far off to pick out single flakes. */
function curtain(x, scale, strength, order) {
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    uniforms: { ...storm, uScale: { value: scale }, uStrength: { value: strength } },
    vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; uniform float uTime, uScale, uStrength;
      ${SNOW_AIR}
      float streaks(vec2 p, float seed) {
        vec2 cell = floor(p), spot = fract(p);
        float pick = hash31(vec3(cell, seed));
        vec2 centre = vec2(0.25 + 0.5 * hash31(vec3(cell, seed + 1.0)), 0.25 + 0.5 * hash31(vec3(cell, seed + 2.0)));
        vec2 away = (spot - centre) * vec2(2.2, 9.0);
        return smoothstep(1.0, 0.0, length(away)) * step(0.35, pick) * pick;
      }
      void main() {
        vec2 p = vec2(vWorld.z - uDrift.z, vWorld.y - uDrift.y);
        float slant = 0.21;
        p = mat2(cos(slant), -sin(slant), sin(slant), cos(slant)) * p;
        float sum = 0.0;
        for (int k = 0; k < 3; k++) sum += streaks(p * vec2(1.0, 3.1) * uScale * (1.0 + 0.45 * float(k)) + float(k) * 7.3, float(k) * 5.0);
        float sheet = smoothstep(0.28, 0.66, fbm(vec3(vWorld.yz * 0.3 - uDrift.yz * 0.3, vWorld.x), 3));
        gl_FragColor = vec4(nightAir(normalize(vWorld - cameraPosition)) * 2.1 + 0.014, clamp(sum * uStrength * (0.2 + 1.2 * sheet) * (0.5 + uGust), 0.0, 0.85));
      }`,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(90, 26).rotateY(Math.PI / 2), material);
  mesh.position.set(x, 9, DOOR_Z);
  mesh.renderOrder = order;
  return mesh;
}

/** Ferns of ice growing in from the corners of every pane. */
function frost() {
  const [half, low, high, spacing] = [0.4, 0.52, 2.5, 1.3];
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    uniforms: storm,
    vertexShader: 'varying vec2 vUv; varying vec3 vWorld; void main() { vUv = uv; vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying vec3 vWorld;
      ${NOISE}
      float ferns(vec2 p) {
        float web = 0.0, weight = 0.55;
        for (int k = 0; k < 4; k++) {
          vec2 bent = p + 0.35 * vec2(noise3(vec3(p * 1.3, float(k))), noise3(vec3(p.yx * 1.3, float(k) + 5.0)));
          web += weight * pow(1.0 - abs(noise3(vec3(bent * vec2(1.0, 2.4), float(k) * 9.0)) * 2.0 - 1.0), 5.0);
          p = mat2(0.6, -0.8, 0.8, 0.6) * p * 2.05;
          weight *= 0.62;
        }
        return web;
      }
      void main() {
        vec2 grid = vUv * vec2(2.0, 3.0);
        vec2 pane = floor(grid) + vec2(2.0 * floor((vWorld.z - ${DOOR_Z.toFixed(1)}) / ${spacing.toFixed(1)} + 0.5), 0.0), spot = fract(grid);
        vec2 edge = min(spot, 1.0 - spot);
        float bottom = 1.0 - spot.y;
        float corner = 1.0 - smoothstep(0.0, 0.62, length(edge * vec2(1.0, 0.9)) - 0.10 * bottom);
        float rim = 1.0 - smoothstep(0.0, 0.16 + 0.12 * bottom, min(edge.x, edge.y));
        vec2 p = vWorld.zy * 11.0 + pane * 3.7;
        float ragged = noise3(vec3(p * 0.55, 3.0));
        float growth = max(corner, rim * 0.9) + (ragged - 0.5) * 0.7 + 0.12 * (hash31(vec3(pane, 2.0)) - 0.5);
        float ice = smoothstep(0.62, 1.2, growth + 0.45 * ferns(p));
        float sparkle = pow(noise3(vec3(vWorld.zy * 260.0, 1.0)), 9.0);
        vec3 tint = mix(vec3(0.085, 0.10, 0.135), vec3(0.19, 0.145, 0.105), 0.55 * ferns(p * 1.7));
        gl_FragColor = vec4(tint + sparkle * 0.3, ice * (0.5 + 0.35 * ferns(p)));
      }`,
  });
  const panes = new THREE.PlaneGeometry(2 * half, high - low).rotateY(-Math.PI / 2);
  return new THREE.Group().add(...[-1, 0, 1].map((k) => {
    const mesh = new THREE.Mesh(panes, material);
    mesh.position.set(PANE - 0.006, (low + high) / 2, DOOR_Z + k * spacing);
    mesh.renderOrder = 6;
    return mesh;
  }));
}

/** Once in a while something with a red nose goes by, up in the storm. */
function visitor() {
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { uGlow: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv * 2.0 - 1.0; vec4 view = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); view.xy += position.xy; gl_Position = projectionMatrix * view; }',
    fragmentShader: /* glsl */ `
      varying vec2 vUv; uniform float uGlow;
      void main() {
        float r = length(vUv);
        gl_FragColor = vec4(vec3(1.0, 0.07, 0.03) * uGlow * (7.0 * exp(-r * r * 900.0) + 0.42 * exp(-r * 7.0) * smoothstep(1.0, 0.5, r)), 1.0);
      }`,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(9, 9), material);
  mesh.renderOrder = -8;
  mesh.frustumCulled = false;
  return mesh;
}

export class Blizzard {
  constructor({ textures, layers, onVisit }) {
    this.group = new THREE.Group();
    this.onVisit = onVisit;
    this.visitor = visitor();
    this.passing = null;
    this.next = 40;
    this.group.add(sky(), ...layers.map((layer, k) => painting(k, textures[`winter${k}`], textures[`winter${k}Fx`], layer)), curtain(PANE + 11, 1.5, 0.5, -9), curtain(PANE + 6, 2.6, 0.42, 0), flakes(15000), frost(), this.visitor);
  }

  resize(height, fov) {
    storm.uPixel.value = (2 * Math.tan(THREE.MathUtils.degToRad(fov / 2))) / height;
  }

  update(time, delta) {
    const gust = 0.5 + 0.3 * Math.sin(time * 0.23) + 0.2 * Math.sin(time * 0.61 + 1.3) * Math.sin(time * 0.17);
    storm.uTime.value = time;
    storm.uGust.value = gust;
    storm.uWind.value.set(-0.9 + 0.7 * Math.sin(time * 0.37), -1.5 - 0.5 * gust, 3.2 + 6.4 * gust);
    storm.uDrift.value.addScaledVector(storm.uWind.value, delta);
    this.next -= delta;
    if (this.next < 0) {
      this.next = 95 + 60 * Math.random();
      this.passing = 0;
      this.onVisit();
    }
    this.visitor.visible = this.passing !== null;
    if (this.passing === null) return;
    this.passing += delta / 11;
    const t = this.passing;
    this.visitor.position.set(PANE + 26, 7.5 + 5 * t + 0.5 * Math.sin(t * 19), DOOR_Z - 21 + 42 * t);
    this.visitor.material.uniforms.uGlow.value = Math.sin(Math.PI * Math.min(t, 1)) ** 0.6 * (0.75 + 0.25 * Math.sin(time * 1.9));
    if (t >= 1) this.passing = null;
  }
}
