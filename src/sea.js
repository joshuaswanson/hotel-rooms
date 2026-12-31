import * as THREE from 'three';
import { AIR, DOORWAY, INDOORS, RUNNING, SEA, SWELL, TOWER, WAY, at, storm } from './gale.js';
import { Runoff } from './runoff.js';
import { Waves, froth } from './waves.js';

const RINGS = 520, SPOKES = 720, INNER = 3.4, OUTER = 5200;

/** Rings that widen steadily, so the water is finest at the rock. */
function disc() {
  const points = new Float32Array(RINGS * SPOKES * 3), index = new Uint32Array((RINGS - 1) * SPOKES * 6);
  for (let r = 0, k = 0; r < RINGS; r++) {
    const share = r / (RINGS - 1), radius = INNER + 34 * share + (OUTER - INNER - 34) * share ** 5.5;
    for (let s = 0; s < SPOKES; s++, k += 3) {
      const angle = (s + 0.5 * (r % 2)) / SPOKES * Math.PI * 2;
      points[k] = radius * Math.cos(angle);
      points[k + 2] = radius * Math.sin(angle);
    }
  }
  for (let r = 0, k = 0; r < RINGS - 1; r++) for (let s = 0; s < SPOKES; s++, k += 6) {
    const a = r * SPOKES + s, b = r * SPOKES + (s + 1) % SPOKES;
    index.set([a, b, a + SPOKES, b, b + SPOKES, a + SPOKES], k);
  }
  return new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(points, 3)).setIndex(new THREE.BufferAttribute(index, 1));
}

const TILES = 'uniform sampler2D uShape[3], uTilt[3]; uniform float uSides[3];';

export class Sea {
  constructor(renderer) {
    this.waves = new Waves(renderer, WAY);
    const middle = at(TOWER.u, 0, 0), gate = at(DOORWAY.sill, 0, 0);
    this.froth = storm.uFroth.value = froth(renderer);
    this.runoff = new Runoff(renderer);
    this.material = new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      uniforms: { ...storm, ...this.waves.maps },
      vertexShader: /* glsl */ `
        precision highp float; ${TILES} ${SWELL} ${RUNNING}
        varying vec3 vWorld; varying vec2 vFlat; varying vec4 vMood; varying float vUnder;
        float calm(vec2 xz) { return mix(0.38, 1.0, smoothstep(12.0, 80.0, distance(xz, uShore.xz))); }
        vec3 surface(vec2 xz) {
          float far = distance(xz, cameraPosition.xz), ease = calm(xz); vec3 shift = vec3(0.0);
          shift += textureLod(uShape[0], xz / uSides[0], clamp(log2(far / 260.0), 0.0, 6.0)).xyz * ease;
          shift += textureLod(uShape[1], xz / uSides[1], clamp(log2(far / 55.0), 0.0, 8.0)).xyz * mix(0.55, 1.0, ease);
          shift += textureLod(uShape[2], xz / uSides[2], clamp(log2(far / 11.0), 0.0, 8.0)).xyz;
          return shift;
        }
        void main() {
          vec2 xz = position.xz + vec2(${middle.x.toFixed(3)}, ${middle.z.toFixed(3)});
          vec3 shift = surface(xz); vec2 great = swell(xz);
          float rock = rockAt(xz), film = 0.0, shallow = smoothstep(-9.0, -3.0, rock);
          shift.xz *= 1.0 - 0.8 * shallow;
          float open_ = ${SEA.toFixed(1)} + shift.y + great.x * (1.0 - 0.45 * smoothstep(-6.0, 0.5, rock));
          float over = -30.0; vUnder = 0.0; vec2 place = abs(onRock(xz) - 0.5);
          if (rock > -4.5 && max(place.x, place.y) < 0.495) {
            vec2 lie = laid(xz); film = lie.y; float free = smoothstep(0.1, 1.6, distance(xz, vec2(${gate.x.toFixed(3)}, ${gate.z.toFixed(3)})) - ${DOORWAY.half.toFixed(1)});
            over = lie.x + 0.22 * shift.y * smoothstep(0.3, 1.6, film) * free; shift.xz *= free;
            vUnder = step(cameraPosition.y, rockAt(cameraPosition.xz) + lying(cameraPosition.xz).x);
          }
          float high = max(open_, over);
          vWorld = vec3(xz.x + shift.x, high, xz.y + shift.z);
          vFlat = xz; vMood = vec4(great.y, film, high - rock, step(open_, over));
          gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        precision highp float; ${TILES} ${SWELL} ${AIR} ${INDOORS} ${RUNNING}
        varying vec3 vWorld; varying vec2 vFlat; varying vec4 vMood; varying float vUnder;
        /** Bubbles in a sheet: holes opening in a thinning skin until only threads are left. "cover" is the share left white. */
        float lace(vec2 p, float cover) {
          float skin = 0.62 * texture2D(uFroth, p).r + 0.38 * texture2D(uFroth, p * 0.37 + vec2(0.31, uTime * 0.002)).r, edge = mix(0.92, 0.22, sqrt(clamp(cover, 0.0, 1.0)));
          return smoothstep(edge - 0.02, edge + 0.13, skin) * smoothstep(0.0, 0.12, cover);
        }
        void main() {
          if (sheltered(vWorld)) discard;
          vec3 toEye = cameraPosition - vWorld; float far = length(toEye); toEye /= far;
          vec4 t0 = texture2D(uTilt[0], vFlat / uSides[0]), t1 = texture2D(uTilt[1], vFlat / uSides[1]), t2 = texture2D(uTilt[2], vFlat / uSides[2]);
          float ease = mix(0.38, 1.0, smoothstep(12.0, 80.0, distance(vFlat, uShore.xz))), ashore = smoothstep(0.2, 0.8, vMood.w); vec4 stream = runoff(vFlat);
          if (vMood.w > 0.02 && vUnder < 0.5 && dot(cross(dFdx(vWorld), dFdy(vWorld)), cameraPosition - vWorld) * cross(dFdx(vWorld), dFdy(vWorld)).y < 0.0) discard;
          if (vMood.w > 0.02 && stream.r < 0.045 + 0.05 * texture2D(uFroth, vFlat * 0.7).b) discard;
          vec3 broad = normalize(cross(dFdx(vWorld), dFdy(vWorld)) + vec3(0.0, 1e-9, 0.0)); broad *= sign(broad.y + 1e-6);
          vec2 fine = t1.xy * smoothstep(1500.0, 200.0, far) * 0.55 + t2.xy * smoothstep(320.0, 20.0, far) * 1.15;
          vec2 slope = -broad.xz / max(broad.y, 0.2) * mix(1.0, 0.16, ashore);
          vec2 whole = far > 60.0 || vMood.w < 0.5 ? mix(slope, t0.xy * ease + slope * 0.35, smoothstep(60.0, 260.0, far)) : slope;
          if (ashore > 0.0) {
            whole = mix(whole, leaning(vFlat) * 0.75 + braided(vFlat, stream.zw), ashore); fine *= mix(1.0, 0.5, ashore);
          }
          vec3 normal = normalize(vec3(-(whole.x + fine.x), 1.0, -(whole.y + fine.y)));
          if (dot(normal, toEye) < 0.02) normal = normalize(normal + toEye * (0.04 - dot(normal, toEye)));
          float rough = clamp(0.10 + far * 0.00055, 0.10, 0.42), facing = max(dot(normal, toEye), 0.0);
          float mirror = 0.02 + 0.98 * pow(1.0 - facing, 5.0) / (1.0 + 5.5 * rough);
          vec3 bounced = reflect(-toEye, normal); bounced.y = abs(bounced.y);
          vec3 sky = dimSky(normalize(bounced + vec3(0.0, rough * 0.6, 0.0)));
          float thin = smoothstep(0.0, 5.5, vWorld.y - ${SEA.toFixed(1)}) * (0.35 + 0.65 * vMood.x) + 0.25 * clamp(t0.z, 0.0, 1.0); thin *= 1.0 - 0.85 * smoothstep(0.0, 0.3, vMood.w);
          vec3 ambient = dimSky(vec3(0.0, 1.0, 0.0)) * 2.1 + dimSky(vec3(normal.x, 0.12, normal.z)) * 0.7;
          vec3 beam = beamOn(vWorld) + lanternOn(vWorld);
          vec3 deep = vec3(0.012, 0.040, 0.044), glassy = vec3(0.055, 0.170, 0.150);
          float against = pow(max(dot(toEye.xz, normalize(vec2(0.75, -0.66))) * 0.5 + 0.5, 0.0), 2.0);
          vec3 water = (ambient + beam * 0.35) * (deep + glassy * thin * (0.4 + 0.9 * against));
          vec3 lampRay = normalize(uLamp - vWorld);
          vec3 colour = mix(water, sky, mirror) + beam * pow(max(dot(normal, normalize(lampRay + toEye)), 0.0), 90.0) * 1.6;

          vec2 wind = vec2(dot(vFlat, WAY), dot(vFlat, vec2(-WAY.y, WAY.x)));
          wind.y += 9.0 * (texture2D(uFroth, wind * vec2(0.0021, 0.0047)).g - 0.5);
          float ribbons = texture2D(uFroth, wind * vec2(0.0026, 0.021) - vec2(uTime * 0.004, 0.0)).g * 0.6 + texture2D(uFroth, wind * vec2(0.011, 0.083)).g * 0.4;
          float patchy = texture2D(uFroth, vFlat * 0.0031 + 0.2).g, streaks = smoothstep(0.42, 0.74, ribbons) * 0.36 * smoothstep(0.25, 0.65, patchy);
          float young = clamp(t0.z * ease * 1.3 + t1.z * 0.85 + t2.z * 0.2, 0.0, 1.0), old = clamp(t0.w * ease * 0.9 + t1.w * 0.55, 0.0, 1.0);
          float breaking = smoothstep(0.42, 0.85, vMood.x + 0.5 * (texture2D(uFroth, vFlat * 0.03 + uTime * 0.01).g - 0.5));
          float surf = smoothstep(4.2, 0.2, vMood.z) * 0.85 * (1.0 - vMood.w);
          float cover = max(max(young, old * 0.72), max(max(streaks, breaking), surf));
          vec2 drift = vFlat - WAY * uTime * 0.5;
          float near = lace(drift * 0.11, cover), mid = lace(drift * 0.031 + 0.4, cover), foam = mix(near, mid, smoothstep(12.0, 70.0, far) * 0.75);
          foam = mix(foam, cover * 0.75, smoothstep(140.0, 700.0, far));
          vec2 run = vFlat * 0.19 - WAY * uTime * 0.06;
          vec3 clots = texture2D(uFroth, run).rgb, specks = texture2D(uFroth, run * 3.7 + 0.3).rgb;
          float relief = mix(smoothstep(0.22, 0.86, clots.r * 0.62 + specks.r * 0.38), 0.55, smoothstep(60.0, 400.0, far));
          foam = max(foam, smoothstep(0.55, 1.0, max(young, breaking)) * mix(0.62, 1.0, relief));
          vec2 borne = ashore > 0.0 ? spume(vFlat, stream, current(vFlat)) : vec2(0.0); foam = mix(foam, borne.x, ashore);
          float body = 0.30 + 0.95 * relief, shade = clamp(0.55 + 0.45 * normal.y + 0.25 * dot(normal.xz, -WAY), 0.2, 1.2);
          vec3 white = vec3(0.80, 0.86, 0.87) * (ambient * 1.25 * shade + beam) * body;
          white = mix(white, spumeLit(ambient * 1.1 + beam, borne, normal.y), ashore); colour = mix(colour, (ambient + beam * 0.4) * vec3(0.085, 0.150, 0.148), ashore * smoothstep(0.05, 0.8, stream.g) * 0.55);
          colour = mix(colour, white, clamp(foam, 0.0, 1.0) * 0.93);
          if (dot(broad, toEye) < 0.0) colour = (ambient * 3.0 + beam * 0.3) * mix(vec3(0.05, 0.17, 0.15), vec3(0.016, 0.050, 0.047), clamp(foam, 0.0, 1.0) * (0.4 + 0.6 * relief));
          gl_FragColor = vec4(throughGale(colour, vWorld), 1.0);
        }`,
    });
    this.mesh = new THREE.Mesh(disc(), this.material);
    this.mesh.frustumCulled = false;
  }

  update(time) {
    this.waves.update(time);
    this.runoff.update(time);
  }
}

/** Torn cloud streaming in off the sea, lit from inside by lightning. */
export function heavens() {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: storm,
    vertexShader: 'varying vec3 vRay; void main() { vRay = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
    fragmentShader: /* glsl */ `
      precision highp float; varying vec3 vRay; uniform float uTime, uGlow; ${AIR}
      void main() {
        vec3 ray = normalize(vRay); float up = max(ray.y, 0.0);
        vec2 plane = ray.xz / (up + 0.16) * 1.05 - vec2(${WAY[0]}, ${WAY[1]}) * uTime * 0.035;
        float bend = fbm(vec3(plane * 0.8, uTime * 0.02), 4), low = fbm(vec3(plane * 1.7 + bend * 1.6, uTime * 0.03), 6), rags = fbm(vec3(plane * vec2(3.2, 4.4) - uTime * 0.05 + bend * 2.0, 5.0), 5);
        float thick = smoothstep(0.30, 0.70, low), torn = smoothstep(0.44, 0.66, rags) * smoothstep(0.02, 0.22, up);
        vec3 base = dimSky(ray), colour = base * mix(1.55, 0.50, thick);
        colour = mix(colour, base * 0.55, torn * 0.55);
        float near = max(dot(ray, uBolt), 0.0);
        float billow = 0.15 + 1.7 * smoothstep(0.64, 0.30, low) + 0.5 * (1.0 - rags);
        colour += uGlow * vec3(0.52, 0.60, 0.98) * (0.85 * pow(near, 90.0) + 0.30 * pow(near, 14.0) + 0.05 * pow(near, 3.0)) * billow;
        gl_FragColor = vec4(mix(dimSky(vec3(ray.x, 0.015, ray.z)), colour, smoothstep(0.0, 0.13, ray.y)), 1.0);
      }`,
  }));
  dome.frustumCulled = false;
  dome.renderOrder = -10;
  return dome;
}
