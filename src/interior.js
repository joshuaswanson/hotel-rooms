import * as THREE from 'three';
import { HANDHELD } from './handheld.js';
import { daylight, SUN } from './daylight.js';
import { CAUSTICS } from './glsl.js';
import { CAT_SHADOW, catShade } from './kitchen.js';
import { LANTERN_COUNT, LANTERN_UNIFORMS, MIST, weather } from './jungle.js';

/** How many things can darken what is near them. */
export const SHADES = HANDHELD ? 12 : 22;

const PARALLAX = /* glsl */ `
uniform vec3 uBoxMin;
uniform vec3 uBoxMax;
uniform vec3 uProbe;
uniform float uRepeatZ;
varying vec3 vWorld;
vec3 parallax(vec3 direction) {
  vec3 safe = direction + vec3(lessThan(abs(direction), vec3(1e-4))) * 1e-4;
  vec3 spot = vWorld;
  if (uRepeatZ > 0.0) spot.z = mod(spot.z - uProbe.z + 0.5 * uRepeatZ, uRepeatZ) - 0.5 * uRepeatZ + uProbe.z;
  vec3 reach = max((uBoxMax - spot) / safe, (uBoxMin - spot) / safe);
  return normalize(spot + direction * max(min(min(reach.x, reach.y), reach.z), 0.01) - uProbe);
}
`;

const REFLECT_LINE = 'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );';
const probeChunk = THREE.ShaderChunk.envmap_physical_pars_fragment.replace(
  REFLECT_LINE,
  `${REFLECT_LINE}\nreflectVec = parallax( reflectVec );`,
);
if (!probeChunk.includes('parallax(')) throw new Error('three.js reflection chunk changed');

const BAKED_LIGHT = /* glsl */ `
vec2 bakedUv = vec2( vLightMapUv.x, 1.0 - vLightMapUv.y );
vec3 lampLight = texture2D( lightMap, bakedUv ).rgb * uLamps;
vec3 windowLight = texture2D( uWindowMap, bakedUv ).rgb * uWindow;
float shade = 1.0;
SEEPED
#ifdef HEARTH
  windowLight /= 1.0 + 0.55 * max( windowLight.r, max( windowLight.g, windowLight.b ) );
  lampLight = mix( vec3( dot( lampLight, vec3( 0.3, 0.6, 0.1 ) ) ), lampLight, 0.66 );
  windowLight = mix( vec3( dot( windowLight, vec3( 0.3, 0.6, 0.1 ) ) ), windowLight, 0.8 );
#endif
#ifdef SOFT
  lampLight /= 1.0 + 0.62 * max( lampLight.r, max( lampLight.g, lampLight.b ) );
#endif
#ifdef CAUSTIC
  vec3 slant = vWorld + vec3(vWorld.y, 0.0, vWorld.y * 0.35);
  float ripple = caustics(slant.xz * 0.55 + vec2(slant.y * 0.2), uTime * 0.55);
  windowLight *= 0.62 + 1.5 * ripple;
#endif
#ifdef DAYLIT
  lampLight *= uNight;
  windowLight = mix( windowLight, texture2D( uDuskMap, bakedUv ).rgb, uEvening );
#endif
vec3 baked = lampLight + windowLight;
#ifdef SUNLIT
  vec3 sunLight = texture2D( uSunMap, bakedUv ).rgb * uSun;
  sunLight /= 1.0 + 0.75 * max( sunLight.r, max( sunLight.g, sunLight.b ) );
  baked += sunLight * ( 1.0 - 0.94 * catShadow( vWorld ) );
#endif
#ifdef STORM
  baked += texture2D( uStormMap, bakedUv ).rgb * uFlash * vec3( 1.7, 2.0, 2.5 ) * shade;
#endif
#if defined( ADRIFT ) && !defined( LOOSE )
  if ( uLift > 0.0 ) baked = mix( baked, texture2D( uBareMap, bakedUv ).rgb * uWindow * unshaded( inverseTransformDirection( nonPerturbedNormal, viewMatrix ) ), uLift );
#endif
#ifdef LEAF
  baked = max( baked, uLeaf );
#endif
#if defined( USE_ENVMAP ) && defined( USE_NORMALMAP_TANGENTSPACE )
  vec3 detailed = getIBLIrradiance( geometryNormal );
  vec3 flat_ = getIBLIrradiance( normalize( vNormal ) * faceDirection );
  float relief = dot( detailed, vec3( 0.333 ) ) / max( dot( flat_, vec3( 0.333 ) ), 1e-3 );
  baked *= clamp( mix( 1.0, relief, 1.6 ), 0.35, 1.8 );
#endif
#if defined( ADRIFT ) && defined( LOOSE ) && defined( USE_ENVMAP )
  baked = mix( baked, getIBLIrradiance( geometryNormal ) / PI, uLift );
#endif
irradiance += baked * PI;
#ifdef DAYLIT
  IncidentLight beam;
  beam.color = uSunColour * sunShade( vWorld, inverseTransformDirection( nonPerturbedNormal, viewMatrix ) );
  beam.direction = normalize( ( viewMatrix * vec4( uSunDirection, 0.0 ) ).xyz );
  beam.visible = true;
  RE_Direct( beam, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#ifdef LAMPLIT
  IncidentLight fromStreet;
  fromStreet.color = streetLight( vWorld );
  fromStreet.direction = normalize( ( viewMatrix * vec4( uLampAt - vWorld, 0.0 ) ).xyz );
  fromStreet.visible = true;
  RE_Direct( fromStreet, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#ifdef USE_ENVMAP
float exposureHere = dot( baked, vec3( 0.333 ) );
float openness = uMirror * mix( 0.22, 1.0, smoothstep( 0.0, uTypical, exposureHere ) );
radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * openness;
#ifdef USE_CLEARCOAT
  clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness ) * openness;
#endif
#ifdef STEEL
  vec3 mirroredWay = inverseTransformDirection( reflect( - geometryViewDir, geometryNormal ), viewMatrix );
  radiance = mix( vec3( dot( radiance, vec3( 0.3, 0.6, 0.1 ) ) ), radiance, 0.55 ) * mix( 0.85, 3.4, smoothstep( -0.75, 0.55, mirroredWay.y ) ) * mix( 0.72, 1.25, smoothstep( 0.1, 0.75, abs( mirroredWay.z ) ) );
  ceilingLamps( geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#endif
`;

/** The downlights along the hallway, which the picture of it that metal mirrors is too coarse to show. */
const CEILING_LAMPS = /* glsl */ `
#ifdef STEEL
void ceilingLamps(vec3 position, vec3 normal, vec3 eye, vec3 coat, PhysicalMaterial material, inout ReflectedLight reflectedLight) {
  for (int k = -1; k < 3; k++) {
    vec3 toward = (k < 2 ? vec3(0.0, LAMPS_UP, 2.0 * (floor(vWorld.z / 2.0 + 0.5) + float(k))) : vec3(0.0, 1.5, vWorld.z + 0.25)) - vWorld;
    IncidentLight lamp;
    lamp.color = (k < 2 ? vec3(1.0, 0.88, 0.74) * 13.0 : vec3(1.0, 0.95, 0.88) * 0.9) / max(dot(toward, toward), 0.2);
    lamp.direction = normalize((viewMatrix * vec4(toward, 0.0)).xyz);
    lamp.visible = true;
    RE_Direct(lamp, position, normal, eye, coat, material, reflectedLight);
  }
}
#endif
`;

/** Rings spreading from random raindrops, as a surface slope. */
const RAINFALL = /* glsl */ `
vec2 rainRings(vec2 p, float t) {
  vec2 slope = vec2(0.0);
  for (int layer = 0; layer < 3; layer++) {
    vec2 cell = floor(p), spot = fract(p) - 0.5;
    float beat = t * 1.7 + hash31(vec3(cell, float(layer))) * 9.0, age = fract(beat);
    vec2 away = spot - (vec2(hash31(vec3(cell, floor(beat))), hash31(vec3(cell.yx, floor(beat) + 4.0))) - 0.5) * 0.5;
    float d = length(away), front = age * 0.5;
    slope += away / max(d, 0.01) * sin((d - front) * 70.0) * exp(-pow((d - front) * 16.0, 2.0)) * (1.0 - age);
    p = p * 1.37 + 5.2;
  }
  return slope;
}
`;
const WET_BOARDS = /* glsl */ `
float drift = 0.55 * (fbm(vec3(vWorld.z * 1.1, 3.0, vWorld.z * 0.3), 3) - 0.45);
float open_ = smoothstep(8.75 + drift, 9.35 + drift, -vWorld.x) * smoothstep(0.35, 0.9, inverseTransformDirection(nonPerturbedNormal, viewMatrix).y);
float pool = smoothstep(0.42, 0.56, fbm(vWorld * vec3(1.3, 0.0, 2.6) + 4.0, 4));
float soaked = open_ * (0.55 + 0.45 * pool);
vec2 rings = rainRings(vWorld.xz * 5.5, uTime) * 0.26 * open_ * (0.3 + 0.7 * pool);
normal = normalize(mix(normal, nonPerturbedNormal, soaked * 0.85) + (viewMatrix * vec4(rings.x, 0.0, rings.y, 0.0)).xyz);
roughnessFactor = mix(roughnessFactor, 0.07, soaked);
diffuseColor.rgb = mix(diffuseColor.rgb, pow(diffuseColor.rgb, vec3(1.25)) * mix(0.25, 0.12, pool), open_);
`;
/** The open sky and the lanterns mirrored in the film of water. */
const WET_SHINE = /* glsl */ `
vec3 filmEye = normalize(cameraPosition - vWorld);
vec3 filmNormal = inverseTransformDirection(normal, viewMatrix);
vec3 bounced = reflect(-filmEye, filmNormal);
float film = open_ * (0.5 + 0.5 * pool) * (0.02 + 0.98 * pow(1.0 - max(dot(filmNormal, filmEye), 0.0), 5.0));
vec3 mirrored = mistColour(bounced) * 1.9 + uFlash * vec3(0.35, 0.42, 0.55);
for (int k = 0; k < ${LANTERN_COUNT}; k++) {
  float toward = max(dot(bounced, normalize(uLantern[k] - vWorld)), 0.0);
  mirrored += vec3(1.0, 0.5, 0.2) * uPower[k] * (9.0 * pow(toward, 900.0) + 0.7 * pow(toward, 60.0));
}
gl_FragColor.rgb += mirrored * film;
`;

/** The light that is left where things float or lie close by. */
const UNDER_THINGS = /* glsl */ `
uniform sampler2D uBareMap; uniform float uLift; uniform vec4 uShades[${SHADES}];
float unshaded(vec3 normal) {
  float light = 1.0;
  for (int k = 0; k < ${SHADES}; k++) {
    vec3 toward = uShades[k].xyz - vWorld;
    float far2 = dot(toward, toward), size2 = uShades[k].w * uShades[k].w;
    if (far2 > size2 * 30.0 || size2 == 0.0) continue;
    light *= 1.0 - 0.72 * max(dot(normal, toward) / sqrt(far2), 0.0) * size2 / max(far2, size2) * (1.0 - far2 / (size2 * 30.0));
  }
  return light;
}
`;

const black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
black.needsUpdate = true;

function hangsFrom(node, kind) {
  for (let parent = node; parent; parent = parent.parent) if (parent.name.startsWith(kind)) return true;
  return false;
}

function copyOf(source, copies) {
  if (!copies.has(source)) copies.set(source, source.clone());
  return copies.get(source);
}

/** Baked light for a room, with uniforms shared by all of its materials. */
/** Sun and exposure for pieces whose parts are smaller than a light map pixel. */
function sunlit(material) {
  material.envMapIntensity = 0.7;
  if (material.name === 'palmleaf') material.color.setRGB(0.1, 0.19, 0.03);
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, daylight);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWorld;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vWorld;\n${SUN}`)
      .replace('#include <lights_fragment_begin>', /* glsl */ `
        #include <lights_fragment_begin>
        keepOutOfHallway(vWorld);
        IncidentLight beam;
        beam.color = uSunColour * sunShade(vWorld, inverseTransformDirection(nonPerturbedNormal, viewMatrix));
        beam.direction = normalize((viewMatrix * vec4(uSunDirection, 0.0)).xyz);
        beam.visible = true;
        RE_Direct(beam, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);`)
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb *= uExposure;');
  };
  material.customProgramCacheKey = () => 'sunlit';
}

/** Glass that is held in the hand: its colour, and how much of it there is to look through in the middle and at the edge. */
const VESSELS = {
  glass_wine: { tint: [0.93, 0.97, 0.96], middle: 0.16, edge: 0.92 },
  glass_fendant: { tint: [1.0, 0.80, 0.26], middle: 0.62, edge: 0.88 },
};

export class Interior {
  constructor({ box, probe, lamps, window = null, bare = null, storm = null, sun = null, dusk = null, tooFine = null, hairline = null, outdoors = false, hearth = false, soft = false, air = null, street = null, flood = null, lampGain = 1, windowGain = 1, sunGain = 1, caustic = false, typical = 0.08, mirror = 1, repeat = 0, lampsUp = 0, leaf = [0.1, 0.1, 0.1] }) {
    this.lampMap = lamps;
    this.caustic = caustic;
    this.bare = bare;
    this.lampsUp = lampsUp;
    this.storm = storm;
    this.sun = sun;
    this.dusk = dusk;
    this.tooFine = tooFine;
    this.hairline = hairline;
    this.outdoors = outdoors;
    this.hearth = hearth;
    this.soft = soft;
    this.air = air;
    this.street = street;
    this.flood = flood;
    this.probePosition = new THREE.Vector3(...probe);
    this.built = { box, probe };
    this.turn = { value: 1 };
    this.materials = new Set();
    this.probeMaterials = new Set();
    this.leaves = new Map();
    this.drifters = new Map();
    this.glass = [];
    this.uniforms = {
      uBoxMin: { value: new THREE.Vector3(...box.min) },
      uBoxMax: { value: new THREE.Vector3(...box.max) },
      uProbe: { value: this.probePosition },
      uWindowMap: { value: window ?? black },
      uLamps: { value: lampGain },
      uWindow: { value: windowGain },
      ...(sun && { ...catShade, uSunMap: { value: sun }, uSun: { value: sunGain } }),
      ...(dusk && { ...daylight, uDuskMap: { value: dusk } }),
      ...(bare && { uBareMap: { value: bare }, uLift: { value: 0 }, uShades: { value: Array.from({ length: SHADES }, () => new THREE.Vector4()) } }),
      uTypical: { value: typical },
      uTime: { value: 0 },
      uMirror: { value: mirror },
      uRepeatZ: { value: repeat },
      uLeaf: { value: new THREE.Vector3(...leaf) },
    };
  }

  adopt(root, { hasLightmap }) {
    root.traverse((node) => {
      if (!node.isMesh) return;
      node.frustumCulled = true;
      const lit = hasLightmap(node) && !this.tooFine?.test(node.material.name) && !this.hairline?.test(node.material.name);
      node.material = this.dress(node.material, lit, hangsFrom(node, 'door_'), hangsFrom(node, 'loose_'));
      if (node.material.name?.startsWith('glass')) node.renderOrder = 5;
    });
  }

  /** Doors and `loose` things share their materials with the room, but not the light that falls on them. */
  dress(source, lit, leaf, loose) {
    const material = leaf ? copyOf(source, this.leaves) : loose && lit ? copyOf(source, this.drifters) : source;
    if (material.name.startsWith('glass')) return this.dressGlass(material);
    for (const map of [material.map, material.normalMap, material.roughnessMap]) if (map) map.anisotropy = 8;
    if (!lit) {
      material.side = THREE.DoubleSide;
      if (material.alphaTest === 0 && material.transparent && !/^(decal|sheer)/.test(material.name)) {
        material.alphaTest = 0.5;
        material.transparent = false;
      }
      if (this.tooFine?.test(material.name)) sunlit(material);
      this.probeMaterials.add(material);
      return material;
    }
    if (this.materials.has(material)) return material;
    this.materials.add(material);
    const wet = material.name === 'wetdeck';
    const steel = this.lampsUp && /^(satin|polished)/.test(material.name);
    const air = this.air?.around.test(material.name) ? this.air : null;
    material.lightMap = this.lampMap;
    material.defines = { ...material.defines, ...(air?.bare?.test(material.name) && { BARE: '' }), ...(this.caustic && { CAUSTIC: '' }), ...(leaf && { LEAF: '' }), ...(loose && { LOOSE: '' }), ...(steel && { STEEL: '', LAMPS_UP: this.lampsUp.toFixed(2) }), ...(this.bare && { ADRIFT: '' }), ...(this.hearth && { HEARTH: '' }), ...(this.soft && { SOFT: '' }), ...(this.street && { LAMPLIT: '' }), ...(this.storm && { STORM: '' }), ...(this.sun && { SUNLIT: '' }), ...(this.dusk && { DAYLIT: '' }), ...(this.outdoors && { OUTDOORS: '' }), ...(wet && { WET: '' }) };
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, this.uniforms, this.storm ? { ...weather, uStormMap: { value: this.storm } } : {}, air?.uniforms, this.street?.uniforms, this.flood?.uniforms);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vWorld;')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      shader.fragmentShader = shader.fragmentShader
        .replace(
          '#include <common>',
          `#include <common>\n${PARALLAX}\nuniform sampler2D uWindowMap; uniform float uLamps, uWindow, uTypical, uTime, uMirror; uniform vec3 uLeaf;\n${this.sun ? `uniform sampler2D uSunMap; uniform float uSun;\n${CAT_SHADOW}` : ''}\n${this.dusk ? `uniform sampler2D uDuskMap;\n${SUN}` : ''}\n${this.storm ? `uniform sampler2D uStormMap;\n${this.outdoors || wet ? MIST : 'uniform vec3 uFlash;'}` : ''}\n${wet ? `${LANTERN_UNIFORMS}\n${RAINFALL}` : ''}\n${CAUSTICS}\n${this.bare ? UNDER_THINGS : ''}\n${air?.code ?? ''}\n${this.street?.code ?? ''}\n${this.flood?.code ?? ''}`,
        )
        .replace('#include <envmap_physical_pars_fragment>', probeChunk)
        .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>\n${steel ? CEILING_LAMPS : ''}`)
        .replace('#include <lights_fragment_maps>', BAKED_LIGHT.replace('SEEPED', this.flood?.light ?? ''))
        .replace('#include <aomap_fragment>', `#include <aomap_fragment>\n${this.flood?.mirror ?? ''}`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${wet ? WET_BOARDS : ''}${this.flood?.surface ?? ''}`)
        .replace('#include <opaque_fragment>', `#include <opaque_fragment>\n${this.outdoors ? 'gl_FragColor.rgb = throughMist(gl_FragColor.rgb, vWorld);' : ''}${this.dusk ? 'gl_FragColor.rgb *= uExposure;' : ''}\n${wet ? WET_SHINE : ''}\n${air?.apply ?? ''}${this.flood?.apply ?? ''}`);
    };
    material.customProgramCacheKey = () => `interior-${Boolean(steel)}-${Boolean(this.bare)}-${this.caustic}-${leaf}-${loose}-${this.flood?.code.length ?? 0}-${Boolean(this.storm)}-${Boolean(this.sun)}-${Boolean(this.dusk)}-${this.outdoors}-${wet}-${this.hearth}-${this.soft}-${air?.code.length ?? 0}-${Boolean(this.street)}`;
    return material;
  }

  /** A copy of one of the room's materials that mirrors the room as the original does. */
  twin(source, copy) {
    (this.materials.has(source) ? this.materials : this.probeMaterials).add(copy);
    return copy;
  }

  /** Moves the reflections along with a room that is turned about the origin and slid along z. Its box has to be the same both ways round. */
  settle({ turned, slide }) {
    const { box, probe } = this.built;
    this.uniforms.uBoxMin.value.z = box.min[2] + slide;
    this.uniforms.uBoxMax.value.z = box.max[2] + slide;
    this.probePosition.set(turned ? -probe[0] : probe[0], probe[1], slide + (turned ? -probe[2] : probe[2]));
    this.turn.value = turned ? -1 : 1;
    for (const material of [...this.materials, ...this.probeMaterials]) material.envMapRotation.y = turned ? Math.PI : 0;
  }

  /** Moves the reflections along with something built at the origin that now stands wherever `matrix` puts it. */
  follow(matrix) {
    const { box, probe } = this.built, { uBoxMin, uBoxMax } = this.uniforms, flipped = matrix.elements[0] < 0;
    const stood = new THREE.Box3(new THREE.Vector3(...box.min), new THREE.Vector3(...box.max)).applyMatrix4(matrix);
    uBoxMin.value.copy(stood.min);
    uBoxMax.value.copy(stood.max);
    this.probePosition.set(...probe).applyMatrix4(matrix);
    this.seenFlipped ??= flipped;
    this.turn.value = flipped === this.seenFlipped ? 1 : -1;
    for (const material of [...this.materials, ...this.probeMaterials]) material.envMapRotation.y = flipped === this.seenFlipped ? 0 : Math.PI;
  }

  dressVessel(source, { tint, middle, edge }) {
    const material = new THREE.ShaderMaterial({
      name: source.name, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      uniforms: { uBoxMin: this.uniforms.uBoxMin, uBoxMax: this.uniforms.uBoxMax, uProbe: this.uniforms.uProbe, uRepeatZ: this.uniforms.uRepeatZ, uTurn: this.turn, uCube: { value: null }, uTint: { value: new THREE.Vector3(...tint) }, uSolid: { value: new THREE.Vector2(middle, edge) }, uStrength: { value: 1 } },
      vertexShader: 'varying vec3 vWorld; varying vec3 vFacing; void main() { vWorld = (modelMatrix * vec4(position, 1.0)).xyz; vFacing = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0); }',
      fragmentShader: /* glsl */ `
        ${PARALLAX}
        varying vec3 vFacing;
        uniform samplerCube uCube; uniform float uStrength, uTurn; uniform vec3 uTint; uniform vec2 uSolid;
        vec3 seen(vec3 way) { return min(textureCube(uCube, parallax(way) * vec3(uTurn, 1.0, uTurn)).rgb, 5.0) * uStrength; }
        void main() {
          vec3 view = normalize(vWorld - cameraPosition), normal = normalize(vFacing);
          if (dot(normal, view) > 0.0) normal = -normal;
          float across = max(1.0 - abs(dot(normal, view)), 0.0), fresnel = 0.04 + 0.96 * pow(across, 5.0);
          float solid = mix(uSolid.x, uSolid.y, smoothstep(0.3, 0.85, across));
          vec3 bent = seen(refract(view, normal, 0.66)) * uTint * mix(1.0, 0.22, smoothstep(0.5, 0.92, across));
          vec3 bounced = reflect(view, normal); float glint = 0.0;
          for (int k = 0; k < 3; k++) glint += smoothstep(0.972, 0.992, dot(bounced, normalize(vec3(cos(float(k) * 2.3 + 0.6), 0.55, sin(float(k) * 2.3 + 0.6)))));
          gl_FragColor = vec4(bent * solid + seen(bounced) * (0.12 + fresnel * 1.3) + vec3(1.0, 0.95, 0.86) * glint * 0.8 * uStrength, clamp(solid + fresnel * 0.5, 0.0, 1.0));
        }`,
    });
    this.glass.push(material);
    return material;
  }

  dressGlass(source) {
    if (source.name in VESSELS) return this.dressVessel(source, VESSELS[source.name]);
    const hull = source.name === 'glass_hull';
    const material = new THREE.ShaderMaterial({
      name: source.name,
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneMinusSrcAlphaFactor,
      uniforms: {
        uBoxMin: this.uniforms.uBoxMin,
        uBoxMax: this.uniforms.uBoxMax,
        uProbe: this.uniforms.uProbe,
        uRepeatZ: this.uniforms.uRepeatZ,
        uTurn: this.turn,
        uCube: { value: null },
        uTint: { value: hull ? 0.0 : 0.02 },
        uStrength: { value: hull ? 0.22 : source.name === 'glass_aisle' ? 0.07 : 0.45 },
      },
      vertexShader: /* glsl */ `
        varying vec3 vWorld; varying vec3 vFacing;
        void main() {
          vWorld = (modelMatrix * vec4(position, 1.0)).xyz;
          vFacing = mat3(modelMatrix) * normal;
          gl_Position = projectionMatrix * viewMatrix * vec4(vWorld, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        ${PARALLAX}
        varying vec3 vFacing;
        uniform samplerCube uCube; uniform float uTint, uStrength, uTurn;
        void main() {
          vec3 view = normalize(vWorld - cameraPosition);
          vec3 normal = normalize(vFacing);
          if (dot(normal, view) > 0.0) normal = -normal;
          float fresnel = 0.04 + 0.96 * pow(max(1.0 - abs(dot(normal, view)), 0.0), 5.0);
          vec3 bounce = parallax(reflect(view, normal));
          vec3 mirrored = textureCube(uCube, bounce * vec3(uTurn, 1.0, uTurn)).rgb;
          gl_FragColor = vec4(min(mirrored, 6.0) * fresnel * uStrength, clamp(fresnel * 0.6 + uTint, 0.0, 1.0));
        }`,
    });
    this.glass.push(material);
    return material;
  }

  /** Photograph the room at several moments, so reflections can follow the light. */
  async captureMoments(renderer, scene, moments, arrange, stage) {
    const target = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const camera = new THREE.CubeCamera(0.05, 3000, target);
    camera.position.copy(this.probePosition);
    const generator = new THREE.PMREMGenerator(renderer);
    this.moments = [];
    for (const moment of moments) {
      await stage(() => {
        arrange(moment);
        camera.update(renderer, scene);
        this.moments.push({ moment, picture: generator.fromCubemap(target.texture).texture });
      });
    }
    this.recall(moments[0]);
    for (const material of this.materials) material.needsUpdate = true;
    generator.dispose();
    target.dispose();
  }

  recall(moment) {
    const nearest = this.moments.reduce((best, entry) => (Math.abs(entry.moment - moment) < Math.abs(best.moment - moment) ? entry : best));
    if (nearest === this.recalled) return;
    this.recalled = nearest;
    for (const material of [...this.materials, ...this.probeMaterials]) material.envMap = nearest.picture;
  }

  /** Photograph the finished room once, and use the picture for every reflection in it. Rooms with metal walls need more `bounces`. */
  async capture(renderer, scene, stage, bounces = 2) {
    const target = new THREE.WebGLCubeRenderTarget(512, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const camera = new THREE.CubeCamera(0.05, 3000, target);
    camera.position.copy(this.probePosition);
    const generator = new THREE.PMREMGenerator(renderer);
    let filtered = null;
    for (let pass = 0; pass < bounces; pass++) {
      await stage(() => {
        camera.update(renderer, scene);
        filtered = generator.fromCubemap(target.texture, filtered);
        for (const material of [...this.materials, ...this.probeMaterials]) {
          material.envMap = filtered.texture;
          material.envMapIntensity = 1;
          if (pass === 0) material.needsUpdate = true;
        }
      });
    }
    for (const glass of this.glass) glass.uniforms.uCube.value = filtered.texture;
    generator.dispose();
    target.dispose();
  }
}
