const TURN = 0.005;
const STILL = 10;
const BRIEF = 400;
/** How far past the rim of the pad, in its own radii, the finger goes to break into a run. */
const RUSH = 1.6;

/** One finger on the pad walks; another anywhere else drags the view round, or taps on what it wants. */
export class Touch {
  constructor({ canvas, pad, player, onTap }) {
    Object.assign(this, { canvas, pad, player, onTap, knob: pad.querySelector('i'), walking: null, looking: null });
    pad.addEventListener('pointerdown', (event) => {
      if (this.walking !== null) return;
      this.walking = event.pointerId;
      pad.setPointerCapture(event.pointerId);
      this.push(event);
    });
    pad.addEventListener('pointermove', (event) => event.pointerId === this.walking && this.push(event));
    for (const kind of ['pointerup', 'pointercancel', 'lostpointercapture']) pad.addEventListener(kind, (event) => event.pointerId === this.walking && this.rest());

    canvas.addEventListener('pointerdown', (event) => {
      if (event.pointerType === 'mouse') return;
      document.body.classList.add('touch');
      if (this.looking) return;
      canvas.setPointerCapture(event.pointerId);
      this.looking = { id: event.pointerId, x: event.clientX, y: event.clientY, moved: 0, since: event.timeStamp };
    });
    canvas.addEventListener('pointermove', ({ pointerId, clientX, clientY }) => {
      const { looking } = this;
      if (looking?.id !== pointerId) return;
      const dx = clientX - looking.x, dy = clientY - looking.y;
      Object.assign(looking, { x: clientX, y: clientY, moved: looking.moved + Math.abs(dx) + Math.abs(dy) });
      player.turn(-dx, -dy, TURN);
    });
    canvas.addEventListener('pointerup', ({ pointerId, timeStamp }) => {
      const { looking } = this;
      if (looking?.id !== pointerId) return;
      this.looking = null;
      if (looking.moved < STILL && timeStamp - looking.since < BRIEF) onTap(looking.x, looking.y);
    });
    canvas.addEventListener('pointercancel', ({ pointerId }) => this.looking?.id === pointerId && (this.looking = null));
    document.addEventListener('gesturestart', (event) => event.preventDefault());
    addEventListener('contextmenu', (event) => document.body.classList.contains('touch') && event.preventDefault());
  }

  push({ clientX, clientY }) {
    const { left, top, width, height } = this.pad.getBoundingClientRect(), radius = this.pad.clientWidth / 2;
    const x = (clientX - left - width / 2) / radius, y = (clientY - top - height / 2) / radius, far = Math.hypot(x, y);
    const within = far > 1 ? 1 / far : 1, rushing = far > RUSH;
    Object.assign(this.player.push, { x: x * within, y: -y * within, rushing });
    this.pad.classList.add('held');
    this.pad.classList.toggle('rushing', rushing);
    this.knob.style.transform = `translate(${x * within * radius}px, ${y * within * radius}px)`;
  }

  rest() {
    this.walking = null;
    Object.assign(this.player.push, { x: 0, y: 0, rushing: false });
    this.pad.classList.remove('held', 'rushing');
    this.knob.style.transform = '';
  }
}
