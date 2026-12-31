import * as THREE from 'three';

export const DOOR_AT = { x: 1.35, z: -2 };
/** Metres out from the suite's own door, to the left of it, and up. */
export const at = (u, v, z) => new THREE.Vector3(DOOR_AT.x + u, z, DOOR_AT.z - v);
export const place = (x, z) => [x - DOOR_AT.x, DOOR_AT.z - z];

const vectors = (count) => Array.from({ length: count }, () => new THREE.Vector3());

/** Everything that glows, as the music has it at this moment. Shared by every surface the light falls on. */
export const party = {
  uWarm: { value: new THREE.Vector3() }, uPink: { value: new THREE.Vector3() }, uBlue: { value: new THREE.Vector3() }, uPar: { value: new THREE.Vector3() }, uCity: { value: new THREE.Vector3() },
  uZones: { value: vectors(6) }, uBallAt: { value: new THREE.Vector3() }, uPins: { value: vectors(4) }, uPinColours: { value: vectors(4) },
  uSpin: { value: 0 }, uBeat: { value: 0 }, uKick: { value: 0 }, uPartyTime: { value: 0 },
};

/** Angular size of the ball's little mirrors, and how much of a gap there is from the middle of one to its edge. */
export const FACET = 0.074;

/**
 * A flat mirror throws one square of light per lamp. Going backwards from where the light lands: the mirror that sent it
 * there faces halfway between the lamp and that spot, so only spots whose halfway line meets a mirror squarely are lit.
 */
export const PARTY = /* glsl */ `
uniform vec3 uWarm, uPink, uBlue, uPar, uCity, uZones[6], uBallAt, uPins[4], uPinColours[4];
uniform float uSpin, uBeat, uKick, uPartyTime;
float speck(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
vec3 flecks(vec3 spot) {
  vec3 away = spot - uBallAt, sum = vec3(0.0);
  float far = length(away), size = 0.0050 + 0.0060 / max(far, 0.6), soft = 0.0006 + 0.0022 / max(far, 0.6);
  away /= far;
  for (int k = 0; k < 4; k++) {
    vec3 n = normalize(away + normalize(uPins[k] - uBallAt));
    float up = asin(clamp(n.y, -1.0, 1.0)), row = floor(up / ${FACET}), level = (row + 0.5) * ${FACET};
    float around = max(floor(6.2831853 * cos(level) / ${FACET}), 3.0), turn = (atan(n.z, n.x) + uSpin) / 6.2831853 * around, column = floor(turn);
    vec2 name = vec2(row, mod(column, around));
    vec2 off = vec2((turn - column - 0.5) * 6.2831853 / around * cos(level), up - level) + (vec2(speck(name), speck(name + 31.7)) - 0.5) * 0.030;
    float edge = max(abs(off.x), abs(off.y));
    sum += uPinColours[k] * (1.0 - smoothstep(size - soft, size + soft, edge)) * max(0.0, 1.55 * speck(name + 7.1) - 0.35);
  }
  return sum;
}
vec3 fromLamps(vec3 coded, vec3 first, vec3 second, vec3 beams) {
  coded = max(coded, 0.0), first = max(first, 0.0), second = max(second, 0.0), beams = max(beams, 0.0);
  vec3 near = first.r * uZones[0] + first.g * uZones[1] + first.b * uZones[2], far = second.r * uZones[3] + second.g * uZones[4] + second.b * uZones[5];
  return coded.r * uWarm + coded.g * uPink + coded.b * uBlue + near + far + beams.g * uPar + beams.b * uCity;
}
`;

/** Puts the colours back into light maps that hold a lamp to a channel. */
export function mirrorBallLight(files) {
  return {
    uniforms: { ...party, uFarTiles: { value: files.disco_tilesb }, uBeams: { value: files.disco_ball } },
    code: `uniform sampler2D uFarTiles, uBeams; ${PARTY}`,
    light: /* glsl */ `
      vec3 beams = texture2D(uBeams, bakedUv).rgb;
      lampLight = fromLamps(lampLight, windowLight, texture2D(uFarTiles, bakedUv).rgb, beams);
      lampLight /= 1.0 + 0.42 * max(lampLight.r, max(lampLight.g, lampLight.b));
      windowLight = flecks(vWorld) * clamp(beams.r, 0.0, 1.4);`,
  };
}

/** Gives a dressed material a glow of its own making. `code` sets `glow` from `vWorld`. */
export function glowing(material, uniforms, head, code) {
  const { onBeforeCompile } = material, key = material.customProgramCacheKey.bind(material);
  material.onBeforeCompile = (shader, renderer) => {
    onBeforeCompile.call(material, shader, renderer);
    Object.assign(shader.uniforms, party, uniforms);
    if (!shader.fragmentShader.includes('uPinColours')) shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${PARTY}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('void main() {', `${head}\nvoid main() {`)
      .replace('#include <emissivemap_fragment>', `{ vec3 glow = vec3(0.0); ${code} totalEmissiveRadiance = glow; }`);
  };
  material.customProgramCacheKey = () => `${key()}-${code}`;
  material.needsUpdate = true;
}
