const splash = document.querySelector('#splash');

const pause = (seconds) => new Promise((resolve) => setTimeout(resolve, seconds * 1000));

/** The door of the logo stands open by the share of the hotel that is there. */
export function openBy(share) {
  splash.style.setProperty('--open', share);
  splash.ariaValueNow = Math.round(share * 100);
}

/** Through the door, into the hallway. */
export async function enter() {
  splash.classList.add('ready');
  await pause(0.45);
  splash.classList.add('entered');
  await pause(1.4);
  splash.remove();
}
