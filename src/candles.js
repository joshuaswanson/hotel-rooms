import * as THREE from 'three';

/** A teardrop of light on every wick. `uAlight` puts them out one after another. */
export function candleFlames(spots, size = 0.045) {
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 2, 0, -1, 2, 0], 3));
  geometry.setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aSpot', new THREE.InstancedBufferAttribute(new Float32Array(spots.flat()), 3));
  geometry.instanceCount = spots.length;
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uAlight: { value: 1 } },
    vertexShader: /* glsl */ `
      attribute vec3 aSpot; varying vec2 vUv; varying float vSeed, vAlight; uniform float uAlight;
      void main() {
        vUv = position.xy;
        vSeed = dot(aSpot, vec3(12.3, 7.1, 31.7));
        vAlight = smoothstep(0.0, 0.25, uAlight * 1.25 - fract(vSeed * 0.618));
        vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cameraPosition - aSpot));
        gl_Position = projectionMatrix * viewMatrix * vec4(aSpot + side * position.x * ${size.toFixed(4)} + vec3(0.0, position.y * ${size.toFixed(4)} - ${(0.578 * size).toFixed(4)}, 0.0), 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying vec2 vUv; varying float vSeed, vAlight; uniform float uTime;
      void main() {
        if (vAlight < 0.004) discard;
        float sway = 0.05 * sin(uTime * 2.7 + vSeed) * sin(uTime * 1.3 + vSeed * 2.0);
        float h = (vUv.y - 0.56) / ((0.72 + 0.05 * sin(uTime * 5.3 + vSeed)) * (0.35 + 0.65 * vAlight));
        float x = vUv.x - sway * max(h, 0.0) * 1.6;
        float width = 0.145 * pow(max(h, 0.0), 0.5) * pow(max(1.0 - h, 0.0), 0.75) * 2.0;
        float body = smoothstep(width, width * 0.35, abs(x)) * step(0.0, h) * step(h, 1.0);
        float core = smoothstep(0.02, 0.4, h);
        vec3 colour = mix(vec3(0.10, 0.22, 0.95) * 0.7, vec3(1.0, 0.63, 0.25) * 6.5, core) * body;
        colour += vec3(1.0, 0.45, 0.13) * 0.30 * exp(-7.0 * dot(vec2(x, vUv.y - 0.95), vec2(x, vUv.y - 0.95)));
        gl_FragColor = vec4(colour * vAlight * smoothstep(1.0, 0.7, length(vec2(vUv.x, vUv.y - 1.0))), 1.0);
      }`,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 8;
  return mesh;
}
