import * as THREE from 'three';
import { NOISE } from './glsl.js';

const toward = (x, y, z) => new THREE.Vector3(x, y, z).normalize();
export const twilight = { uTime: { value: 0 }, uMoon: { value: toward(-0.93, 0.3, -0.3) }, uSunset: { value: toward(-0.93, 0.03, 0.42) } };

const HAZE = /* glsl */ `
uniform vec3 uMoon, uSunset; uniform float uTime;
${NOISE}
vec3 dusk(vec3 ray) {
  float up = clamp(ray.y, 0.0, 1.0), warm = pow(max(dot(normalize(vec3(ray.x, 0.0, ray.z)), normalize(vec3(uSunset.x, 0.0, uSunset.z))), 0.0), 3.0);
  vec3 low = mix(vec3(0.16, 0.10, 0.24), vec3(0.74, 0.23, 0.12), warm);
  vec3 colour = mix(low, vec3(0.15, 0.075, 0.22), smoothstep(0.0, 0.17, up));
  colour = mix(colour, vec3(0.022, 0.026, 0.09), smoothstep(0.1, 0.62, up));
  return colour + vec3(0.32, 0.36, 0.5) * 0.35 * pow(max(dot(ray, uMoon), 0.0), 26.0);
}
`;

function heaven() {
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: twilight,
    vertexShader: 'varying vec3 vRay; void main() { vRay = position; gl_Position = projectionMatrix * viewMatrix * vec4(position * 100.0 + cameraPosition, 1.0); gl_Position.z = gl_Position.w * 0.99999; }',
    fragmentShader: /* glsl */ `
      varying vec3 vRay; ${HAZE}
      float ridge(float a, float layer) {
        float sum = 0.0, weight = 0.55, q = a * (5.0 + layer * 2.0) + layer * 11.3;
        for (int k = 0; k < 6; k++) { sum += weight * (1.0 - abs(2.0 * noise3(vec3(q, layer * 7.0, 1.5)) - 1.0)); q = q * 2.07 + 3.1; weight *= 0.48; }
        return sum;
      }
      void main() {
        vec3 ray = normalize(vRay);
        if (ray.x > 0.5) discard;
        vec3 colour = dusk(ray);
        float up = ray.y;
        vec3 star = ray * 150.0, cell = floor(star);
        float pick = hash31(cell);
        float gap = length(cross(normalize(cell + 0.5), ray)) * 150.0;
        colour += step(0.965, pick) * smoothstep(0.17, 0.0, gap) * (0.5 + 3.0 * pow(fract(pick * 91.0), 6.0)) * (0.75 + 0.25 * sin(uTime * 3.0 + pick * 700.0)) * smoothstep(0.1, 0.5, up) * vec3(0.85, 0.9, 1.0);

        vec3 east = normalize(cross(vec3(0.0, 1.0, 0.0), uMoon)), north = cross(uMoon, east);
        vec2 disc = vec2(dot(ray, east), dot(ray, north)) / 0.062;
        float face = length(disc);
        if (dot(ray, uMoon) > 0.0) {
          float seas = fbm(vec3(disc * 1.5 + 4.0, 2.0), 5);
          vec3 surface_ = vec3(1.0, 0.95, 0.86) * mix(0.55, 1.25, smoothstep(0.35, 0.6, seas)) * (1.0 - 0.35 * face * face);
          colour = mix(colour, surface_ * 1.7, smoothstep(1.0, 0.98, face));
        }
        float wisps = fbm(vec3(ray.xz / (ray.y + 0.16) * 1.4 + uTime * 0.004, 3.0), 5);
        colour = mix(colour, dusk(vec3(ray.x, 0.03, ray.z)) * 0.7 + vec3(0.06, 0.05, 0.1), smoothstep(0.52, 0.8, wisps) * smoothstep(0.02, 0.16, up) * 0.55);

        float bearing = atan(ray.z, -ray.x);
        for (int k = 3; k >= 0; k--) {
          float layer = float(k), tall = (0.035 + 0.052 * layer) * (0.35 + 0.9 * noise3(vec3(bearing * 2.2 + layer * 5.0, 1.0, 4.0))) ;
          float crest = -0.055 + 0.016 * layer + tall * 1.75 * ridge(bearing, layer);
          float inside = smoothstep(0.0, 0.0016, crest - up);
          float drop = (crest - up) / 0.09;
          float side = ridge(bearing + 0.012, layer) - ridge(bearing - 0.012, layer);
          float rough = fbm(vec3(bearing * 42.0, up * 95.0, layer * 3.0), 4);
          float snow = smoothstep(0.62, 0.05, drop + 0.9 * (rough - 0.4)) * smoothstep(0.02, 0.10, crest);
          vec3 stone = mix(vec3(0.035, 0.03, 0.055), vec3(0.30, 0.30, 0.42), snow) * (0.55 + 0.6 * rough + clamp(side * -1.4, -0.35, 0.7));
          stone += vec3(1.0, 0.38, 0.2) * snow * 0.32 * clamp(side * 2.4, 0.0, 1.0);
          float veil = 0.18 + 0.17 * layer + 0.6 * smoothstep(0.02, -0.07, up);
          colour = mix(colour, mix(stone, dusk(vec3(ray.x, 0.015, ray.z)) * 0.72, clamp(veil, 0.0, 1.0)), inside);
        }
        if (up < 0.0) {
          float away = 60.0 / max(-up, 0.004);
          vec2 p = cameraPosition.xz + ray.xz * away;
          vec3 q = vec3(p * 0.011 + uTime * vec2(0.006, 0.0025), uTime * 0.011);
          float heap = fbm(q, 6), lit = heap - fbm(q + vec3(uSunset.x, uSunset.z, 0.0) * 0.16, 5);
          vec3 cloud = mix(vec3(0.075, 0.06, 0.15), vec3(0.30, 0.25, 0.42), smoothstep(0.3, 0.7, heap));
          cloud += vec3(1.0, 0.40, 0.22) * clamp(0.16 + lit * 2.6, 0.0, 0.8) * 0.75 + vec3(0.5, 0.55, 0.8) * clamp(heap - 0.45, 0.0, 1.0) * 0.4;
          cloud = mix(cloud, dusk(vec3(ray.x, 0.01, ray.z)) * 0.85, 1.0 - exp(-away * 0.0011));
          colour = mix(colour, cloud, smoothstep(0.0, -0.045, up + 0.028 * (heap - 0.5)));
        }
        gl_FragColor = vec4(colour, 1.0);
      }`,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), material);
  dome.frustumCulled = false;
  dome.renderOrder = 4;
  return dome;
}

/** The mountain, from its surveyed heights, with its fine relief in a picture and scanned rock laid over the faces. */
function mountain({ crag, posts: { x: [x0, x1], z: [z0, z1], posts }, relief, cliff }) {
  const heights = new Uint16Array(crag), position = new Float32Array(posts * posts * 3), index = new Uint32Array((posts - 1) ** 2 * 6);
  for (let j = 0, k = 0; j < posts; j++) for (let i = 0; i < posts; i++, k++) {
    position.set([x0 + ((x1 - x0) * i) / (posts - 1), THREE.DataUtils.fromHalfFloat(heights[k]), z0 + ((z1 - z0) * j) / (posts - 1)], 3 * k);
  }
  for (let j = 0, n = 0; j < posts - 1; j++) for (let i = 0; i < posts - 1; i++) {
    const a = j * posts + i;
    index.set([a, a + posts, a + 1, a + 1, a + posts, a + posts + 1], n);
    n += 6;
  }
  const geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(position, 3));
  geometry.setIndex(new THREE.BufferAttribute(index, 1));
  const material = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    transparent: true,
    uniforms: { ...twilight, uRelief: { value: relief }, uCliff: { value: cliff }, uFrom: { value: new THREE.Vector2(x0, z0) }, uSpan: { value: new THREE.Vector2(x1 - x0, z1 - z0) } },
    vertexShader: 'varying vec3 vLocal, vWorld; void main() { vLocal = position; vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }',
    fragmentShader: /* glsl */ `
      varying vec3 vLocal, vWorld; uniform sampler2D uRelief, uCliff; uniform vec2 uFrom, uSpan; ${HAZE}
      vec3 rock(vec3 p, vec3 blend) { return texture2D(uCliff, p.zy).rgb * blend.x + texture2D(uCliff, p.xz).rgb * blend.y + texture2D(uCliff, p.xy).rgb * blend.z; }
      void main() {
        vec2 at = (vLocal.xz - uFrom) / uSpan;
        vec3 relief = texture2D(uRelief, at).rgb, ray = normalize(vWorld - cameraPosition);
        vec3 normal = vec3(relief.x * 2.0 - 1.0, 0.0, relief.y * 2.0 - 1.0);
        normal.y = sqrt(max(1.0 - dot(normal, normal), 0.01));
        normal = normalize(normal);
        vec3 blend = pow(abs(normal), vec3(4.0)); blend /= blend.x + blend.y + blend.z;
        vec3 near = rock(vLocal / 13.0, blend), wide = rock(vLocal / 47.0 + 0.3, blend);
        float grain = dot(near, vec3(0.333)), patchy = fbm(vLocal * 0.16, 4);
        vec3 paint = near * wide * vec3(0.60, 0.66, 0.80) * (0.55 + 0.9 * patchy);
        float ledge = normal.y + 0.35 * (patchy - 0.5) + 0.22 * (0.5 - grain) + 0.0045 * vLocal.y;
        float snow = smoothstep(0.66, 0.80, ledge) * smoothstep(-34.0, -4.0, vLocal.y + 26.0 * (patchy - 0.5));
        paint = mix(paint, vec3(0.62, 0.67, 0.78), snow);
        float open_ = pow(relief.z, 1.5) * 1.75;
        vec3 light = vec3(0.62, 0.72, 1.0) * 0.95 * max(dot(normal, uMoon), 0.0) + vec3(1.0, 0.44, 0.24) * 1.7 * max(dot(normal, normalize(uSunset + vec3(0.0, 0.18, 0.0))), 0.0);
        light = light * smoothstep(0.12, 0.6, relief.z) + vec3(0.27, 0.24, 0.42) * (0.55 + 0.45 * normal.y) * open_ + vec3(0.24, 0.17, 0.24) * max(normal.x, 0.0) * open_;
        vec3 colour = paint * light;
        vec2 border = min(at, 1.0 - at);
        float mist = max(smoothstep(-16.0, -58.0, vLocal.y + 22.0 * (fbm(vec3(vWorld.xz * 0.028 + uTime * 0.02, uTime * 0.015), 5) - 0.5)), smoothstep(0.08, 0.0, min(border.x, border.y)));
        colour = mix(colour, dusk(vec3(ray.x, 0.05, ray.z)) * 0.5 + vec3(0.04, 0.03, 0.08), 0.13 + 0.55 * mist);
        gl_FragColor = vec4(colour, 1.0 - mist);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 4.4;
  return mesh;
}

/** A mountain stronghold with battlements all round and a beacon burning on its highest tower. */
function stronghold() {
  const geometry = new THREE.BufferGeometry(), position = [], normal = [], kind = [], SUNK = 4;
  const put = (shape, part, at = [0, 0, 0]) => {
    const plain = (shape.index ? shape.toNonIndexed() : shape).translate(...at);
    position.push(...plain.attributes.position.array), normal.push(...plain.attributes.normal.array);
    for (let k = 0; k < plain.attributes.position.count; k++) kind.push(part);
  };
  const tower = (x, z, tall, radius) => {
    put(new THREE.CylinderGeometry(radius, radius * 1.18, tall + SUNK, 24), 0, [x, (tall - SUNK) / 2, z]);
    put(new THREE.CylinderGeometry(radius * 1.2, radius, radius * 0.5, 24), 1, [x, tall + radius * 0.25, z]);
    const teeth = Math.round(radius * 3.2);
    for (let k = 0; k < teeth; k++) {
      const a = (k / teeth) * Math.PI * 2, out = radius * 1.08;
      put(new THREE.BoxGeometry(0.7, 1.5, 1.05).rotateY(-a), 1, [x + Math.cos(a) * out, tall + radius * 0.5 + 0.7, z + Math.sin(a) * out]);
    }
  };
  const block = (x, z, wide, deep, tall) => {
    put(new THREE.BoxGeometry(wide, tall + SUNK, deep), 0, [x, (tall - SUNK) / 2, z]);
    put(new THREE.BoxGeometry(wide + 1, 1, deep + 1), 1, [x, tall + 0.4, z]);
    for (const [length, across, turned] of [[wide, deep, false], [deep, wide, true]]) for (const side of [-1, 1]) {
      const teeth = Math.round(length / 2.4);
      for (let k = 0; k <= teeth; k++) {
        const run = (k / teeth - 0.5) * length, off = (side * across) / 2;
        put(new THREE.BoxGeometry(1.2, 1.5, 1.2), 1, turned ? [x + off, tall + 1.6, z + run] : [x + run, tall + 1.6, z + off]);
      }
    }
  };
  block(0, 0, 15, 13, 22), block(-3, 1, 7, 7, 31), block(9, 3, 9, 9, 14);
  block(0, -15, 32, 2.6, 8), block(0, 15, 32, 2.6, 8), block(16, 0, 2.6, 30, 8), block(-16, 0, 2.6, 30, 8);
  for (const [x, z, tall, radius] of [[16, 15, 14, 3], [-16, 15, 17, 3.2], [16, -15, 13, 3], [-16, -15, 15, 3.2], [7.5, -6.5, 27, 2.4], [-8, 7, 36, 2.7], [-7.5, -6.5, 25, 2.2], [16, 0, 12, 2.4], [0, 15, 13, 2.8]]) tower(x, z, tall, radius);
  put(new THREE.ConeGeometry(1.1, 3.4, 9), 2, [-8, 39.4, 7]);
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3));
  geometry.setAttribute('aKind', new THREE.Float32BufferAttribute(kind, 1));
  const material = new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: twilight,
    vertexShader: 'attribute float aKind; varying float vKind; varying vec3 vLocal, vNormal, vWorld; void main() { vKind = aKind; vLocal = position; vNormal = mat3(modelMatrix) * normal; vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }',
    fragmentShader: /* glsl */ `
      varying float vKind; varying vec3 vLocal, vNormal, vWorld; ${HAZE}
      void main() {
        vec3 normal = normalize(vNormal), ray = normalize(vWorld - cameraPosition);
        float rough = fbm(vLocal * vec3(0.5, 0.9, 0.5), 5);
        vec3 paint = mix(vec3(0.17, 0.155, 0.14), vec3(0.40, 0.36, 0.31), rough);
        vec3 light = vec3(0.62, 0.72, 1.0) * 1.2 * max(dot(normal, uMoon), 0.0) + vec3(1.0, 0.42, 0.22) * 1.6 * max(dot(normal, uSunset), 0.0) + vec3(0.18, 0.14, 0.27);
        vec3 colour = paint * light;
        if (vKind < 0.5 && abs(normal.y) < 0.4) {
          vec2 wall = vec2(abs(normal.x) > abs(normal.z) ? vLocal.z : vLocal.x, vLocal.y) / vec2(1.7, 3.1), cell = floor(wall), at = fract(wall) - 0.5;
          float lit = step(0.8, hash31(vec3(cell, 4.0))) * smoothstep(0.17, 0.13, abs(at.x)) * smoothstep(0.24, 0.2, abs(at.y));
          colour += vec3(1.0, 0.56, 0.18) * lit * 1.9 * (0.85 + 0.15 * sin(uTime * 2.0 + cell.x * 9.0));
        }
        if (vKind > 1.5) colour = vec3(1.0, 0.46, 0.12) * (3.0 + sin(uTime * 9.0) + sin(uTime * 13.7));
        colour = mix(colour, dusk(vec3(ray.x, 0.05, ray.z)) * 0.5 + vec3(0.04, 0.03, 0.08), 0.16);
        gl_FragColor = vec4(colour, 1.0);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 4.5;
  return mesh;
}

/** What lies below and beyond the tower: a sea of cloud, peaks, the moon and a stronghold. */
export function heights(window, land) {
  const group = new THREE.Group(), keep = stronghold(), peak = mountain(land);
  keep.position.set(window.x - 128, window.y - 15, window.z + 44);
  keep.rotation.y = 0.5;
  peak.position.copy(keep.position);
  group.add(heaven(), peak, keep);
  return group;
}
