import * as THREE from 'three';
import { meshesOf, plainGeometry } from './geometry.js';

/** The frame is modelled 24 metres from beam to beam, and stands wide enough apart to go round the house. */
const GROWN = 1.12, APART = 24 * GROWN, REACH = 5;
const PAPER = /* glsl */ `
vec3 paper(vec3 way) { return mix(vec3(0.80, 0.83, 0.86), vec3(1.0, 0.90, 0.74), 0.5 + 0.5 * dot(way, normalize(vec3(0.80, 0.60, 0.30)))) * 0.62; }`;

/** The frame outside the windows, the same in every direction until the light swallows it. */
export function lattice(model, light, centre) {
  const group = new THREE.Group(), mesh = meshesOf(model)[0], source = mesh.geometry.attributes.uv1, geometry = plainGeometry(mesh).clone();
  geometry.setAttribute('aLight', source);
  const spots = [];
  for (let i = -REACH; i < REACH; i++) for (let j = -REACH; j < REACH; j++) for (let k = -REACH; k < REACH; k++) {
    const spot = new THREE.Vector3(i + 0.5, j + 0.5, k + 0.5).multiplyScalar(APART);
    if (spot.x > -APART && spot.length() < REACH * APART) spots.push(spot.add(centre));
  }
  spots.sort((a, b) => a.distanceToSquared(centre) - b.distanceToSquared(centre));
  const frames = new THREE.InstancedMesh(geometry, new THREE.ShaderMaterial({
    uniforms: { uLight: { value: light } },
    vertexShader: /* glsl */ `
      attribute vec2 aLight; varying vec2 vLight; varying vec3 vWorld;
      void main() { vLight = vec2(aLight.x, 1.0 - aLight.y); vWorld = (modelMatrix * instanceMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }`,
    fragmentShader: /* glsl */ `
      uniform sampler2D uLight; varying vec2 vLight; varying vec3 vWorld; ${PAPER}
      void main() {
        vec3 way = vWorld - cameraPosition; float away = length(way);
        vec3 stone = vec3(0.72, 0.68, 0.60) * texture2D(uLight, vLight).rgb * 0.42;
        gl_FragColor = vec4(mix(paper(way / away), stone, exp(-pow(away / 78.0, 1.5))), 1.0);
      }`,
  }), spots.length);
  spots.forEach((spot, k) => frames.setMatrixAt(k, new THREE.Matrix4().makeScale(GROWN, GROWN, GROWN).setPosition(spot)));
  frames.frustumCulled = false;
  const sky = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 16), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false,
    vertexShader: 'varying vec3 vWorld; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
    fragmentShader: `varying vec3 vWorld; ${PAPER} void main() { gl_FragColor = vec4(paper(normalize(vWorld - cameraPosition)), 1.0); }`,
  }));
  sky.position.copy(centre);
  sky.renderOrder = -10;
  sky.frustumCulled = false;
  group.add(sky, frames);
  return group;
}

/** A print of the room it hangs in, with itself hanging in it, for ever drawing nearer. */
export class EndlessPrint {
  /** `corners` run bottom left, bottom right, top right, top left as seen from in front. */
  constructor(corners) {
    const [a, b, , d] = corners.map((corner) => new THREE.Vector3(...corner));
    const right = b.clone().sub(a), up = d.clone().sub(a);
    this.wide = right.length(), this.tall = up.length();
    this.centre = a.clone().addScaledVector(right, 0.5).addScaledVector(up, 0.5);
    this.axes = [right.normalize(), up.normalize()];
    this.axes.push(new THREE.Vector3().crossVectors(...this.axes));
    this.target = new THREE.WebGLRenderTarget(1920, Math.round((1920 * this.tall) / this.wide), { type: THREE.HalfFloatType, samples: 4, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    this.target.texture.anisotropy = 8;
    this.uniforms = { uRoom: { value: null }, uTime: { value: 0 }, uLow: { value: new THREE.Vector2(0.4, 0.4) }, uSize: { value: 0.3 } };
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(this.wide, this.tall), new THREE.ShaderMaterial({
      uniforms: this.uniforms,
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        varying vec2 vUv; uniform sampler2D uRoom; uniform float uTime, uSize; uniform vec2 uLow;
        void main() {
          vec2 still = uLow / (1.0 - uSize);
          float zoom = pow(uSize, fract(uTime / 34.0)), shrink = zoom;
          vec2 spot = still + (vUv - still) * zoom;
          for (int k = 0; k < 5; k++) {
            vec2 inner = (spot - uLow) / uSize;
            if (inner.x < 0.0 || inner.y < 0.0 || inner.x > 1.0 || inner.y > 1.0) break;
            spot = inner; shrink /= uSize;
          }
          vec3 room = textureGrad(uRoom, spot, dFdx(vUv) * shrink, dFdy(vUv) * shrink).rgb;
          room /= 1.0 + 0.8 * room;
          float tone = pow(clamp(dot(room, vec3(0.3, 0.55, 0.15)) * 1.75, 0.0, 1.0), 0.62);
          vec2 plate = vUv * vec2(1.5, 1.0) * 150.0;
          float fine = clamp(1.0 - 1.6 * max(fwidth(plate.x), fwidth(plate.y)), 0.0, 1.0);
          float a = abs(fract(plate.x + plate.y) - 0.5) * 2.0, b = abs(fract(plate.x - plate.y) - 0.5) * 2.0;
          float ink = (1.0 - smoothstep(0.0, 0.35, a + tone * 1.5 - 1.0)) + 0.8 * (1.0 - smoothstep(0.0, 0.35, b + tone * 2.2 - 1.0));
          float printed = mix(1.0 - tone, clamp(ink, 0.0, 1.0), 0.55 * fine);
          vec3 colour = mix(vec3(0.80, 0.735, 0.60), vec3(0.055, 0.045, 0.04), clamp(printed, 0.0, 1.0));
          vec2 margin = min(vUv, 1.0 - vUv) * vec2(1.5, 1.0);
          colour = mix(vec3(0.80, 0.735, 0.60), colour, smoothstep(0.018, 0.0205, min(margin.x, margin.y)));
          gl_FragColor = vec4(colour * vec3(0.60, 0.47, 0.33), 1.0);
        }`,
    }));
    this.mesh.position.copy(this.centre);
    this.mesh.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(...this.axes));
  }

  /** Taken from straight in front, so that the print in the print is a smaller print and nothing else. */
  photograph(renderer, scene, back, below) {
    const [, up, out] = this.axes, eye = this.centre.clone().addScaledVector(out, back).addScaledVector(up, -below), share = 0.27;
    const high = this.tall / share;
    const camera = new THREE.PerspectiveCamera();
    const lift = 0.10 * high, wide = (this.wide / share) * 0.5, near = 0.1 / back;
    camera.projectionMatrix.makePerspective(-wide * near, wide * near, (high / 2 + lift) * near, (-high / 2 + lift) * near, 0.1, 900);
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    camera.position.copy(eye);
    camera.quaternion.copy(this.mesh.quaternion);
    camera.updateMatrixWorld(true);
    this.uniforms.uLow.value.set(0.5 - share / 2, (below - lift) / high + 0.5 - share / 2);
    this.uniforms.uSize.value = share;
    this.mesh.visible = false;
    const before = renderer.getRenderTarget();
    renderer.setRenderTarget(this.target);
    renderer.clear();
    renderer.render(scene, camera);
    renderer.setRenderTarget(before);
    this.mesh.visible = true;
    this.uniforms.uRoom.value = this.target.texture;
  }

  update(time) {
    this.uniforms.uTime.value = time;
  }
}
