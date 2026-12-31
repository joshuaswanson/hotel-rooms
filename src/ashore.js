import * as THREE from 'three';

const { lerp, smoothstep } = THREE.MathUtils;
/** Along the lobby's sofa, then on your feet beside it, looking at the reception desk. */
const LYING = new THREE.Vector3(3.98, 0.78, -7.62), STANDING = new THREE.Vector3(3.5, 1.64, -7.3), DESK = Math.PI / 2 + 0.32;
const RISEN = 4.9;

/** Coming round in the lobby after the sea has had you. */
export class Ashore {
  constructor() {
    this.dark = { value: 1 };
    this.lids = Object.assign(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      transparent: true, depthTest: false, depthWrite: false, uniforms: { uDark: this.dark },
      vertexShader: 'varying float vHigh; void main() { vHigh = position.y; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: 'varying float vHigh; uniform float uDark; void main() { gl_FragColor = vec4(vec3(0.0), smoothstep(1.0 - uDark, 1.35 - uDark * 1.35, abs(vHigh) * 0.8 + 0.2 * uDark)); }',
    })), { frustumCulled: false, renderOrder: 1000, visible: false });
    this.since = null;
  }

  begin(player) {
    this.since = 0;
    this.lids.visible = true;
    this.hold(player);
  }

  hold(player) {
    player.position.set(STANDING.x, 0, STANDING.z);
    player.velocity.set(0, 0);
    player.look.set(DESK, 0);
    Object.assign(player, { yaw: DESK, pitch: 0, height: 0 });
  }

  update(delta, player, camera) {
    if (this.since === null) return;
    this.since += delta;
    const t = this.since, blink = (when) => Math.exp(-(((t - when) / 0.15) ** 2)), rise = smoothstep(t, 2.7, RISEN - 0.1);
    this.hold(player);
    camera.position.lerpVectors(LYING, STANDING, rise);
    camera.rotation.set(lerp(0.85, 0, smoothstep(t, 1.2, 4.5)), DESK, lerp(-0.5, 0, smoothstep(t, 1.8, 4.2)), 'YXZ');
    this.dark.value = Math.max(1 - smoothstep(t, 0.3, 1.7), 0.85 * blink(2.0), 0.6 * blink(2.5));
    if (t > RISEN) this.since = null, this.lids.visible = false;
  }
}
