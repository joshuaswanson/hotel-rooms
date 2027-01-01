const splash = document.querySelector('#splash');

/** The name lights up by the share of the hotel that is there. */
export function openBy(share) {
  splash.style.setProperty('--open', share);
  splash.ariaValueNow = Math.round(share * 100);
}

/** Gives way to the hallway. */
export function enter() {
  splash.addEventListener('transitionend', ({ target, propertyName }) => target === splash && propertyName === 'opacity' && splash.remove());
  splash.classList.add('entered');
}
