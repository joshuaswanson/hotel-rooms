import * as THREE from 'three';
import { NOISE } from './glsl.js';

const LAP = 27;
const RADIUS = 39;
const FLAMES = 90;
const SCALE = 4.2;
const MIDDLE = 3.4;
const V = (x, y, z) => new THREE.Vector3(x, y, z);

/** The scanned hide under moon and sunset, with light coming through the wings. */
function hide({ map, normalMap }, light) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { ...light, uMap: { value: map }, uRelief: { value: normalMap }, uFire: { value: 0 }, uMouth: { value: V(0, 0, 0) } },
    vertexShader: /* glsl */ `
      #include <common>
      #include <skinning_pars_vertex>
      attribute vec2 uv2; varying vec2 vUv, vReliefUv; varying vec3 vWorld, vNormal;
      void main() {
        #include <beginnormal_vertex>
        #include <skinbase_vertex>
        #include <skinnormal_vertex>
        #include <begin_vertex>
        #include <skinning_vertex>
        vec4 world = modelMatrix * vec4(transformed, 1.0);
        vUv = uv; vReliefUv = uv2; vWorld = world.xyz; vNormal = mat3(modelMatrix) * objectNormal;
        gl_Position = projectionMatrix * viewMatrix * world;
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv, vReliefUv; varying vec3 vWorld, vNormal;
      uniform sampler2D uMap, uRelief; uniform vec3 uMoon, uSunset, uMouth; uniform float uTime, uFire;
      void main() {
        vec4 skin = texture2D(uMap, vUv);
        if (skin.a < 0.5) discard;
        vec3 view = normalize(cameraPosition - vWorld), normal = normalize(vNormal);
        vec3 px = dFdx(vWorld), py = dFdy(vWorld); vec2 ux = dFdx(vReliefUv), uy = dFdy(vReliefUv);
        vec3 a = cross(py, normal), b = cross(normal, px), along = a * ux.x + b * uy.x, across = a * ux.y + b * uy.y;
        float even = inversesqrt(max(max(dot(along, along), dot(across, across)), 1e-12));
        vec3 bump = texture2D(uRelief, vReliefUv).xyz * 2.0 - 1.0;
        normal = normalize(along * even * bump.x + across * even * bump.y + normal * max(bump.z, 0.2));
        if (dot(normal, view) < 0.0) normal = -normal;
        vec3 paint = pow(skin.rgb, vec3(1.7)) * vec3(1.15, 0.9, 0.8);
        vec3 moon = vec3(0.62, 0.72, 1.0) * 1.7, dusk = vec3(1.0, 0.42, 0.22) * 1.9;
        vec3 light = moon * max(dot(normal, uMoon), 0.0) + dusk * max(dot(normal, uSunset), 0.0) + vec3(0.30, 0.25, 0.42) * (0.65 + 0.35 * normal.y);
        light += (moon * max(dot(-normal, uMoon), 0.0) + dusk * max(dot(-normal, uSunset), 0.0)) * vec3(1.0, 0.5, 0.36) * 1.1;
        light += vec3(1.0, 0.5, 0.18) * uFire * 5.0 / (1.0 + 0.09 * dot(vWorld - uMouth, vWorld - uMouth));
        float shine = pow(max(dot(normal, normalize(uMoon + view)), 0.0), 30.0) + 0.7 * pow(max(dot(normal, normalize(uSunset + view)), 0.0), 20.0);
        float rim = pow(1.0 - max(dot(normal, view), 0.0), 3.0);
        vec3 colour = paint * light + vec3(0.55, 0.6, 0.85) * (shine * 0.16 + rim * 0.05);
        gl_FragColor = vec4(mix(colour, vec3(0.115, 0.075, 0.15), 1.0 - exp(-distance(cameraPosition, vWorld) * 0.0032)), 1.0);
      }`,
  });
}

/** Fire thrown from the jaws: puffs that live for about a second. */
function breath() {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
  geometry.setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSeed', new THREE.InstancedBufferAttribute(Float32Array.from({ length: FLAMES * 4 }, (_, k) => (k % 4 ? Math.random() * 2 - 1 : Math.floor(k / 4) / FLAMES)), 4));
  geometry.instanceCount = FLAMES;
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uFire: { value: 0 }, uMouth: { value: V(0, 0, 0) }, uAim: { value: V(1, 0, 0) } },
    vertexShader: /* glsl */ `
      attribute vec4 aSeed; uniform float uTime; uniform vec3 uMouth, uAim; varying vec2 vUv; varying float vAge, vSeed;
      void main() {
        vAge = fract(aSeed.x + uTime * 0.95); vSeed = aSeed.x * 40.0 + aSeed.y; vUv = position.xy;
        vec3 at = uMouth + uAim * 19.0 * (1.0 - pow(1.0 - vAge, 1.7)) + aSeed.yzw * (0.05 + 2.3 * vAge) + vec3(0.0, 2.2 * vAge * vAge, 0.0);
        vec3 right = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]), up = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
        gl_Position = projectionMatrix * viewMatrix * vec4(at + (right * position.x + up * position.y) * (0.28 + 2.7 * pow(vAge, 0.8)), 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying float vAge, vSeed; uniform float uTime, uFire;
      ${NOISE}
      void main() {
        float lick = fbm(vec3(vUv * 1.7 + vSeed, uTime * 2.4 + vSeed), 4);
        float body = smoothstep(0.95, 0.1, length(vUv) + 1.1 * (lick - 0.42)) * smoothstep(1.0, 0.45, vAge);
        vec3 heat = mix(vec3(1.0, 0.52, 0.16) * 1.1, vec3(1.0, 0.13, 0.015) * 0.6, smoothstep(0.05, 0.75, vAge + 0.3 * (lick - 0.4)));
        gl_FragColor = vec4(heat * body * uFire * 0.42, 1.0);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 5;
  return mesh;
}

const { smoothstep } = THREE.MathUtils;
const between = (x, from, to, ease) => smoothstep(x, from, from + ease) * (1 - smoothstep(x, to - ease, to));

/** Rounds the tower about twice a minute, breathing fire past the window on every other lap. */
export class Dragon {
  constructor({ rig, window, light, onBeat, onRoar }) {
    Object.assign(this, { window, onBeat, onRoar, nearness: 0, fire: 0, lap: 0, last: null, wing: { height: 0, rising: false } });
    const { scene, animations } = rig, bone = (name) => scene.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(name));
    scene.position.y = -MIDDLE;
    this.body = new THREE.Group().add(scene);
    this.body.scale.setScalar(SCALE);
    scene.traverse((node) => {
      if (!node.isMesh) return;
      node.material = this.hide = hide(node.material, light);
      node.frustumCulled = false;
    });
    this.jaw = bone('jaw_01.26_26');
    this.mouth = bone('fireBreath.28_28');
    this.hand = bone('l_hand.75_75');
    this.mixer = new THREE.AnimationMixer(scene);
    this.mixer.clipAction(animations[0]).play();
    this.mixer.update(0);
    this.shut = this.jaw.quaternion.clone();
    this.breath = breath();
    this.group = new THREE.Group().add(this.body, this.breath);
  }

  /** Swings the jaw down about the axis through both cheeks, whichever way its bone happens to lie. */
  gape(angle, cheek) {
    const parent = this.jaw.parent.getWorldQuaternion(new THREE.Quaternion());
    const swing = new THREE.Quaternion().setFromAxisAngle(cheek, angle);
    this.jaw.quaternion.premultiply(parent.clone().invert().multiply(swing).multiply(parent));
  }

  listen() {
    const { wing } = this, height = this.body.worldToLocal(this.hand.getWorldPosition(V(0, 0, 0))).y, rising = height > wing.height;
    if (wing.rising && !rising) this.onBeat?.(this.nearness);
    this.wing = { height, rising };
  }

  update(time) {
    const { body, window } = this;
    const turn = (time / LAP) * Math.PI * 2, phase = turn % (Math.PI * 2);
    const place = (a) => V(window.x - 12.5 - RADIUS + RADIUS * Math.cos(a), window.y + 1.2 + 5.5 * (1 - Math.cos(a)) * 0.5 + 1.4 * Math.sin(2 * a), window.z + RADIUS * 1.15 * Math.sin(a));
    const here = place(turn), ahead = place(turn + 0.03).sub(here).normalize();
    const inward = V(-Math.cos(turn), 0, -Math.sin(turn));
    const up = V(0, 1, 0).addScaledVector(inward, 0.48).normalize(), left = up.clone().cross(ahead).normalize();
    body.position.copy(here);
    body.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(left, ahead.clone().cross(left), ahead));

    const delta = this.last === null ? 0 : Math.min(time - this.last, 0.1);
    this.last = time;
    this.jaw.quaternion.copy(this.shut);
    this.mixer.update(delta);
    const breathing = Math.floor(time / LAP) % 2 === 0;
    const lap = Math.floor(time / LAP);
    if (breathing && phase > 5.2 && this.lap !== lap) (this.lap = lap), this.onRoar?.();
    this.fire = breathing ? between(phase, 5.35, 6.2, 0.12) * (0.85 + 0.15 * Math.sin(time * 31)) : 0;
    body.updateMatrixWorld(true);
    this.gape(breathing ? 0.55 * between(phase, 5.15, 6.27, 0.15) : 0, left);
    this.jaw.updateMatrixWorld(true);
    this.listen();

    const mouth = this.mouth.getWorldPosition(V(0, 0, 0)), { uniforms } = this.breath.material;
    this.hide.uniforms.uFire.value = uniforms.uFire.value = this.fire;
    this.hide.uniforms.uMouth.value.copy(mouth);
    this.breath.visible = this.fire > 0.001;
    uniforms.uTime.value = time;
    uniforms.uMouth.value.copy(mouth);
    uniforms.uAim.value.copy(ahead).addScaledVector(inward, 0.25).normalize();
    this.nearness = Math.exp(-(((here.distanceTo(window) - 12.5) / 9) ** 2));
  }
}
