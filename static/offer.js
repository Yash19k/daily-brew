// Offer banner timing and copy feedback. The server decides the initial state;
// this only shows or hides the banner at the exact start and end instants.
(() => {
  const strip = document.querySelector('[data-offer]');
  if (!strip) return;

  const start = Number(strip.dataset.start);
  const end = Number(strip.dataset.end);
  const serverNow = Number(strip.dataset.now);
  const perf0 = performance.now();
  const wall0 = Date.now();
  const MAX_WAIT = 60 * 60 * 1000; // cap long timeouts; recheck at least hourly

  // Server time plus elapsed time. Taking the larger of the monotonic and wall-clock
  // deltas means a sleeping laptop cannot keep an expired offer visible, and moving
  // the device clock back cannot extend it.
  const now = () => serverNow + Math.max(performance.now() - perf0, Date.now() - wall0);

  let timer;
  function update() {
    clearTimeout(timer);
    const t = now();
    if (t >= end) { strip.remove(); return; }
    strip.hidden = t < start;
    timer = setTimeout(update, Math.min((t < start ? start : end) - t + 25, MAX_WAIT));
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden) update(); });
  update();

  const button = strip.querySelector('[data-copy]');
  const status = strip.querySelector('[data-copy-status]');
  button.addEventListener('click', async () => {
    const code = button.dataset.copy;
    let copied = false;
    try { await navigator.clipboard.writeText(code); copied = true; } catch (_) { /* fall through */ }
    button.textContent = copied ? 'Copied' : code;
    status.textContent = copied ? `Code ${code} copied` : `Copy failed. The code is ${code}`;
    setTimeout(() => { button.textContent = 'Copy code'; status.textContent = ''; }, 2400);
  });
})();
