import * as THREE from 'three';
import { meshesOf, plainGeometry } from './geometry.js';

/** The flight wheels before whoever comes in, its back to them: the middle is in from the door, up and to the right, and it reaches up and to the side. */
const MIDDLE = [12.3, 4.3, 0.7], REACH = [1.25, 2.1], ROUND = 26, PHRASE = 23, SIZE = 1.25, WINGS = 0.42;
const { smoothstep, lerp } = THREE.MathUtils;

/** Beats flat birds about the line from tail to beak. `aBeat` is where a bird is in its wingbeat and how hard it beats. */
function winged(source, side) {
  const material = source.clone(), axis = `vec3(${side.x.toFixed(4)}, 0.0, ${side.z.toFixed(4)})`;
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', /* glsl */ `#include <common>
        attribute vec2 aBeat;
        const vec3 ASIDE = ${axis};
        float wing(float x) { float w = abs(x) / ${WINGS.toFixed(2)}; return aBeat.y * (sin(aBeat.x - 1.1 * w) * (0.17 * w + 0.15 * w * w) - 0.03 * sin(aBeat.x)); }`)
      .replace('#include <beginnormal_vertex>', /* glsl */ `#include <beginnormal_vertex>
        float out_ = dot(position, ASIDE), slope = (wing(out_ + 0.01) - wing(out_ - 0.01)) / 0.02;
        objectNormal = normalize(objectNormal - ASIDE * slope * objectNormal.y);`)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nfloat span_ = dot(position, ASIDE);\ntransformed -= ASIDE * span_ * 0.10 * aBeat.y * abs(sin(aBeat.x));\ntransformed.y += wing(span_);');
  };
  material.customProgramCacheKey = () => 'winged';
  return material;
}

/** Swans that fly apart like any birds, then close up until there is nothing but swan between them. */
export class Flock {
  constructor({ swans, plan, doorZ, interior, onFlap }) {
    this.group = new THREE.Group();
    this.onFlap = onFlap;
    this.middle = new THREE.Vector3(1.35 + MIDDLE[0], MIDDLE[1], doorZ + MIDDLE[2]);
    const { steps: [p, q], lean, heading } = plan, chance = seeded(17);
    const ahead = new THREE.Vector2(Math.cos(heading), Math.sin(heading)), side = new THREE.Vector3(Math.sin(heading), 0, Math.cos(heading));
    this.turned = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 2 - heading);
    this.birds = [];
    for (let i = -6; i <= 6; i++) for (let j = -6; j <= 6; j++) {
      const at = new THREE.Vector2(i * p[0] + j * q[0], i * p[1] + j * q[1]).multiplyScalar(SIZE), on = at.dot(ahead), off = at.x * ahead.y - at.y * ahead.x;
      if ((on / 2.1) ** 2 + (off / 1.45) ** 2 > 1) continue;
      this.birds.push({ kind: (((i + lean * j) % 3) + 3) % 3, on, off, high: chance() - 0.5, stray: chance() * 6.28, pace: 7.2 + 1.8 * chance(), last: 0 });
    }
    this.kinds = swans.map((swan, kind) => {
      const members = this.birds.filter((bird) => bird.kind === kind), beat = new THREE.InstancedBufferAttribute(new Float32Array(members.length * 2), 2).setUsage(THREE.DynamicDrawUsage);
      const bodies = meshesOf(swan).map((mesh) => {
        const geometry = plainGeometry(mesh).clone(), feathers = winged(mesh.material, side), body = new THREE.InstancedMesh(geometry, feathers, members.length);
        geometry.setAttribute('aBeat', beat);
        feathers.side = THREE.DoubleSide;
        interior.probeMaterials.add(feathers);
        body.frustumCulled = false;
        this.group.add(body);
        return body;
      });
      swan.removeFromParent();
      return { members, beat, bodies };
    });
  }

  /** The flight's own middle after `t` seconds. */
  course(t, target) {
    const a = (t / ROUND) * 2 * Math.PI;
    return target.set(0, REACH[0] * Math.sin(a), REACH[1] * Math.cos(a)).add(this.middle);
  }

  update(time, eye) {
    const phrase = (time % PHRASE) / PHRASE;
    for (const { members, beat, bodies } of this.kinds) {
      members.forEach((bird, slot) => {
        const late = 0.05 * (bird.high + 0.5), loose = Math.max(1 - smoothstep(phrase, 0.04 + late, 0.24 + late), smoothstep(phrase, 0.66 + late, 0.92 + late)), spread = 1 + 0.42 * loose;
        this.course(time, place), this.course(time + 0.05, ahead).sub(place).normalize(), this.course(time + 0.9, later).sub(place).normalize();
        across.crossVectors(ahead, UP).normalize();
        up.crossVectors(across, ahead).addScaledVector(across, 0.5 * across.dot(later)).normalize();
        across.crossVectors(ahead, up).normalize();
        const drift = loose * 0.35;
        place.addScaledVector(ahead, bird.on * spread + drift * Math.sin(time * 0.6 + bird.stray)).addScaledVector(across, bird.off * lerp(1, 1.3, loose) + drift * 0.7 * Math.sin(time * 0.8 + bird.stray * 2)).addScaledVector(up, loose * (0.5 + bird.high * 2.6 + 0.12 * Math.sin(time * 1.3 + bird.stray)));
        pose.setFromRotationMatrix(frame.makeBasis(across, up, back.copy(ahead).negate())).multiply(tilt.setFromEuler(euler.set(0.10 * loose * Math.sin(time * 0.9 + bird.stray), 0, 0.16 * loose * Math.sin(time * 0.7 + bird.stray)))).multiply(this.turned);
        const wings = time * bird.pace + bird.stray, strength = loose * (0.6 + 0.4 * smoothstep(Math.sin(time * 0.7 + bird.stray), -0.5, 0.4)), count = Math.floor(wings / 6.283);
        if (count !== bird.last && strength > 0.4) this.onFlap(place.distanceTo(eye), false);
        bird.last = count;
        beat.setXY(slot, wings, strength);
        frame.compose(place, pose, size);
        for (const body of bodies) body.setMatrixAt(slot, frame);
      });
      beat.needsUpdate = true;
      for (const body of bodies) body.instanceMatrix.needsUpdate = true;
    }
  }
}
const UP = new THREE.Vector3(-1, 0, 0), size = new THREE.Vector3(SIZE, SIZE, SIZE), [place, ahead, later, across, up, back] = Array.from({ length: 6 }, () => new THREE.Vector3()), pose = new THREE.Quaternion(), tilt = new THREE.Quaternion(), euler = new THREE.Euler(), frame = new THREE.Matrix4();
const seeded = (seed) => () => {
  seed = (seed * 16807) % 2147483647;
  return seed / 2147483647;
};
