import * as THREE from 'three';
import { hangFrom } from './geometry.js';
import { NOISE } from './glsl.js';
import { ROOMS, WALL_BACK } from './layout.js';

const DOOR_Z = ROOMS.mouse.doorZ;

/** Mouse-house floor plan (out, across, up) to world space. */
const at = (out, across, up) => new THREE.Vector3(WALL_BACK + out, up, DOOR_Z - across);
const outOf = (position) => position.x - WALL_BACK;

const EYE = at(11.2, 1.0, 1.64);
const SPAN = { azimuth: 105, lift: 75 };
export const KITCHEN = { min: [WALL_BACK + 8, -27.5, DOOR_Z - 57.2], max: [WALL_BACK + 100.4, 28.6, DOOR_Z + 52.8] };
const TO_SUN = new THREE.Vector3(0.975, 0.155, -0.125).normalize();
const HOLE = { radius: 1.12, spring: 1.25, out: 7.9 };
const WATCH = at(0.085, -1.55, 2.02);
const WICK = at(3.012, -2.72, 0.36);
const CUP = at(12.55, 4.35, 1.3);

/** The mouse's house stands between the panorama and its near wall. */
const BEHIND = 30;

const PORTRAIT_DISTANCE = 6.833;
const PORTRAIT_TILT = 0.088;
const BLINK_FRAMES = 3;
const CAT_SIZE = 1.14;
const THRESHOLD = 6.9;

const lerp = THREE.MathUtils.lerp;
const clamp = THREE.MathUtils.clamp;
const smooth = (t) => t * t * (3 - 2 * t);
const between = (low, high) => low + (high - low) * Math.random();
const vec = (v) => `vec3(${v.toArray().map((n) => n.toFixed(5)).join(', ')})`;

export const catShade = {
  uCatPlace: { value: new THREE.Vector3(0, -50, 0) },
  uCatRight: { value: new THREE.Vector3(0, 0, 1) },
  uCatToward: { value: new THREE.Vector3(-1, 0, 0) },
  uCatFrame: { value: 5 },
  uCatMask: { value: null },
};

/** How much of the sun the cat blocks at a point. */
export const CAT_SHADOW = /* glsl */ `
uniform vec3 uCatPlace, uCatRight, uCatToward; uniform float uCatFrame; uniform sampler2D uCatMask;
float catShadow(vec3 p) {
  vec3 toSun = ${vec(TO_SUN)};
  float reach = dot(uCatPlace - p, uCatToward) / dot(toSun, uCatToward);
  if (reach < 0.0) return 0.0;
  vec3 hit = p + toSun * reach - uCatPlace;
  vec2 uv = vec2(dot(hit, uCatRight), hit.y) / uCatFrame + 0.5;
  float blur = 0.004 + 0.0016 * reach, sum = 0.0;
  for (int k = 0; k < 6; k++) {
    float turn = float(k) * 2.4;
    vec2 tap = uv + blur * sqrt(float(k) / 5.0) * vec2(cos(turn), sin(turn));
    if (tap.x > 0.0 && tap.x < 1.0 && tap.y < 1.0) sum += texture2D(uCatMask, vec2(tap.x, max(tap.y, 0.02))).r;
  }
  return sum / 6.0;
}
`;

const UNFOLD = 'vec3 unfold(vec3 e) { e = min(e, 0.93); return e / (1.0 - e); }';

const SUNBEAM = /* glsl */ `
float throughHole(vec3 p) {
  vec3 toSun = ${vec(TO_SUN)};
  vec3 hit = p + toSun * ((${(WALL_BACK + HOLE.out).toFixed(3)} - p.x) / toSun.x);
  float across = hit.z - ${DOOR_Z.toFixed(1)}, high = hit.y - ${HOLE.spring.toFixed(2)};
  float edge = high > 0.0 ? length(vec2(across, high)) : abs(across);
  return smoothstep(${HOLE.radius.toFixed(2)}, ${(HOLE.radius - 0.1).toFixed(2)}, edge) * step(0.0, hit.y);
}
`;

function panorama(texture) {
  const low = new THREE.Vector3(...KITCHEN.min).setX(KITCHEN.min[0] - BEHIND);
  const high = new THREE.Vector3(...KITCHEN.max);
  const size = high.clone().sub(low);
  const geometry = new THREE.BoxGeometry(size.x, size.y, size.z).translate(...low.add(high).multiplyScalar(0.5).toArray());
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    uniforms: { uView: { value: texture }, uGain: { value: 1.0 } },
    vertexShader: 'varying vec3 vWorld; void main() { vWorld = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; uniform sampler2D uView; uniform float uGain;
      ${UNFOLD}
      void main() {
        vec3 ray = normalize(vWorld - ${vec(EYE)});
        float turn = degrees(atan(ray.z, ray.x)), lift = degrees(asin(ray.y));
        vec2 uv = vec2(0.5 + turn / ${(2 * SPAN.azimuth).toFixed(1)}, 0.5 + lift / ${(2 * SPAN.lift).toFixed(1)});
        gl_FragColor = vec4(unfold(texture2D(uView, clamp(uv, 0.001, 0.999)).rgb) * uGain, 1.0);
        float front = ${KITCHEN.min[0].toFixed(2)};
        vec3 crossing = mix(cameraPosition, vWorld, clamp((front - cameraPosition.x) / (vWorld.x - cameraPosition.x), 0.0, 1.0));
        bool indoors = abs(crossing.z - ${DOOR_Z.toFixed(1)}) < 3.5 && crossing.y < 3.5;
        if (vWorld.x < front && (cameraPosition.x < front || indoors)) gl_FragColor.rgb = vec3(0.0);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  return mesh;
}

/** The portrait pushed back into relief along the rays it was photographed on. */
function reliefGeometry(relief, { frame, near, far }) {
  const size = relief.image.width;
  const context = Object.assign(document.createElement('canvas'), { width: size, height: size }).getContext('2d', { willReadFrequently: true });
  context.drawImage(relief.image, 0, 0);
  const pixels = context.getImageData(0, 0, size, size).data;
  const geometry = new THREE.PlaneGeometry(frame, frame, 150, 150);
  const { position, uv } = geometry.attributes;
  for (let k = 0; k < position.count; k++) {
    const column = Math.round(uv.getX(k) * (size - 1));
    const row = Math.round(uv.getY(k) * (size - 1));
    const depth = near + ((far - near) * pixels[(row * size + column) * 4]) / 255;
    const spread = depth / PORTRAIT_DISTANCE;
    position.setXYZ(k, position.getX(k) * spread, position.getY(k) * spread, PORTRAIT_DISTANCE - depth);
  }
  return geometry;
}

const rect = ([x0, y0, x1, y1]) => new THREE.Vector4(x0, y0, x1, y1);

class Cat {
  constructor({ textures, facts, onMood }) {
    this.onMood = onMood;
    this.frame = facts.frame;
    this.eyes = facts.eyes.map(([across, up]) => new THREE.Vector3(-across * facts.frame, up * facts.frame, 0.55));
    this.uniforms = {
      uCat: { value: textures.cat }, uBlinks: { value: textures.catBlink }, uEyes: { value: textures.catEyes }, uEars: { value: textures.catEars },
      uEyeRect: { value: rect(facts.regions.blink1) }, uLeftRect: { value: rect(facts.regions.left1) }, uRightRect: { value: rect(facts.regions.right1) },
      uBlink: { value: 0 }, uTwitch: { value: new THREE.Vector2() }, uGaze: { value: new THREE.Vector3(0, 0, 1) }, uPupil: { value: 0.4 }, uGain: { value: 1 },
    };
    const material = new THREE.ShaderMaterial({
      transparent: true,
      blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneMinusSrcAlphaFactor,
      uniforms: this.uniforms,
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec2 vUv;
        uniform sampler2D uCat, uBlinks, uEyes, uEars; uniform vec4 uEyeRect, uLeftRect, uRightRect;
        uniform float uBlink, uPupil, uGain; uniform vec2 uTwitch; uniform vec3 uGaze;
        ${UNFOLD} ${NOISE}
        vec2 within(vec4 area) { return (vUv - area.xy) / (area.zw - area.xy); }
        float inside(vec2 t) { vec2 edge = min(t, 1.0 - t); return smoothstep(0.0, 0.04, min(edge.x, edge.y)); }
        vec4 stacked(sampler2D sheet, vec2 t, float row, float rows) { return texture2D(sheet, vec2(t.x, (rows - 1.0 - row + clamp(t.y, 0.002, 0.998)) / rows)); }
        vec4 lit(vec4 texel) { return vec4(unfold(texel.rgb), texel.a); }

        vec3 eyeColour(vec2 facing, vec3 light_) {
          vec3 n = vec3(facing, sqrt(max(1.0 - dot(facing, facing), 0.0)));
          vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), uGaze)), above = cross(uGaze, side);
          vec2 p = vec2(dot(n, side), dot(n, above));
          float r = length(p), turn = atan(p.y, p.x);
          float fibre = noise3(vec3(cos(turn) * 9.0, sin(turn) * 9.0, r * 5.0)) * 0.6 + noise3(vec3(cos(turn) * 26.0, sin(turn) * 26.0, r * 9.0)) * 0.4;
          vec3 iris = mix(vec3(0.42, 0.62, 0.16), vec3(0.86, 0.50, 0.08), smoothstep(0.18, 0.66, r + (fibre - 0.5) * 0.25));
          iris *= 0.62 + 0.75 * fibre;
          iris *= 1.0 - 0.9 * smoothstep(0.70, 0.86, r);
          vec3 white = vec3(0.30, 0.22, 0.17);
          vec3 colour = mix(iris, white, smoothstep(0.88, 0.94, r));
          float wide = mix(0.045, 0.40, uPupil), tall = mix(0.60, 0.52, uPupil);
          float slit = abs(p.x) - wide * max(1.0 - pow(abs(p.y) / tall, mix(1.7, 2.0, uPupil)), 0.0);
          colour *= mix(0.012, 1.0, smoothstep(-0.012, 0.022, abs(p.y) > tall ? 1.0 : slit));
          colour *= light_ * 1.45 * (0.72 + 0.5 * smoothstep(0.3, -0.5, n.y));
          vec2 glint = (n.xy - vec2(-0.26, 0.34)) * vec2(1.0, 0.8);
          float pane = smoothstep(0.115, 0.095, abs(glint.x)) * smoothstep(0.115, 0.095, abs(glint.y));
          pane *= smoothstep(0.006, 0.016, abs(glint.x)) * smoothstep(0.006, 0.016, abs(glint.y));
          float sheen = pow(max(1.0 - n.z, 0.0), 2.5);
          return colour + light_ * (1.7 * pane + 0.16 * sheen + 0.10 * smoothstep(-0.2, -0.75, n.y));
        }

        vec4 look(float index, vec2 t, float weight) {
          vec4 fur = index < 0.5 ? lit(texture2D(uCat, vUv)) : mix(lit(texture2D(uCat, vUv)), lit(stacked(uBlinks, t, index - 1.0, 3.0)), weight);
          vec3 chart = stacked(uEyes, t, index, 4.0).rgb;
          float eye = smoothstep(0.35, 0.75, chart.b) * step(0.001, weight);
          if (eye > 0.0) fur.rgb = mix(fur.rgb, eyeColour(vec2(1.0 - chart.r * 2.0, chart.g * 2.0 - 1.0), fur.rgb), eye);
          return fur;
        }

        void main() {
          vec4 cat = lit(texture2D(uCat, vUv));
          vec2 t = within(uEyeRect);
          float weight = inside(t);
          if (weight > 0.0) cat = mix(look(floor(uBlink), t, weight), look(min(floor(uBlink) + 1.0, 3.0), t, weight), fract(uBlink));
          for (int side = 0; side < 2; side++) {
            float turn = side == 0 ? uTwitch.x : uTwitch.y;
            vec2 e = within(side == 0 ? uLeftRect : uRightRect);
            float here = inside(e);
            if (turn <= 0.0 || here <= 0.0) continue;
            float row = side == 0 ? 0.0 : 2.0;
            vec4 first = lit(stacked(uEars, e, row, 4.0)), second = lit(stacked(uEars, e, row + 1.0, 4.0));
            vec4 flicked = turn < 1.0 ? mix(cat, first, turn) : mix(first, second, min(turn - 1.0, 1.0));
            cat = mix(cat, flicked, here);
          }
          if (cat.a < 0.01) discard;
          cat.rgb = pow(max(mix(vec3(dot(cat.rgb, vec3(0.3, 0.6, 0.1))), cat.rgb, 1.0), 0.0), vec3(1.12)) * 0.85;
          gl_FragColor = vec4(cat.rgb * uGain, 1.0) * cat.a;
        }`,
    });
    this.body = new THREE.Mesh(reliefGeometry(textures.catRelief, facts), material);
    this.body.rotation.x = -PORTRAIT_TILT;
    this.body.renderOrder = 6;
    this.body.frustumCulled = false;
    this.root = new THREE.Group();
    this.root.add(this.body);
    this.root.scale.setScalar(CAT_SIZE);
    catShade.uCatMask.value = textures.catShadow;
    catShade.uCatFrame.value = facts.frame * CAT_SIZE;
    this.gaze = new THREE.Vector3(0, 0, 1);
    this.blink = { start: 1e9, slow: false };
    this.flick = { start: -9, side: 0 };
    this.visits = 0;
    this.rest(4);
  }

  rest(seconds) {
    this.act = null;
    this.wait = seconds;
    this.root.visible = false;
    catShade.uCatPlace.value.set(0, -50, 0);
  }

  begin(kind) {
    this.visits++;
    this.act = { kind, age: 0, shown: 0, target: 0, leaving: false, stay: kind === 'face' ? between(9, 14) : between(13, 21) };
    this.root.visible = true;
    this.blink.start = 1e9;
    this.nextBlink = kind === 'face' ? 2.6 : 5;
    this.nextFlick = 1.1;
    this.turn = 0;
    this.onMood(kind);
  }

  /** Put the cat straight into the middle of an act. */
  hold(kind) {
    this.begin(kind);
    Object.assign(this.act, { shown: 1, target: 1, age: 6, stay: 1e9 });
    this.nextBlink = this.nextFlick = 9;
  }

  choose(player) {
    const out = outOf(player);
    if (out > 6.2) return null;
    return this.visits > 0 && Math.random() < 0.62 && out < 5.2 ? 'face' : 'peek';
  }

  update(delta, player, time) {
    if (!this.act) {
      this.wait -= delta;
      const kind = this.wait <= 0 && this.choose(player);
      if (kind) this.begin(kind);
      return;
    }
    const { act } = this;
    act.age += delta;
    const out = outOf(player);
    const alarmed = act.kind === 'face' ? out > 5.6 : out > THRESHOLD;
    if (!act.leaving && (alarmed || act.age > act.stay)) Object.assign(act, { leaving: true, hurry: alarmed });
    if (act.kind === 'peek') {
      act.target = act.leaving ? 0 : act.age < 1.2 ? 0.36 * smooth(act.age / 1.2) : act.age < 3.4 ? 0.36 : 0.36 + 0.64 * smooth(clamp((act.age - 3.4) / 2.6, 0, 1));
    } else act.target = act.leaving ? 0 : smooth(clamp(act.age / 2.2, 0, 1));
    const rate = act.leaving ? (act.hurry ? 7 : 1.7) : 9;
    act.shown += (act.target - act.shown) * (1 - Math.exp(-delta * rate));
    if (act.leaving && act.shown < 0.012) return this.rest(act.hurry ? between(5, 9) : between(9, 20));
    this.pose(delta, player, time);
    this.fidget(delta, act.age);
  }

  pose(delta, player, time) {
    const { act, root } = this;
    const breath = 0.012 * Math.sin(time * 1.7);
    if (act.kind === 'peek') root.position.copy(at(16, 1, lerp(-3.75, -0.4, act.shown) + breath));
    else root.position.copy(at(9.25 + 0.25 * (1 - act.shown), lerp(-4.6, 0.02, act.shown), 1.02 + breath));
    const dx = player.x - root.position.x;
    const dz = player.z - root.position.z;
    const aside = Math.atan2(dz, -dx);
    this.turn += (clamp(aside * 0.62, -0.7, 0.7) - this.turn) * (1 - Math.exp(-delta * 2.2));
    root.rotation.y = -Math.PI / 2 + this.turn;
    root.updateMatrixWorld(true);
    const towards = root.worldToLocal(player.clone()).sub(this.eyes[0].clone().lerp(this.eyes[1], 0.5)).normalize();
    towards.x = clamp(towards.x, -0.42, 0.42);
    towards.y = clamp(towards.y, -0.3, 0.34);
    this.gaze.lerp(towards, 1 - Math.exp(-delta * 9)).normalize();
    this.uniforms.uGaze.value.copy(this.gaze);
    const interest = act.kind === 'face' ? 0.85 : 0.32;
    this.uniforms.uPupil.value += (interest + 0.08 * Math.sin(time * 0.6) - this.uniforms.uPupil.value) * (1 - Math.exp(-delta * 1.4));
    catShade.uCatPlace.value.copy(root.position);
    catShade.uCatRight.value.set(1, 0, 0).applyQuaternion(root.quaternion);
    catShade.uCatToward.value.set(0, 0, 1).applyQuaternion(root.quaternion);
  }

  fidget(delta, age) {
    const { blink, flick } = this;
    if (age > this.nextBlink) {
      Object.assign(blink, { start: age, slow: Math.random() < 0.6 });
      this.nextBlink = age + (blink.slow ? between(4, 8) : between(2, 5));
    }
    const pace = blink.slow ? [0.55, 0.45, 0.8] : [0.08, 0.04, 0.12];
    const since = age - blink.start;
    let shut = 0;
    if (since >= 0) {
      if (since < pace[0]) shut = smooth(since / pace[0]);
      else if (since < pace[0] + pace[1]) shut = 1;
      else shut = 1 - smooth(clamp((since - pace[0] - pace[1]) / pace[2], 0, 1));
    }
    this.uniforms.uBlink.value = Math.min(shut * BLINK_FRAMES, BLINK_FRAMES - 0.001);

    if (age > this.nextFlick) {
      Object.assign(flick, { start: age, side: Math.random() < 0.5 ? 0 : 1 });
      this.nextFlick = age + between(1.6, 5);
    }
    const swing = age - flick.start;
    const turned = swing < 0.09 ? swing / 0.09 : swing < 0.16 ? 1 : swing < 0.4 ? 1 - smooth((swing - 0.16) / 0.24) : 0;
    this.uniforms.uTwitch.value.set(flick.side === 0 ? turned * 2 : 0, flick.side === 1 ? turned * 2 : 0);
  }

  get purr() {
    return this.act?.kind === 'face' && !this.act.leaving ? this.act.shown : 0;
  }
}

function motes(count) {
  const geometry = new THREE.BufferGeometry();
  const seeds = Float32Array.from({ length: count * 4 }, Math.random);
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
  geometry.setAttribute('aSeed', new THREE.BufferAttribute(seeds, 4));
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { ...catShade, uTime: { value: 0 }, uPixels: { value: 900 } },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uTime, uPixels; varying float vGlow;
      ${CAT_SHADOW} ${SUNBEAM}
      void main() {
        vec3 size = vec3(12.6, 3.1, 7.6);
        vec3 p = aSeed.xyz * size;
        p.y -= uTime * (0.008 + 0.014 * aSeed.w);
        p += 0.22 * vec3(sin(uTime * 0.13 + aSeed.w * 40.0), sin(uTime * 0.17 + aSeed.x * 50.0), cos(uTime * 0.11 + aSeed.y * 60.0));
        p = mod(p, size) + vec3(${(WALL_BACK + 0.2).toFixed(2)}, 0.05, ${(DOOR_Z - 4.4).toFixed(2)});
        float outside = step(${(WALL_BACK + 8.2).toFixed(2)}, p.x);
        float sunlit = mix(throughHole(p), 0.8, outside) * (1.0 - catShadow(p));
        vec4 view = viewMatrix * vec4(p, 1.0);
        float shimmer = 0.45 + 0.55 * sin(uTime * (0.7 + 1.6 * aSeed.w) + aSeed.z * 70.0);
        vGlow = sunlit * shimmer * smoothstep(0.25, 0.8, -view.z) * (0.4 + aSeed.w);
        gl_PointSize = max(uPixels * (0.0022 + 0.0034 * aSeed.w * aSeed.w) / -view.z, 1.2);
        gl_Position = projectionMatrix * view;
      }`,
    fragmentShader: /* glsl */ `
      varying float vGlow;
      void main() {
        float soft = max(1.0 - length(gl_PointCoord - 0.5) * 2.0, 0.0);
        gl_FragColor = vec4(vec3(1.0, 0.84, 0.62) * vGlow * soft * 3.0, 1.0);
      }`,
  });
  const points = new THREE.Points(geometry, material);
  points.frustumCulled = false;
  points.renderOrder = 8;
  return points;
}

/** The slab of lit air between the mousehole and the back wall. */
function sunbeam() {
  const outline = [[-HOLE.radius, 0.02]];
  for (let k = 0; k <= 24; k++) outline.push([-HOLE.radius * Math.cos((k / 24) * Math.PI), HOLE.spring + HOLE.radius * Math.sin((k / 24) * Math.PI)]);
  outline.push([HOLE.radius, 0.02]);
  const rows = 16;
  const positions = [];
  const index = [];
  for (let row = 0; row <= rows; row++) {
    const out = lerp(HOLE.out - 0.75, 0.1, row / rows);
    const travel = (HOLE.out - out) / TO_SUN.x;
    for (const [across, up] of outline) positions.push(WALL_BACK + out, Math.max(up - travel * TO_SUN.y, 0.03), DOOR_Z + across - travel * TO_SUN.z);
  }
  const width = outline.length;
  for (let row = 0; row < rows; row++) for (let k = 0; k < width; k++) {
    const [a, b] = [row * width + k, row * width + ((k + 1) % width)];
    index.push(a, b, a + width, b, b + width, a + width);
  }
  for (let k = 1; k < width - 1; k++) index.push(rows * width, rows * width + k, rows * width + k + 1);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(index);
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.BackSide,
    blending: THREE.AdditiveBlending,
    uniforms: { ...catShade, uTime: { value: 0 } },
    vertexShader: 'varying vec3 vWorld; void main() { vWorld = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      varying vec3 vWorld; uniform float uTime;
      ${CAT_SHADOW} ${SUNBEAM} ${NOISE}
      void main() {
        vec3 ray = vWorld - cameraPosition;
        float far = length(ray), sum = 0.0;
        ray /= far;
        float stride_ = min(far, 7.0) / 14.0;
        for (int k = 0; k < 14; k++) {
          vec3 p = vWorld - ray * stride_ * (float(k) + 0.5);
          if (p.x > ${(WALL_BACK + 8).toFixed(2)}) continue;
          float haze = 0.55 + 0.9 * noise3(p * vec3(0.9, 1.6, 1.6) + vec3(0.0, -uTime * 0.05, uTime * 0.03));
          sum += throughHole(p) * haze * (k % 2 == 0 ? 1.0 - catShadow(p) : 1.0 - catShadow(p + ray * stride_ * 0.5));
        }
        gl_FragColor = vec4(vec3(1.0, 0.80, 0.55) * sum * stride_ * mix(0.006, 0.055, pow(max(dot(ray, ${vec(TO_SUN)}), 0.0), 2.0)), 1.0);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 7;
  return mesh;
}

export function steam(where = CUP, size = 1, tint = new THREE.Color(1.1, 1.02, 0.91)) {
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 }, uTint: { value: tint }, uFade: { value: 1 } },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        vec3 base = modelMatrix[3].xyz;
        vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cameraPosition - base));
        gl_Position = projectionMatrix * viewMatrix * vec4(base + side * position.x + vec3(0.0, position.y, 0.0), 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; uniform float uTime, uFade; uniform vec3 uTint;
      ${NOISE}
      void main() {
        float up = vUv.y;
        float drift = (fbm(vec3(up * 2.2 - uTime * 0.22, uTime * 0.09, 2.0), 3) - 0.45) * up * 1.1;
        float x = (vUv.x - 0.5 - drift) / (0.16 + 0.2 * up);
        float curl = fbm(vec3(x * 1.4 + drift * 2.0, up * 3.6 - uTime * 0.42, uTime * 0.13), 4);
        float wisp = smoothstep(0.42, 0.66, curl) * exp(-x * x * 1.6) * smoothstep(0.0, 0.12, up) * smoothstep(1.0, 0.25, up);
        gl_FragColor = vec4(uTint, wisp * 0.34 * uFade);
      }`,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2.4 * size, 2.9 * size).translate(0, 1.45 * size, 0), material);
  mesh.position.copy(where);
  mesh.frustumCulled = false;
  mesh.renderOrder = 9;
  return mesh;
}

/** The mouse's house and everything beyond its front door. */
export class Kitchen {
  constructor({ house, shelf, textures, facts, onMood, onTick }) {
    this.group = new THREE.Group();
    this.onTick = onTick;
    this.cat = new Cat({ textures, facts, onMood });
    this.motes = motes(1500);
    this.beam = sunbeam();
    this.steam = steam();
    this.group.add(shelf, panorama(textures.kitchenView), this.cat.root, this.motes, this.beam, this.steam);
    this.hands = Object.fromEntries(['hour', 'minute', 'second'].map((name) => [name, hangFrom(house.getObjectByName(`watch_${name}`), WATCH)]));
    this.flame = hangFrom(house.getObjectByName('tealight'), WICK);
    this.bulbs = new Map();
    house.traverse((node) => {
      const material = node.isMesh && node.material;
      if (material && material.name.startsWith('fairy_') && !material.name.includes('cable')) this.bulbs.set(material, material.emissiveIntensity);
    });
    this.last = null;
    this.second = -1;
  }

  resize(height, fov) {
    this.motes.material.uniforms.uPixels.value = height / (2 * Math.tan(THREE.MathUtils.degToRad(fov / 2)));
  }

  update(time, eye) {
    const delta = this.last === null ? 0 : clamp(time - this.last, 0, 0.1);
    this.last = time;
    for (const part of [this.motes, this.beam, this.steam]) part.material.uniforms.uTime.value = time;
    this.cat.update(delta, eye, time);
    this.keepTime(eye);
    this.flame.rotation.set(0.035 * Math.sin(time * 2.9) * Math.sin(time * 1.1), 0, 0.045 * Math.sin(time * 2.3 + 1) * Math.sin(time * 1.3));
    this.flame.scale.set(1, 1 + 0.025 * Math.sin(time * 5.1) * Math.sin(time * 1.7), 1);
    let k = 0;
    for (const [material, power] of this.bulbs) {
      const colourful = material.name !== 'fairy_warm';
      material.emissiveIntensity = power * (colourful ? 0.62 + 0.38 * Math.sin(time * 1.1 + 2.1 * k) : 1 + 0.03 * Math.sin(time * 2.7));
      k++;
    }
  }

  keepTime(eye) {
    const now = new Date();
    const seconds = now.getSeconds();
    const settle = now.getMilliseconds() / 1000;
    const spring = 1 - Math.exp(-settle * 26) * Math.cos(settle * 60);
    const minutes = now.getMinutes() + seconds / 60;
    this.hands.second.rotation.x = -((seconds - 1 + spring) / 60) * 2 * Math.PI;
    this.hands.minute.rotation.x = -(minutes / 60) * 2 * Math.PI;
    this.hands.hour.rotation.x = -(((now.getHours() % 12) + minutes / 60) / 12) * 2 * Math.PI;
    if (seconds !== this.second) {
      this.second = seconds;
      this.onTick(1 / (1 + 0.35 * eye.distanceToSquared(WATCH)), seconds % 2);
    }
  }
}
