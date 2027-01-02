import * as THREE from 'three';
import { Adrift } from './adrift.js';
import { GravityLever } from './gravity.js';
import { HANDHELD } from './handheld.js';
import { ROOMS } from './layout.js';
import { plainGeometry } from './geometry.js';
import { NOISE } from './glsl.js';
import { cabin } from './screens.js';
import { Weightless } from './weightless.js';

const SUN = new THREE.Vector3(0.8, 0.43, 0.42).normalize();
const PLANET_LIGHT = new THREE.Vector3(0.12, 0.42, 0.9).normalize();
const FAR_LAYER = { depthWrite: false };

const nebula = (stars) =>
  new THREE.ShaderMaterial({
    side: THREE.BackSide,
    ...FAR_LAYER,
    uniforms: { uStars: { value: stars } },
    vertexShader: `varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */ `
      varying vec3 vDir; uniform sampler2D uStars;
      ${NOISE}
      mat3 tilt = mat3(0.36, 0.48, -0.8, -0.8, 0.6, 0.0, 0.48, 0.64, 0.6);
      float starLayer(vec3 d, float scale, float density) {
        vec3 p = d * scale, cell = floor(p);
        float glow = 0.0;
        for (int k = 0; k < 8; k++) {
          vec3 c = cell + vec3(k & 1, (k >> 1) & 1, (k >> 2) & 1);
          float seed = hash31(c + 3.1);
          if (seed > density) continue;
          vec3 offset = vec3(hash31(c + 11.0), hash31(c + 23.0), hash31(c + 37.0));
          float gap = length(cross(d, normalize(c + offset * 0.8 - 0.4)));
          glow += pow(hash31(c + 51.0), 7.0) * exp(-gap * gap * 2.4e6);
        }
        return glow;
      }
      void main() {
        vec3 d = normalize(vDir), g = tilt * d;
        vec2 uv = vec2(atan(g.z, g.x) / 6.2831853 + 0.5, asin(clamp(g.y, -1.0, 1.0)) / 3.14159265 + 0.5);
        vec3 galaxy = pow(textureLod(uStars, uv, 0.0).rgb, vec3(1.6)) * 0.42;
        vec3 warp = vec3(fbm(d * 2.1 + 4.0, 5), fbm(d * 2.1 + 19.0, 5), fbm(d * 2.1 + 41.0, 5));
        float cloud = fbm(d * 2.6 + warp * 2.4, 8);
        float veil = fbm(d * 5.5 + warp * 3.1 + 8.0, 7);
        float dust = fbm(d * 4.0 + warp * 1.7 + 50.0, 7);
        float band = exp(-pow(dot(d, normalize(vec3(-0.25, 0.75, 0.5))) - 0.12, 2.0) * 9.0);
        float body = smoothstep(0.46, 0.86, cloud) * band;
        float cavity = smoothstep(0.38, 0.62, dust);
        vec3 rose = vec3(0.62, 0.13, 0.24), teal = vec3(0.05, 0.3, 0.42), violet = vec3(0.15, 0.09, 0.4), ember = vec3(1.0, 0.45, 0.16);
        vec3 gas = mix(violet, teal, smoothstep(0.3, 0.7, veil)) * body * 1.1;
        gas += mix(rose, ember, smoothstep(0.55, 0.8, veil)) * pow(body, 2.2) * 1.8;
        gas *= mix(1.0, 0.16, cavity);
        gas += vec3(0.0035, 0.004, 0.008);
        float points = starLayer(d, 38.0, 0.22) * 16.0 + starLayer(d, 80.0, 0.2) * 3.0;
        vec3 tone = mix(vec3(1.0, 0.78, 0.6), vec3(0.7, 0.82, 1.0), hash31(floor(d * 60.0)));
        gl_FragColor = vec4(galaxy * mix(1.0, 0.4, cavity * band) + gas * 0.95 + points * tone, 1.0);
      }`,
  });

const planetMaterial = (map) =>
  new THREE.ShaderMaterial({
    ...FAR_LAYER,
    uniforms: { uMap: { value: map }, uTime: { value: 0 }, uLight: { value: PLANET_LIGHT }, uRingNormal: { value: new THREE.Vector3() }, uCentre: { value: new THREE.Vector3() }, uRadius: { value: 1 }, uRing: { value: null } },
    vertexShader: /* glsl */ `
      varying vec3 vNormal; varying vec3 vPosition; varying vec3 vLocal; uniform vec3 uCentre;
      void main() {
        vLocal = position;
        vNormal = normalize(mat3(modelMatrix) * normal);
        vec4 world = modelMatrix * vec4(position, 1.0);
        vPosition = world.xyz;
        gl_Position = projectionMatrix * viewMatrix * world;
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vNormal; varying vec3 vPosition; varying vec3 vLocal;
      uniform sampler2D uMap, uRing; uniform float uTime, uRadius; uniform vec3 uLight, uRingNormal;
      ${NOISE}
      void main() {
        vec3 normal = normalize(vNormal), view = normalize(cameraPosition - vPosition), local = normalize(vLocal);
        float latitude = asin(local.y);
        float jet = 0.012 * sin(latitude * 16.0) + 0.006 * sin(latitude * 41.0);
        vec3 swirl = vec3(noise3(local * 26.0 + uTime * 0.015), noise3(local * 26.0 + 40.0), noise3(local * 58.0 - uTime * 0.02));
        vec2 uv = vec2(atan(local.z, local.x) / 6.2831853 + 0.5 + uTime * (0.0006 + jet * 0.02), latitude / 3.14159265 + 0.5);
        uv += (swirl.xy - 0.5) * vec2(0.0042, 0.0026) + (swirl.z - 0.5) * 0.0012;
        vec3 surface = pow(textureGrad(uMap, uv, dFdx(local.xy) * 0.16, dFdy(local.xy) * 0.16).rgb, vec3(2.2));
        float fine = fbm(vec3(uv.x * 260.0, uv.y * 520.0, uTime * 0.01), 5);
        surface *= 0.78 + 0.44 * fine;
        float tone = dot(surface, vec3(0.3, 0.5, 0.2));
        surface = mix(surface, mix(vec3(0.05, 0.13, 0.30), vec3(1.0, 0.70, 0.42), smoothstep(0.08, 0.62, tone)) * (0.25 + tone * 1.3), 0.72);

        float sun = dot(normal, uLight);
        float day = smoothstep(-0.12, 0.28, sun) * max(sun, 0.0) + 0.05 * smoothstep(-0.25, 0.1, sun);
        float along = dot(-normal, uRingNormal) / dot(uLight, uRingNormal);
        vec3 crossing = normal + uLight * along;
        float reach = length(crossing);
        float band = (reach - 1.32) / (2.35 - 1.32);
        float shade = along > 0.0 && band > 0.0 && band < 1.0 ? texture2D(uRing, vec2(band, 0.5)).a : 0.0;
        day *= 1.0 - 0.82 * shade;

        float rim = pow(1.0 - max(dot(normal, view), 0.0), 3.2);
        vec3 haze = mix(vec3(1.0, 0.42, 0.18), vec3(0.42, 0.66, 1.0), smoothstep(-0.05, 0.35, sun));
        vec3 colour = surface * day * vec3(1.0, 0.95, 0.88) * 2.1 + haze * rim * smoothstep(-0.2, 0.4, sun) * 0.85;
        gl_FragColor = vec4(colour, 1.0);
      }`,
  });

const ringMaterial = (map) =>
  new THREE.ShaderMaterial({
    ...FAR_LAYER,
    transparent: true,
    side: THREE.DoubleSide,
    uniforms: { uMap: { value: map }, uLight: { value: PLANET_LIGHT }, uCentre: { value: new THREE.Vector3() }, uRadius: { value: 1 } },
    vertexShader: `varying vec3 vPosition; varying float vReach; void main() { vReach = length(position.xy); vec4 w = modelMatrix * vec4(position, 1.0); vPosition = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `
      varying vec3 vPosition; varying float vReach;
      uniform sampler2D uMap; uniform vec3 uLight, uCentre; uniform float uRadius;
      ${NOISE}
      void main() {
        vec3 ray = normalize(vPosition - cameraPosition), toCentre = uCentre - cameraPosition;
        float nearest = dot(toCentre, ray);
        float miss = length(toCentre - ray * nearest);
        if (miss < uRadius && length(vPosition - cameraPosition) > nearest) discard;
        float band = (vReach - 1.32) / (2.35 - 1.32);
        vec4 ice = texture2D(uMap, vec2(band, 0.5));
        float grooves = 0.72 + 0.56 * noise3(vec3(band * 420.0, 1.0, 1.0)) * (0.6 + 0.4 * noise3(vec3(band * 1500.0, 3.0, 1.0)));
        vec3 offset = vPosition - uCentre;
        float behind = dot(offset, uLight);
        float shadow = behind < 0.0 ? smoothstep(0.96, 1.03, length(offset - uLight * behind) / uRadius) : 1.0;
        gl_FragColor = vec4(pow(ice.rgb, vec3(1.6)) * vec3(1.05, 0.96, 0.86) * grooves * (0.03 + 1.35 * shadow), ice.a * 0.94);
      }`,
  });

const moonMaterial = (map) =>
  new THREE.ShaderMaterial({
    ...FAR_LAYER,
    uniforms: { uMap: { value: map }, uLight: { value: PLANET_LIGHT } },
    vertexShader: `varying vec3 vNormal; varying vec2 vUv; void main() { vUv = uv; vNormal = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */ `
      varying vec3 vNormal; varying vec2 vUv; uniform sampler2D uMap; uniform vec3 uLight;
      void main() {
        vec2 texel = vec2(1.0 / 2048.0, 1.0 / 1024.0);
        float here = texture2D(uMap, vUv).g;
        float slope = (here - texture2D(uMap, vUv + texel).g) * 1.4;
        float sun = smoothstep(-0.02, 0.3, dot(normalize(vNormal), uLight) + slope);
        gl_FragColor = vec4(pow(texture2D(uMap, vUv).rgb, vec3(2.2)) * vec3(1.0, 0.95, 0.9) * (sun * 1.7 + 0.004), 1.0);
      }`,
  });

const sunMaterial = () =>
  new THREE.ShaderMaterial({
    ...FAR_LAYER,
    transparent: true,
    blending: THREE.AdditiveBlending,
    vertexShader: `varying vec2 vUv; void main() { vUv = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        float r = length(vUv), angle = atan(vUv.y, vUv.x);
        float disc = smoothstep(0.034, 0.028, r) * 60.0;
        float halo = 0.02 / (r * r + 0.004) * 0.22 + exp(-r * 5.0) * 0.5;
        float spikes = pow(abs(cos(angle * 3.0)), 90.0) * exp(-r * 4.5) * 1.2;
        gl_FragColor = vec4(vec3(1.0, 0.9, 0.76) * (disc + (halo + spikes) * smoothstep(1.0, 0.4, r)), 1.0);
      }`,
  });

const rockMaterial = (map) =>
  new THREE.ShaderMaterial({
    uniforms: { uMap: { value: map }, uLight: { value: SUN } },
    vertexShader: `varying vec3 vNormal; varying vec2 vUv; void main() { vUv = uv; mat4 m = modelMatrix * instanceMatrix; vNormal = normalize(mat3(m) * normal); gl_Position = projectionMatrix * viewMatrix * m * vec4(position, 1.0); }`,
    fragmentShader: `varying vec3 vNormal; varying vec2 vUv; uniform sampler2D uMap; uniform vec3 uLight; void main() { float sun = max(dot(normalize(vNormal), normalize(uLight * vec3(0.35, 1.0, 1.0))), 0.0); gl_FragColor = vec4(texture2D(uMap, vUv).rgb * (sun * 1.5 * vec3(1.0, 0.93, 0.84) + vec3(0.012, 0.017, 0.03)), 1.0); }`,
  });

export class Space {
  constructor({ suite, facts, textures, asteroid, interior, sounds }) {
    this.group = new THREE.Group();
    this.afloat = new Weightless();
    this.lever = new GravityLever({ cabin: suite, facts: facts.lever, sounds, onThrow: (on) => this.adrift.weigh(on, this.last ?? 0) });
    this.adrift = new Adrift({ cabin: suite, group: this.group, facts, interior, sounds });
    this.partitions = [this.lever];
    this.sky = new THREE.Group();
    this.group.add(this.sky);
    const dome = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 32, Math.PI / 2, Math.PI), nebula(textures.stars));
    this.dome = dome;
    const direction = new THREE.Vector3(1, 0.06, -0.3).normalize();
    const centre = direction.multiplyScalar(600);
    const radius = 218;
    const system = new THREE.Group();
    system.position.copy(centre);
    system.scale.setScalar(radius);
    system.rotation.set(0.42, 0, 0.3);
    this.planet = new THREE.Mesh(new THREE.SphereGeometry(1, 160, 96), planetMaterial(textures.giant));
    const ringGeometry = new THREE.RingGeometry(1.32, 2.35, 256, 4);
    this.ring = new THREE.Mesh(ringGeometry, ringMaterial(textures.ring));
    this.ring.rotation.x = Math.PI / 2;
    system.add(this.planet, this.ring);
    this.system = system;
    system.updateMatrixWorld(true);
    const { uniforms } = this.planet.material;
    uniforms.uRing.value = textures.ring;
    uniforms.uRingNormal.value.set(0, 1, 0).applyQuaternion(system.quaternion);
    this.ring.material.uniforms.uRadius.value = radius;

    this.moon = new THREE.Mesh(new THREE.SphereGeometry(15, 64, 48), moonMaterial(textures.moon));
    this.ember = new THREE.Mesh(new THREE.SphereGeometry(5.5, 48, 32), moonMaterial(textures.moon));
    this.sun = new THREE.Mesh(new THREE.PlaneGeometry(620, 620), sunMaterial());
    this.sun.position.copy(SUN).multiplyScalar(800);
    this.sun.lookAt(0, 0, 0);
    this.sky.add(dome, this.sun, this.moon, system, this.ember);
    [dome, this.sun, this.moon, this.planet, this.ring, this.ember].forEach((mesh, order) => {
      mesh.renderOrder = -50 + order;
      mesh.frustumCulled = false;
    });

    this.rocks = new THREE.InstancedMesh(plainGeometry(asteroid), rockMaterial(asteroid.material.map), 420);
    this.rocks.frustumCulled = false;
    let seed = 9;
    const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    this.orbits = Array.from({ length: this.rocks.count }, () => {
      const depth = 22 + 260 * random() ** 1.3;
      return {
        position: new THREE.Vector3(10 + depth, -depth * 0.2 - 3 + (random() - 0.5) * depth * 0.1 + (random() - 0.5) * 5, (random() - 0.5) * 2.4 * depth),
        axis: new THREE.Vector3(random() - 0.5, random() - 0.5, random() - 0.5).normalize(),
        spin: 0.02 + random() * 0.1,
        size: 0.12 + 2.6 * random() ** 5 * (depth / 90 + 0.35),
        span: 2.4 * depth,
      };
    });
    this.group.add(this.rocks);
    this.scratch = { matrix: new THREE.Matrix4(), rotation: new THREE.Quaternion(), scale: new THREE.Vector3(), position: new THREE.Vector3() };
  }

  /** What holds someone at `position` afloat, or nothing where they have their weight. */
  weightless(position) {
    return this.lever.on || this.afloat.atDoor(position) ? null : this.afloat;
  }

  /** The nebula is expensive per pixel, so paint it once into a cube and look that up instead. */
  freezeSky(renderer) {
    const scene = new THREE.Scene();
    const full = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 32), this.dome.material);
    scene.add(full);
    const target = new THREE.WebGLCubeRenderTarget(HANDHELD ? 1024 : 2048, { type: THREE.HalfFloatType });
    const camera = new THREE.CubeCamera(1, 2000, target);
    camera.update(renderer, scene);
    this.dome.material = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      ...FAR_LAYER,
      uniforms: { uSky: { value: target.texture } },
      vertexShader: `varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `varying vec3 vDir; uniform samplerCube uSky; void main() { gl_FragColor = vec4(textureCube(uSky, vec3(-vDir.x, vDir.yz)).rgb, 1.0); }`,
    });
  }

  update(time, camera) {
    const delta = Math.min(Math.max(time - (this.last ?? time), 0), 0.1);
    this.last = time;
    this.lever.update(delta);
    this.adrift.update(delta, time, camera, this.weightless(camera));
    Object.assign(cabin, { gravity: this.adrift.pull, on: this.lever.on });
    this.sky.position.copy(camera);
    this.sky.updateMatrixWorld(true);
    this.planet.material.uniforms.uTime.value = time;
    this.ring.material.uniforms.uCentre.value.setFromMatrixPosition(this.system.matrixWorld);
    const drift = 0.35 + time * 0.0016;
    this.moon.position.set(520 * Math.cos(drift * 0.6), 128, 520 * Math.sin(drift * 0.6) - 40);
    this.moon.rotation.y = 2 + time * 0.002;
    this.ember.position.set(420, 58 + 6 * Math.sin(time * 0.004), -330 + time * 0.12);
    const { matrix, rotation, scale, position } = this.scratch;
    this.orbits.forEach((rock, index) => {
      const slide = ((((rock.position.z + time * 0.22 + rock.span / 2) % rock.span) + rock.span) % rock.span) - rock.span / 2;
      position.set(rock.position.x, rock.position.y, slide + ROOMS.space.doorZ);
      rotation.setFromAxisAngle(rock.axis, time * rock.spin + index);
      this.rocks.setMatrixAt(index, matrix.compose(position, rotation, scale.setScalar(rock.size)));
    });
    this.rocks.instanceMatrix.needsUpdate = true;
  }
}
