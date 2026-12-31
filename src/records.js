/** What is in the booth. Each record is a loop of whole bars, with a `lead` of its own end played before it and of its start after it. */
export const RECORDS = [
  { name: 'gold', bpm: 118, bars: 16 },
  { name: 'heat', bpm: 106, bars: 16 },
  { name: 'slow', bpm: 72, bars: 8 },
];
/** What is in the diner's jukebox. */
export const DISCS = [
  { name: 'tail-lights', title: 'TAIL LIGHTS', by: 'PERIHELION', bpm: 104, bars: 16 },
  { name: 'seventy-six-years', title: 'SEVENTY-SIX YEARS', by: 'JODIE & THE ORBITS', bpm: 122, bars: 16 },
  { name: 'last-booth', title: 'LAST BOOTH ON THE LEFT', by: 'RICO VALENTI', bpm: 76, bars: 8 },
];
export const LEAD = 0.25;
export const seconds = ({ bpm, bars }) => (bars * 240) / bpm;
