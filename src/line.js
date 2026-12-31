export const SPEED = 15;
const BAY = 700;
const PERIOD = 400;
const SWING = 40;
const EASE = [130, 350];
const NEAR = 40;
const FAR = 240;
const LOOP = 1800;
const float = (value) => Number(value).toFixed(6);

/** Winds a straight survey into bays and headlands. Returns the wound place and how far the ground was turned there. */
export const WINDING = /* glsl */ `
vec2 windEase(float x) { float t = clamp((x - ${float(EASE[0])}) / ${float(EASE[1] - EASE[0])}, 0.0, 1.0); return vec2(t * t * t * (t * (6.0 * t - 15.0) + 10.0), 30.0 * t * t * (t - 1.0) * (t - 1.0) / ${float(EASE[1] - EASE[0])}); }
vec3 wind(vec2 place) {
  vec2 in_ = windEase(place.x), out_ = windEase(${float(LOOP)} - place.x);
  float turns = (place.x - ${float(BAY)}) * ${float((2 * Math.PI) / PERIOD)}, c = -${float(SWING)} * cos(turns), s = ${float((SWING * 2 * Math.PI) / PERIOD)} * sin(turns);
  float held = 1.0 - smoothstep(${float(NEAR)}, ${float(FAR)}, abs(place.y));
  float turn = atan(s * in_.x * out_.x + c * (in_.y * out_.x - in_.x * out_.y));
  return vec3(place.x - held * sin(turn) * place.y, place.y + held * (c * in_.x * out_.x + (cos(turn) - 1.0) * place.y), held * turn);
}
`;

const ease = (x) => {
  const t = Math.min(Math.max((x - EASE[0]) / (EASE[1] - EASE[0]), 0), 1);
  return t * t * t * (t * (6 * t - 15) + 10);
};

/** The railway itself: where it is and which way it heads, by its place in the survey. */
export class Line {
  constructor({ loop }) {
    this.loop = loop;
  }

  offset(x) {
    return -SWING * Math.cos(((x - BAY) * 2 * Math.PI) / PERIOD) * ease(x) * ease(this.loop - x);
  }

  heading(x) {
    return Math.atan((this.offset(x + 0.5) - this.offset(x - 0.5)));
  }

  /** The survey place `distance` metres of rail away. */
  onward(x, distance) {
    const steps = Math.max(1, Math.ceil(Math.abs(distance) / 4));
    for (let k = 0; k < steps; k++) x += (distance / steps) * Math.cos(this.heading(x + distance / steps / 2));
    return x;
  }

  /** Whether something standing here would come between a window and the coaches rounding the bay. */
  hidesTrain(x, z) {
    if (z < 0 || z > 30) return false;
    return z < 4 + 900 * Math.max(0, this.heading(x + 20) - this.heading(x - 20)) / 20;
  }
}
