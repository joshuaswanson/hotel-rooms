import * as THREE from 'three';
import { AIR, INDOORS, LIGHTS, ON_ROCK, PERIOD, RUNNING, SEA, SWELL, TOWER, WAY, at, storm } from './gale.js';
import { NOISE } from './glsl.js';

const tower = at(TOWER.u, 0, 0);
const TOWER_AT = `vec2(${tower.x.toFixed(3)}, ${tower.z.toFixed(3)})`;

function swarm(count, corners, faces) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(corners, 3)).setIndex(faces);
  geometry.setAttribute('aSeed', new THREE.InstancedBufferAttribute(Float32Array.from({ length: count * 4 }, Math.random), 4));
  geometry.instanceCount = count;
  return geometry;
}
const CARD = [[-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], [0, 1, 2, 0, 2, 3]];
const shown = (geometry, material, order) => Object.assign(new THREE.Mesh(geometry, material), { frustumCulled: false, renderOrder: order });

/** Rain driven almost level by the wind, each drop drawn as the streak it leaves in the eye. */
export function rain(count = 26000) {
  const span = [30, 15, 30];
  return shown(swarm(count, ...CARD), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, side: THREE.DoubleSide,
    uniforms: storm,
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uTime; varying float vAlong, vAcross, vFade; varying vec3 vWorld, vLight; ${LIGHTS}
      void main() {
        vec3 span = vec3(${span.map((x) => x.toFixed(1)).join(', ')}), fall = vec3(${(WAY[0] * 21).toFixed(2)}, -11.5, ${(WAY[1] * 21).toFixed(2)}) * (0.85 + 0.3 * aSeed.w);
        fall.xz *= 1.0 + 0.22 * sin(uTime * 0.7 + aSeed.x * 2.0);
        vec3 p = mod(aSeed.xyz * span + fall * uTime - cameraPosition, span) - 0.5 * span + cameraPosition;
        vec3 way = normalize(fall), side = normalize(cross(way, p - cameraPosition)); float far = distance(p, cameraPosition), wide = 0.0013 + 0.0017 * far;
        vWorld = p + way * position.y * (0.17 + 0.16 * aSeed.w) + side * position.x * wide;
        vAlong = position.y; vAcross = position.x;
        vFade = 0.0028 / wide * smoothstep(0.5, 1.6, far) * smoothstep(15.0, 9.0, far) * (0.45 + 0.75 * aSeed.w);
        vLight = dimSky(vec3(0.0, 0.3, 1.0)) * 2.3 + beamOn(p) * 0.8 + lanternOn(p) * 1.6;
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying float vAlong, vAcross, vFade; varying vec3 vWorld, vLight; ${INDOORS}
      void main() {
        if (sheltered(vWorld)) discard;
        float body = max(1.0 - vAlong * vAlong, 0.0) * max(1.0 - vAcross * vAcross, 0.0) * vFade;
        gl_FragColor = vec4(vLight * body, body * 0.35);
      }`,
  }), 11);
}

/** Spindrift torn off the sea and streaming over the rock. */
export function spindrift(froth, count = 260) {
  return shown(swarm(count, ...CARD), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { ...storm, uFroth: { value: froth } },
    vertexShader: /* glsl */ `
      precision highp float; attribute vec4 aSeed; varying vec2 vUv, vPatch; varying vec3 vLight, vWorld; varying float vThick; ${SWELL} ${LIGHTS}
      void main() {
        float speed = 11.0 + 9.0 * aSeed.w, run = fract(aSeed.x + uTime * speed / 90.0) * 90.0 - 62.0; vec2 along = vec2(-WAY.y, WAY.x);
        vec2 xz = uShore.xz + WAY * run + along * (aSeed.y - 0.5) * 80.0;
        vec3 p = vec3(xz.x, max(rockAt(xz), ${SEA.toFixed(1)} + swell(xz).x) + 0.5 + 2.6 * aSeed.z * aSeed.z, xz.y), way = vec3(WAY.x, 0.03, WAY.y);
        vec3 side = normalize(cross(way, p - cameraPosition)); float size = 1.0 + 1.6 * aSeed.w;
        vUv = position.xy; vPatch = position.xy * vec2(0.18, 0.42) + aSeed.zw * 7.0;
        vWorld = p + way * position.x * size * 3.4 + side * position.y * size * 0.55;
        vThick = 0.42 * smoothstep(-62.0, -50.0, run) * smoothstep(28.0, 12.0, run) * smoothstep(1.0, 5.0, distance(p, cameraPosition));
        vLight = dimSky(vec3(0.0, 1.0, 0.0)) * 2.6 + dimSky(vec3(-0.75, 0.1, 0.66)) + beamOn(p) * 0.6;
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      precision highp float; varying vec2 vUv, vPatch; varying vec3 vLight, vWorld; varying float vThick; uniform sampler2D uFroth; ${INDOORS} ${AIR}
      void main() {
        if (sheltered(vWorld)) discard;
        vec2 soft = 1.0 - vUv * vUv; float wisp = smoothstep(0.30, 0.85, texture2D(uFroth, vPatch).g) * soft.x * soft.y * soft.y;
        gl_FragColor = vec4(throughGale(vLight * 0.8, vWorld), wisp * vThick);
      }`,
  }), 8);
}

/** The two arms of light where they cross the rain. Each is a ribbon that always faces you, shaded with the light gathered on the way through a round soft beam. */
export function beams() {
  const steps = 72, long = 420, corners = [], faces = [];
  for (const arm of [1, -1]) {
    const base = corners.length / 3;
    for (let k = 0; k <= steps; k++) for (const side of [-1, 1]) corners.push(side, 0.5 + long * (k / steps) ** 2.4, arm);
    for (let k = 0; k < steps; k++) faces.push(...[0, 1, 2, 1, 3, 2].map((n) => base + 2 * k + n));
  }
  const ribbon = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(corners, 3)).setIndex(faces);
  return shown(ribbon, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: storm,
    vertexShader: /* glsl */ `
      varying vec3 vWorld; varying float vAcross, vAlong, vArm; ${LIGHTS}
      void main() {
        vec3 way = normalize(vec3(uBeam.x, -DROOP, uBeam.y) * vec3(position.z, 1.0, position.z)), axis = uLamp + way * position.y, side = cross(way, axis - cameraPosition);
        vAcross = position.x * 3.4; vAlong = position.y; vArm = position.z;
        vWorld = axis + side / max(length(side), 1e-3) * vAcross * (0.20 + 0.034 * position.y);
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      precision highp float; varying vec3 vWorld; varying float vAcross, vAlong, vArm; uniform float uTime; ${INDOORS} ${AIR}
      void main() {
        vec2 off = vWorld.xz - uLamp.xz; bool within = dot(off, off) < 10.5;
        if (!within && sheltered(vWorld)) discard;
        vec3 way = normalize(vec3(uBeam.x * vArm, -DROOP, uBeam.y * vArm)), toPoint = vWorld - cameraPosition; float far = max(length(toPoint), 1e-3); vec3 ray = toPoint / far;
        float wide = 0.20 + 0.034 * vAlong, slant = max(length(cross(ray, way)), 0.16), onward = max(-dot(ray, way), 0.0);
        float soft = 0.80 * exp(-vAcross * vAcross) + 0.20 * exp(-abs(vAcross) * 1.5) * smoothstep(3.4, 2.0, abs(vAcross));
        vec2 blown = vec2(${WAY.map((x) => (x * 1.7).toFixed(3)).join(', ')}) * uTime; float gusts = fbm(vec3(vWorld.xz * 0.09 - blown, vWorld.y * 0.22 + uTime * 0.5), 4), sheets = fbm(vec3(vWorld.xz * 0.55 - blown * 4.0, vWorld.y * 0.9 + uTime * 5.0), 3);
        float even = smoothstep(0.10, 0.45, slant), rainy = mix(0.28, mix(1.35, 0.75 + 1.5 * smoothstep(0.25, 0.80, gusts) * (0.5 + 1.0 * sheets), even), smoothstep(9.0, 30.0, dot(off, off)));
        float light = soft * rainy * (0.55 + 2.2 * onward * onward * onward) / (slant * (0.55 + 9.0 * wide)) * exp(-vAlong / 95.0 - far * 0.006) * (1.0 - smoothstep(230.0, ${long.toFixed(1)}, vAlong)) * smoothstep(0.4, 5.0, far);
        gl_FragColor = vec4(vec3(1.0, 0.83, 0.55) * min(light * 1.15, 1.6), 1.0);
      }`,
  }), 7);
}

/** Panes in the rain: beads that cling, drops that slide and leave a trail, and now and then a whole sea. Each drop is a lens that turns the view upside down. */
export const lashed = () => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
  uniforms: storm,
  vertexShader: 'varying vec3 vWorld, vOut; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; vOut = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
  fragmentShader: /* glsl */ `
    precision highp float; varying vec3 vWorld, vOut; ${SWELL} ${AIR}
    float dice(vec2 cell, float k) { return hash31(vec3(cell, k)); }
    /** Which way the water leans, and how much of the pixel it covers. */
    vec3 bead(vec2 a) { float r = length(a); return vec3(a, smoothstep(1.0, 0.82, r)); }
    vec3 over(vec3 low, vec3 top) { return mix(low, top, top.z) * vec3(1.0, 1.0, 0.0) + vec3(0.0, 0.0, max(low.z, top.z)); }
    vec3 clinging(vec2 p, float size, float seed, float share, float pixel) {
      vec2 cell = floor(p / size), q = p / size - cell; float slow = uTime * (0.05 + 0.10 * dice(cell, seed)) + 9.0 * dice(cell, seed + 1.0), turn = floor(slow) + seed, age = fract(slow);
      vec2 spot = 0.32 + 0.36 * vec2(dice(cell, turn + 2.0), dice(cell, turn + 3.0)); float r = (0.07 + 0.22 * pow(dice(cell, turn + 4.0), 2.0)) * smoothstep(0.0, 0.03, age) * smoothstep(1.0, 0.94, age);
      vec2 a = (q - spot) / max(r, 1e-3); float round_ = atan(a.y, a.x); a *= 1.0 + 0.10 * sin(round_ * 2.0 + 6.0 * dice(cell, turn)) + 0.07 * sin(round_ * 3.0 + 9.0 * dice(cell, turn + 6.0));
      a.y *= a.y > 0.0 ? 0.84 : 1.0;
      vec3 water = bead(a); water.z *= step(dice(cell, turn + 5.0), share) * (1.0 - smoothstep(size * 0.10, size * 0.30, pixel));
      return water;
    }
    vec3 sliding(vec2 p, vec2 size, float quick, float seed, float pixel) {
      float column = floor(p.x / size.x), luck = dice(vec2(column, seed), 1.0), fallen = uTime * quick * (0.6 + 0.8 * luck), y = p.y / size.y + fallen + luck * 17.0, row = floor(y), lot = dice(vec2(column, row), seed + 2.0);
      vec2 q = vec2(p.x / size.x - column - 0.5, y - row - 0.5);
      float head = 0.15 * sin(6.2832 * (fallen + lot));
      float drift = (lot - 0.5) * 0.44 + 0.10 * sin(p.y * 34.0 + lot * 6.3) + 0.05 * sin(p.y * 91.0 + lot * 11.0), r = 0.0042 + 0.0044 * lot;
      vec2 a = vec2(q.x - drift, q.y - head) * size / r; a.y *= a.y > 0.0 ? 0.55 : 0.95;
      vec3 water = bead(a); float behind = smoothstep(0.0, 0.03, q.y - head) * smoothstep(0.5, 0.30, q.y);
      float gap = 0.013, n = floor(p.y / gap), left = dice(vec2(column, n), seed + 4.0); vec2 crumb = vec2((q.x - drift) * size.x + 0.0016 * (left - 0.5), p.y - (n + 0.5) * gap) / (r * (0.22 + 0.42 * left));
      vec3 trail = bead(crumb); trail.z *= behind * step(0.25, left);
      float smear = (q.x - drift) * size.x / (r * 0.75); vec3 track = vec3(smear * 0.5, 0.0, 0.30 * smoothstep(1.0, 0.5, abs(smear)) * behind);
      water = over(over(track, trail), water); water.z *= step(0.30, lot) * (1.0 - smoothstep(r * 0.6, r * 1.8, pixel));
      return water;
    }
    void main() {
      vec2 off = vWorld.xz - ${TOWER_AT}; float reach = length(off); vec2 p = vec2(atan(off.y, -off.x) * reach, vWorld.y), pane = vec2(p.x + p.y * 0.16, p.y);
      float pixel = length(fwidth(p)) * 0.7; if (pixel > 0.2) pixel = 0.001;
      float windward = clamp(dot(off / reach, -WAY) * 0.5 + 0.5, 0.0, 1.0), share = 0.35 + 0.45 * windward;
      vec3 water = clinging(p, 0.014, 11.0, share, pixel);
      water = over(water, clinging(p + 3.7, 0.031, 23.0, share, pixel)); water = over(water, clinging(p + 8.1, 0.062, 37.0, share * 0.8, pixel));
      water = over(water, sliding(pane, vec2(0.052, 0.38), 0.34, 41.0, pixel)); water = over(water, sliding(pane + 5.3, vec2(0.083, 0.55), 0.55, 59.0, pixel) * vec3(1.0, 1.0, step(0.25, windward)));

      float film = fbm(vec3(p.x * 5.0 + uTime * 0.5, p.y * 2.2 + uTime * 1.9, 7.0), 4), lane = fbm(vec3(p.x * 16.0, p.y * 1.1 + uTime * 1.6, uTime * 0.3), 3);
      float since = 99.0; for (int k = 0; k < 3; k++) { float past = uFirst - float(k) * ${PERIOD.toFixed(1)} - 0.95; if (past > 0.0 && uCrests[k] > 8.0) since = min(since, past); }
      float up = max(vWorld.y - 1.0, 0.0), slap = exp(-max(since - 0.05 * up, 0.0) * 1.15) * step(0.05 * up, since) * exp(-up * 0.09);

      vec3 ray = normalize(vWorld - cameraPosition), side = vec3(off.y, 0.0, -off.x) / reach, seen = normalize(ray - side * water.x * 0.95 - vec3(0.0, water.y * 0.95, 0.0));
      float rim = length(water.xy), level = smoothstep(-0.30, 0.10, seen.y);
      vec3 below = dimSky(vec3(ray.x, 0.02, ray.z)) * 0.30, inside = mix(below, dimSky(vec3(seen.x, abs(seen.y) + 0.02, seen.z)) * 1.25, level);
      inside *= 1.0 - 0.72 * smoothstep(0.55, 1.0, rim);
      inside += vec3(1.0, 0.86, 0.66) * 0.30 * smoothstep(0.30, 0.05, length(water.xy - vec2(-0.30, 0.42))) + dimSky(vec3(0.0, 1.0, 0.0)) * 0.9 * smoothstep(0.35, 0.0, length(water.xy - vec2(0.25, -0.50)));
      float crossing = exp(-(1.0 - abs(dot(off / reach, uBeam))) * 55.0) * exp(-pow((vWorld.y - uLamp.y) * 1.1, 2.0)); vec3 gold = vec3(1.0, 0.80, 0.48) * crossing;
      inside += beamOn(vWorld + ray * 9.0) * 0.10 + gold * (0.35 + 1.5 * smoothstep(0.75, 0.1, rim));
      float haze = 0.05 + 0.13 * smoothstep(0.42, 0.72, film) * windward, drop = water.z * 0.94;
      vec3 mistLight = dimSky(vec3(ray.x, 0.12, ray.z)) * 1.15 + gold * 1.1;
      float white = clamp(slap * (0.55 + 0.9 * film + 0.5 * lane), 0.0, 0.94), cover = mix(max(drop, haze), 1.0, white);
      vec3 colour = mix(mix(mistLight, inside, water.z), (dimSky(vec3(0.0, 1.0, 0.0)) * 3.2 + dimSky(vec3(-0.75, 0.1, 0.66))) * (0.5 + 0.8 * film), white);
      gl_FragColor = vec4(colour * cover + dimSky(reflect(ray, vOut)) * 0.03, cover);
    }`,
});

/** Everything of the rock and tower is streaming wet, and catches the lamp, the beam and the lightning. */
export const DRENCHED = {
  around: /./,
  /** Stands clear of whatever runs over the rock. */
  bare: /^(galleryiron|chainrust|dinghy|lashing|bulkhead)/,
  uniforms: storm,
  code: `${NOISE}${LIGHTS}${ON_ROCK}${RUNNING}`,
  apply: /* glsl */ `
    { vec3 faced = inverseTransformDirection(normal, viewMatrix), flat_ = inverseTransformDirection(nonPerturbedNormal, viewMatrix), toEye = normalize(cameraPosition - vWorld);
      float level = smoothstep(0.55, 0.95, flat_.y), run = 0.5 + 0.5 * noise3(vec3(vWorld.x * 3.0, vWorld.y * 1.2 + uTime * 2.4, vWorld.z * 3.0));
      float pool = level * smoothstep(0.46, 0.60, fbm(vec3(vWorld.xz * 0.9, 2.0), 4));
      vec2 ripple = vec2(noise3(vec3(vWorld.xz * 17.0, uTime * 5.0)), noise3(vec3(vWorld.zx * 17.0 + 9.0, uTime * 5.0))) - 0.5;
      vec3 sheen = normalize(mix(faced, flat_ + vec3(ripple.x, 0.0, ripple.y) * 0.5, 0.35 + 0.6 * pool));
      vec4 stream = runoff(vWorld.xz); float lying = smoothstep(1.4, 0.5, abs(vWorld.y - rockAt(vWorld.xz))) * step(max(abs(onRock(vWorld.xz).x - 0.5), abs(onRock(vWorld.xz).y - 0.5)), 0.495);
      #ifdef BARE
        lying = 0.0;
      #endif
      float film = lying * smoothstep(0.0015, 0.02, stream.r), quick = length(stream.zw), sheer = smoothstep(0.92, 0.68, flat_.y); vec2 froth_ = vec2(0.0);
      if (film > 0.0 && stream.r < 0.5) {
        vec2 across = normalize(vec2(-flat_.z, flat_.x) + 1e-5);
        float toward = smoothstep(0.35, 0.65, abs(flat_.x) / (abs(flat_.x) + abs(flat_.z) + 1e-4)), wander = 0.16 * (texture2D(uFroth, vWorld.xz * 0.23 + vec2(0.0, vWorld.y * 0.21 + uTime * 0.8)).g - 0.5);
        vec2 veilX = vec2(vWorld.z * 0.40 + wander, vWorld.y * 0.19 + uTime * 0.75), veilZ = vec2(vWorld.x * 0.40 + 0.4 + wander, veilX.y);
        float cover = clamp(stream.g, 0.0, 1.0) * smoothstep(0.002, 0.05, stream.r); vec2 fallX = torn(veilX, vec2(0.0, 0.02)), fallZ = torn(veilZ, vec2(0.0, 0.02)), fineX = texture2D(uFroth, veilX * 2.7 + 0.3).rb, fineZ = texture2D(uFroth, veilZ * 2.7 + 0.3).rb;
        vec2 veil = mix(0.58 * fallZ + 0.42 * fineZ, 0.58 * fallX + 0.42 * fineX, toward); float thread = veil.y, edge = mix(0.70, 0.50, cover);
        froth_ = mix(spume(vWorld.xz, stream, current(vWorld.xz)), vec2(smoothstep(edge - 0.04, edge + 0.11, veil.x) * smoothstep(0.0, 0.12, cover), smoothstep(0.26, 0.70, veil.y)), sheer); froth_.x *= film;
        vec2 braid = vec2(texture2D(uFroth, vWorld.xz * 0.8 - stream.zw * fract(uTime * 0.9) * 0.4).b, texture2D(uFroth, vWorld.zx * 0.8 - stream.wz * fract(uTime * 0.9 + 0.5) * 0.4).b) - 0.5;
        vec3 stir = mix(vec3(braid.x, 0.0, braid.y), vec3(across.x, 0.0, across.y) * (thread - 0.48) * 5.0, sheer) * clamp(0.3 + quick * 0.35, 0.3, 1.2);
        sheen = normalize(mix(sheen, normalize(flat_ + stir), film * 0.85)); pool = max(pool, film * 0.75);
      }
      gl_FragColor.rgb *= mix(0.62, 0.35, pool);
      float slant = 0.03 + 0.97 * pow(1.0 - max(dot(sheen, toEye), 0.0), 5.0);
      vec3 bounced = reflect(-toEye, sheen); bounced.y = abs(bounced.y);
      vec3 toLamp = normalize(uDoorLamp - vWorld), toBeam = normalize(uLamp - vWorld), beam = beamOn(vWorld);
      gl_FragColor.rgb += dimSky(bounced) * slant * mix(0.75, 1.5, pool) * run;
      gl_FragColor.rgb += lanternOn(vWorld) * (2.2 * pow(max(dot(sheen, normalize(toLamp + toEye)), 0.0), 120.0) + 0.6 * pow(max(dot(sheen, normalize(toLamp + toEye)), 0.0), 18.0));
      vec3 lit = dimSky(vec3(0.0, 1.0, 0.0)) * 2.1 + dimSky(vec3(faced.x, 0.15, faced.z)) * 0.7 + beam + lanternOn(vWorld);
      gl_FragColor.rgb = mix(gl_FragColor.rgb, spumeLit(lit * 1.1, froth_, max(faced.y, 0.0)), clamp(froth_.x, 0.0, 1.0) * 0.93);
      gl_FragColor.rgb += beam * (diffuseColor.rgb * max(dot(faced, toBeam), 0.0) * 0.5 + 0.5 * pow(max(dot(sheen, normalize(toBeam + toEye)), 0.0), 60.0));
      gl_FragColor.rgb += uFlash * vec3(0.55, 0.65, 0.9) * pow(max(dot(sheen, normalize(uBolt + toEye)), 0.0), 40.0) * 0.7;
      gl_FragColor.rgb = throughGale(gl_FragColor.rgb, vWorld); }`,
};

/** Laid over everything seen: green water, then dark. */
export function drowning() {
  const uniforms = { uTime: storm.uTime, uUnder: { value: 0 }, uDark: { value: 0 }, uFlash: storm.uFlash };
  const veil = shown(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    transparent: true, depthTest: false, depthWrite: false, uniforms,
    vertexShader: 'varying vec2 vUv; void main() { vUv = position.xy; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec2 vUv; uniform float uTime, uUnder, uDark, uFlash; ${NOISE}
      void main() {
        vec2 p = vUv * vec2(1.7, 1.0); float churn = fbm(vec3(p * 1.6 + vec2(uTime * 1.1, uTime * 0.7), uTime * 0.8), 5);
        float foam = smoothstep(0.50, 0.68, fbm(vec3(p * 3.4 + churn * 1.8 - vec2(uTime * 2.0, uTime * 0.6), uTime * 1.1), 5)), specks = 0.0;
        for (int k = 0; k < 4; k++) { float size = 6.0 + 9.0 * float(k); vec2 q = (p + 0.22 * vec2(churn, foam)) * size + vec2(sin(uTime * 2.0 + float(k)) * 2.0, -uTime * (5.0 + 2.0 * float(k))), cell = floor(q); vec2 d = fract(q) - 0.5 - 0.3 * (vec2(hash31(vec3(cell, 1.0)), hash31(vec3(cell, 2.0))) - 0.5); float r = 0.02 + 0.17 * pow(hash31(vec3(cell, 4.0)), 4.0), reach = length(d) / r, lit = 0.25 + 0.75 * smoothstep(-0.2, 0.9, dot(d / r, vec2(-0.45, 0.8))); specks += smoothstep(1.15, 0.9, reach) * (0.10 + smoothstep(0.35, 1.0, reach) * lit) * hash31(vec3(cell, 7.0)) * smoothstep(0.42, 0.62, churn + 0.25 * foam); }
        vec3 colour = mix(vec3(0.006, 0.022, 0.024), vec3(0.03, 0.085, 0.080), smoothstep(-0.8, 1.0, vUv.y) * churn * 1.7) * (1.0 + 4.0 * uFlash);
        colour += vec3(0.12, 0.17, 0.17) * foam * 0.75 + vec3(0.10, 0.15, 0.15) * specks * 1.3;
        float cover = smoothstep(0.0, 1.0, uUnder * 1.6 - 0.6 * (1.0 - foam) * (1.0 - uUnder));
        gl_FragColor = vec4(mix(colour, vec3(0.0), uDark), max(clamp(cover, 0.0, 1.0) * 0.94, uDark));
      }`,
  }), 1000);
  return { veil, uniforms };
}
