import * as THREE from 'three';

const cache = new WeakMap();

/** Hang a node from a pivot at a point in the world. Compression recentres meshes, so their own origins are no use. */
export function hangFrom(node, where) {
  const { parent } = node;
  parent.updateWorldMatrix(true, false);
  const pivot = new THREE.Group();
  pivot.position.copy(parent.worldToLocal(where.clone()));
  parent.add(pivot);
  pivot.updateWorldMatrix(true, false);
  pivot.attach(node);
  return pivot;
}

/** Compressed models keep a scale on their node; return float geometry with it applied. */
export function plainGeometry(mesh) {
  if (cache.has(mesh)) return cache.get(mesh);
  mesh.updateWorldMatrix(true, false);
  const geometry = new THREE.BufferGeometry();
  geometry.setIndex(mesh.geometry.index);
  for (const name of ['position', 'normal', 'uv']) {
    const source = mesh.geometry.attributes[name];
    if (!source) continue;
    const values = new Float32Array(source.count * source.itemSize);
    for (let k = 0; k < source.count; k++) for (let c = 0; c < source.itemSize; c++) values[k * source.itemSize + c] = source.getComponent(k, c);
    geometry.setAttribute(name, new THREE.BufferAttribute(values, source.itemSize));
  }
  geometry.applyMatrix4(mesh.matrixWorld);
  cache.set(mesh, geometry);
  return geometry;
}

/** Adds to a baked material's own vertex work. `code` moves `shift`, a displacement in world space, from `spot`. */
export function moving(mesh, interior, head, code, uniforms) {
  const source = mesh.material, material = source.clone();
  material.defines = source.defines;
  material.onBeforeCompile = (shader, renderer) => {
    source.onBeforeCompile(shader, renderer);
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${head}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvec3 spot = (modelMatrix * vec4(position, 1.0)).xyz, shift = vec3(0.0);\n${code}\ntransformed += inverse(mat3(modelMatrix)) * shift;`);
  };
  material.customProgramCacheKey = () => `${source.customProgramCacheKey()}-${code}`;
  mesh.material = material;
  mesh.frustumCulled = false;
  interior.materials.add(material);
}

export const meshesOf = (node) => { const list = []; node.traverse((child) => child.isMesh && list.push(child)); return list; };
