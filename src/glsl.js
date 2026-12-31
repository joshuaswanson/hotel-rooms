export const NOISE = /* glsl */ `
float hash31(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float noise3(vec3 p) {
  vec3 i = floor(p), f = fract(p);
  f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  return mix(
    mix(mix(hash31(i), hash31(i + vec3(1, 0, 0)), f.x), mix(hash31(i + vec3(0, 1, 0)), hash31(i + vec3(1, 1, 0)), f.x), f.y),
    mix(mix(hash31(i + vec3(0, 0, 1)), hash31(i + vec3(1, 0, 1)), f.x), mix(hash31(i + vec3(0, 1, 1)), hash31(i + vec3(1, 1, 1)), f.x), f.y),
    f.z);
}
float fbm(vec3 p, int octaves) {
  float sum = 0.0, weight = 0.5;
  for (int k = 0; k < 9; k++) {
    if (k >= octaves) break;
    sum += weight * noise3(p);
    p = p * 2.03 + vec3(17.1, 9.2, 5.7);
    weight *= 0.5;
  }
  return sum;
}
`;

export const CAUSTICS = /* glsl */ `
float caustics(vec2 p, float t) {
  mat2 turn = mat2(0.8, -0.6, 0.6, 0.8);
  vec2 cell = p * 2.0;
  float web = 0.0;
  for (int k = 0; k < 2; k++) {
    vec2 w = cell + 0.45 * vec2(sin(cell.y * 1.7 + t), cos(cell.x * 1.9 - t * 0.9));
    w += 0.22 * vec2(sin(w.y * 3.7 - t * 1.3), cos(w.x * 3.3 + t * 1.1));
    float ridge = abs(sin(w.x) + sin(w.y) + 0.7 * sin(w.x * 0.7 + w.y * 1.3 + t * 0.6));
    web += pow(clamp(1.0 - ridge * 0.72, 0.0, 1.0), 4.0);
    cell = turn * cell * 1.45 + 2.3;
  }
  return web * 0.62;
}
`;
