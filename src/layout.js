import GUESTS from './guests.json';

/** World coordinates shared by every module: metres, Y up, corridor along Z. */
export const EYE_HEIGHT = 1.64;
export const CORRIDOR = { min: [-1.1, 0, -14], max: [1.1, 2.55, 14] };
export const CAR = { min: [-0.86, 0, -15.78], max: [0.86, 2.36, -14.2] };
export const LOBBY = { box: { min: [-6.4, 0, -14], max: [5, 3.1, -3] }, probe: [-0.4, 1.5, -8.6] };

/** Boxes are measured along the corridor from the room's own door. `builtZ` is where the door stood when the light was baked. */
const room = (side, doorZ, builtZ, { min, max, probe }) => {
  const along = ([x, y, z]) => [x, y, z + doorZ];
  return { side, doorZ, shift: doorZ - builtZ, min: along(min), max: along(max), probe: along(probe) };
};

export const TRAIN = room(1, -2, -2, { min: [1.35, 0, -1.85], max: [14.9, 2.75, 1.4], probe: [3.4, 1.5, 0.2] });

/** Where each room was built. `guests.json` says which number it is let under; the hotel turns to meet it when its door opens. */
export const ROOMS = {
  space: room(1, 10, 2, { min: [1.35, 0, -3.5], max: [9.4, 2.95, 3.5], probe: [5.4, 1.5, -0.2] }),
  ocean: room(-1, 6, -2, { min: [-9.35, 0, -3.6], max: [-1.35, 3.55, 3.6], probe: [-5.6, 1.6, -0.1] }),
  treehouse: room(-1, 10, 6, { min: [-28.2, -1, -3.5], max: [-1.35, 6, 11.4], probe: [-6.4, 1.6, 0.3] }),
  villa: room(1, 6, 6, { min: [1.35, -1.6, -14.7], max: [28.6, 5, 14.7], probe: [4.7, 1.7, 0.4] }),
  cabin: room(1, 2, 2, { min: [1.35, 0, -3.8], max: [9.55, 4.55, 3.8], probe: [5.75, 1.5, 0.3] }),
  hideout: room(-1, 2, 2, { min: [-8.6, 0, -3.2], max: [-1.35, 2.75, 3.2], probe: [-5.2, 1.5, 0.1] }),
  train: TRAIN,
  wizard: room(-1, -2, -2, { min: [-10.3, 0, -4.4], max: [-1.35, 10, 4.4], probe: [-5.9, 2, 0] }),
  ryokan: room(1, -6, -6, { min: [1.35, -1, -9.7], max: [22.9, 3, 9.7], probe: [4.1, 1.45, 0] }),
  saloon: room(-1, -6, -6, { min: [-43.7, -5, -11.25], max: [-1.35, 3, 8.15], probe: [-0.45, -1.1, -2.15] }),
  hanok: room(-1, -10, -10, { min: [-18.7, -2, -8.7], max: [-1.35, 3, 8.7], probe: [-4.75, 1.5, 0] }),
  lighthouse: room(-1, -10, -10, { min: [-40, -12, -30], max: [-1.35, 16, 30], probe: [-5.35, 1.6, 0] }),
  escher: room(1, -10, -10, { min: [1.35, -9, -11.2], max: [23.6, 15, 11.2], probe: [9.6, 3.6, -0.6] }),
  chalet: room(1, -6, -6, { min: [1.35, -14, -13.4], max: [26.6, 8, 13.4], probe: [4.4, 1.5, 0.1] }),
  heaven: room(1, -2, -2, { min: [1.35, -100, -720], max: [720, 300, 720], probe: [14.95, 2, 0] }),
  gingerbread: room(1, -2, -2, { min: [1.35, -1, -8.3], max: [25.2, 7, 8.3], probe: [5.0, 1.7, 0.3] }),
  france: room(1, -2, -2, { min: [1.35, -1, -7.25], max: [10.4, 4.3, 3.25], probe: [5.2, 1.7, -1.6] }),
  castle: room(1, -2, -2, { min: [1.35, -1, -11.1], max: [13.4, 6, 7.1], probe: [6.2, 1.7, -0.9] }),
  diner: room(1, -2, -2, { min: [1.35, -1, -11.1], max: [21, 6, 7.1], probe: [4.9, 1.55, -2.3] }),
  lair: room(1, -2, -2, { min: [1.35, -1, -11.75], max: [11.4, 3.7, 4.05], probe: [5.6, 1.5, 0.2] }),
  disco: room(1, -2, -2, { min: [1.35, -1, -5.3], max: [9.1, 3.2, 5.5], probe: [5.4, 1.45, 1.6] }),
  cablecar: room(1, -2, -2, { min: [1.35, -1, -4.8], max: [5.9, 3, 6.3], probe: [3.7, 1.5, 0.4] }),
  bunker: room(-1, -2, -2, { min: [-60, -1, -38], max: [-1.35, 16, 38], probe: [-5.6, 1.5, 0] }),
  mouse: room(1, -10, -6, { min: [1.35, 0, -7.2], max: [15.8, 3.45, 4.35], probe: [4.6, 1.5, -0.9] }),
};

export const WALL_BACK = 1.35;
export const DOOR_WIDTH = 0.92;

/** The floors that have rooms, each with the same twelve doors, numbered from 101 and 201. */
export const FLOORS = [1, 2];
export const doorsOf = (floor) => [-10, -6, -2, 2, 6, 10].flatMap((z, index) =>
  [-1, 1].map((side) => {
    const number = 100 * floor + 1 + 2 * index + (side > 0 ? 1 : 0);
    return { side, z, number, room: GUESTS[number] ?? null };
  }),
);

export const insideRoom = (key, position) => {
  const { min, max } = ROOMS[key];
  return position.x > min[0] - 0.1 && position.x < max[0] + 0.1 && position.z > min[2] && position.z < max[2];
};

/** The half turn and slide along the corridor that bring a door of the hotel to where its room was built. */
export const meeting = ({ side, z, room }) => {
  const turned = side !== ROOMS[room].side;
  return { turned, slide: ROOMS[room].doorZ + (turned ? z : -z) };
};
export const STILL = { turned: false, slide: 0 };
export const settled = ({ turned, slide }, { x, z }) => (turned ? { x: -x, z: slide - z } : { x, z: slide + z });
export const unsettled = ({ turned, slide }, { x, z }) => (turned ? { x: -x, z: slide - z } : { x, z: z - slide });
