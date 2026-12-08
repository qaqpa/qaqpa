export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  cls = '',
  html = '',
): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (html) e.innerHTML = html;
  return e;
}

export function $(sel: string): HTMLElement {
  const e = document.querySelector<HTMLElement>(sel);
  if (!e) throw new Error(`no element ${sel}`);
  return e;
}

export const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

export function escapeHtml(s: string) {
  return s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
}

/** Кнопка, которую можно нажать мышью, тачем или задержкой взгляда (data-dwell) */
export function button(label: string, onClick: () => void, cls = 'btn'): HTMLButtonElement {
  const b = el('button', cls);
  b.innerHTML = `<span class="btn-label">${label}</span><span class="dwell-fill"></span>`;
  b.dataset.dwell = '';
  b.addEventListener('click', onClick);
  return b;
}
