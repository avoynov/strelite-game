import { t } from '../i18n';
import type { AwayItem } from '../save/away';
import { researchItem } from '../sim/research';
import { itemName } from './lab';

function line(it: AwayItem): string {
  switch (it.kind) {
    case 'research': {
      const item = researchItem(it.id);
      return `<li><b>${t('away.research')}</b><span>${item ? itemName(item) : it.id}</span></li>`;
    }
    case 'building':
      return it.job === 'rebuild'
        ? `<li><b>${t('away.rebuilt')}</b><span>${t(`building.${it.what}`)}</span></li>`
        : `<li><b>${t('away.built')}</b><span>${t('away.level', { name: t(`building.${it.what}`), n: it.level + 1 })}</span></li>`;
    case 'guns':
      return `<li><b>${t('away.guns')}</b><span>${t('away.gunCount', { name: t(`tower.${it.def}`), n: it.count })}</span></li>`;
  }
}

/** "While you were away": what the builders and the laboratory finished meanwhile. */
export function showAway(items: readonly AwayItem[], onClose: () => void): void {
  if (!items.length) return;
  document.querySelector('.pause.away')?.remove();
  const el = document.createElement('div');
  el.className = 'pause away';
  el.setAttribute('role', 'dialog');
  el.setAttribute('aria-modal', 'true');
  el.innerHTML = `
    <div class="pm-card">
      <header class="pm-head">
        <p class="lab-kicker">${t('away.kicker')}</p>
        <h1 class="lab-title">${t('away.title')}</h1>
      </header>
      <ul class="away-list">${items.map(line).join('')}</ul>
      <button class="btn primary pm-resume" data-away="ok">${t('away.ok')}</button>
    </div>`;
  const close = () => {
    el.remove();
    onClose();
  };
  el.addEventListener('click', (ev) => {
    if (ev.target === el || (ev.target as HTMLElement).closest('[data-away]')) close();
  });
  document.body.appendChild(el);
}
