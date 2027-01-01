const splash = document.querySelector('#splash');
/** When in its swing the door has come open, and when it starts to close. */
const OPEN = 0.36, CLOSING = 0.66;

const pause = (seconds) => new Promise((resolve) => setTimeout(resolve, seconds * 1000));
const moving = (...names) => splash.getAnimations({ subtree: true }).filter(({ animationName }) => names.includes(animationName));

/** The name lights up by the share of the hotel that is there. */
export function openBy(share) {
  splash.style.setProperty('--open', share);
  splash.ariaValueNow = Math.round(share * 100);
}

/** Stops the door where it stands wide open, turning it back if it was closing. */
async function holdOpen() {
  for (const world of moving('turn')) world.pause();
  const hinges = moving('swing', 'spill'), { duration } = hinges[0].effect.getTiming();
  const at = (hinges[0].currentTime % duration) / duration, left = at < OPEN ? OPEN - at : Math.min(CLOSING - at, 0);
  for (const hinge of hinges) hinge.playbackRate = Math.sign(left);
  await pause((Math.abs(left) * duration) / 1000);
  for (const hinge of hinges) hinge.pause(), (hinge.currentTime = ((OPEN + CLOSING) / 2) * duration);
}

/** Through the door, into the hallway. */
export async function enter() {
  splash.classList.add('ready');
  await Promise.all([holdOpen(), pause(0.45)]);
  splash.classList.add('entered');
  await pause(1.4);
  splash.remove();
}
