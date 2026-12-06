/**
 * Tap-to-explain for the short badges (icon chips, level pills, mini bars):
 * on a phone there is no hover, so a tap on anything with a title that is
 * not itself a button shows that title in a small bubble above it.
 */
export function installTips(root: Document = document): void {
  const bubble = root.createElement('div');
  bubble.className = 'tap-tip';
  bubble.setAttribute('role', 'status');
  bubble.hidden = true;
  root.body.appendChild(bubble);
  let timer = 0;
  let shownFor: Element | null = null;
  const hide = () => {
    bubble.hidden = true;
    shownFor = null;
  };
  root.addEventListener(
    'click',
    (ev) => {
      const el = (ev.target as HTMLElement | null)?.closest<HTMLElement>('[title]');
      if (!el || el.closest('button, a, input, label') || !el.title.trim()) {
        if (!bubble.hidden) hide();
        return;
      }
      if (shownFor === el) return hide();
      bubble.textContent = el.title;
      bubble.hidden = false;
      shownFor = el;
      const r = el.getBoundingClientRect();
      const w = bubble.offsetWidth;
      const h = bubble.offsetHeight;
      const x = Math.max(8, Math.min(r.left + r.width / 2 - w / 2, window.innerWidth - w - 8));
      const y = r.top - h - 8 >= 8 ? r.top - h - 8 : r.bottom + 8;
      bubble.style.transform = `translate3d(${Math.round(x)}px, ${Math.round(y)}px, 0)`;
      window.clearTimeout(timer);
      timer = window.setTimeout(hide, 2600);
    },
    true,
  );
}
