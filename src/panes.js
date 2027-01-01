import * as THREE from 'three';

/** `share` is the part of what lies behind that comes through in every colour alike. What a tint lets through besides is taken from the picture of the room. */
const THROUGH = /* glsl */ `
float through_ = uClear;
#ifdef CLEAR_IN_PLACES
  through_ *= texture2D( uClearMap, vMapUv ).r;
#endif
vec3 passing = through_ * material.diffuseContribution * ( 1.0 - EnvironmentBRDF( normal, geometryViewDir, material.specularColorBlended, material.specularF90, material.roughness ) );
float share = min( passing.r, min( passing.g, passing.b ) );
totalDiffuse *= 1.0 - through_;
#ifdef USE_ENVMAP
  float dimness = 1.0;
  #ifdef USE_LIGHTMAP
    dimness = min( exposureHere / uTypical, 1.0 );
  #endif
  totalDiffuse += dimness * ( passing - share ) * getIBLRadiance( geometryViewDir, normalize( cross( geometryViewDir, vec3( 0.01, 1.0, 0.02 ) ) ), material.roughness );
#endif
`;

function seeThrough(material) {
  const { transmission, transmissionMap, transparent, onBeforeCompile, customProgramCacheKey } = material, key = customProgramCacheKey.call(material);
  Object.assign(material, {
    transmission: 0, transmissionMap: null, transparent: true, needsUpdate: true,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    defines: { ...material.defines, ...(transmissionMap && { CLEAR_IN_PLACES: '' }) },
    onBeforeCompile(shader, renderer) {
      onBeforeCompile.call(material, shader, renderer);
      Object.assign(shader.uniforms, { uClear: { value: transmission }, uClearMap: { value: transmissionMap } });
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uClear; uniform sampler2D uClearMap;')
        .replace('#include <transmission_fragment>', THROUGH)
        .replace('#include <tonemapping_fragment>', `float body = ${transparent ? 'gl_FragColor.a' : '1.0'};\ngl_FragColor = vec4(gl_FragColor.rgb * body, body * (1.0 - share));\n#include <tonemapping_fragment>`);
    },
    customProgramCacheKey: () => `${key}-pane-${transparent}`,
  });
  return transmissionMap;
}

/** Draws thin glass by blending. Left to itself the renderer would draw the whole room a second time to have something to show through it. Answers the pictures that only its shaders know of. */
export function glaze(roots) {
  const done = new Set(), pictures = [];
  for (const root of roots) root.traverse((node) => {
    for (const material of [node.material].flat()) {
      if (!material?.transmission) {
        if (done.has(material)) node.renderOrder ||= -1;
        continue;
      }
      done.add(material);
      node.renderOrder ||= -1;
      const picture = seeThrough(material);
      if (picture) pictures.push(picture);
    }
  });
  return pictures;
}
