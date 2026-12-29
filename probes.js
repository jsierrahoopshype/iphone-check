// Run inside the page on the iPhone. Returns what a person would call broken.
const vw = document.documentElement.clientWidth, out = { width: vw, height: innerHeight, title: document.title, zoom: visualViewport ? visualViewport.scale : 1, faults: [] };
const name = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/)[0] : '') + ' "' + (e.innerText || e.placeholder || e.alt || '').trim().replace(/\s+/g, ' ').slice(0, 40) + '"';
const seen = (e) => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 0 && r.height > 0 && c.visibility !== 'hidden' && c.opacity !== '0'; };
const add = (kind, list) => { if (list.length) out.faults.push({ kind, count: list.length, where: list.slice(0, 6).map(name) }); };
const all = [...document.body.querySelectorAll('*')].filter(seen);
const clipped = (e) => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) if (/auto|scroll|hidden|clip/.test(getComputedStyle(p).overflowX)) return true; return false; };
if (document.scrollingElement.scrollWidth > vw + 1) add('Page is wider than the screen, so it slides sideways', all.filter((e) => e.getBoundingClientRect().right + scrollX > vw + 1 && !clipped(e)));
add('Text box under 16px: Safari zooms the page when it is tapped', all.filter((e) => e.matches('input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=button]):not([type=submit]):not([type=hidden]),textarea,select') && parseFloat(getComputedStyle(e).fontSize) < 16));
add('Picture did not load', all.filter((e) => e.tagName === 'IMG' && e.complete && !e.naturalWidth && e.currentSrc));
// The part a finger can hit, not the drawn box: a link can be stretched over its whole card.
const hits = (e, x, y) => { if (x < 0 || y < 0 || x > vw || y > innerHeight) return true; const t = document.elementFromPoint(x, y); return !!t && (e.contains(t) || t.contains(e) && getComputedStyle(t).cursor === 'pointer' && t.matches('label,a,button')); };
const small = all.filter((e) => { if (!e.matches('button,[role=button],a[href]')) return false; const r = e.getBoundingClientRect(); return (r.width < 24 || r.height < 24) && !(e.tagName === 'A' && getComputedStyle(e).display === 'inline' && !/^(absolute|fixed)$/.test(getComputedStyle(e, '::after').position)); }).slice(0, 60);
const y0 = scrollY;
add('Button or link hard to hit: under 24 by 24', small.filter((e) => {
  e.scrollIntoView({ block: 'center', behavior: 'instant' });
  const r = e.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
  if (!hits(e, x, y)) return false; // covered or clipped: not what a finger is after
  return !(hits(e, x, y - 11) && hits(e, x, y + 11) && hits(e, x - 11, y) && hits(e, x + 11, y));
}));
scrollTo({ top: y0, behavior: 'instant' });
// "Orlando Magic at / Charlotte Hornets": the little word left hanging at the end of a line.
const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), hang = [];
for (let n; (n = walker.nextNode());) {
  const m = /(^|\s)(at|vs\.?|v|@)\s*$/i.exec(n.data);
  if (!m || !n.parentElement || !seen(n.parentElement)) continue;
  let box = n.parentElement;
  while (box.parentElement && box.textContent.trim().length <= n.data.trim().length + 6) box = box.parentElement;
  if (box.textContent.trim().length > 110 || !box.querySelector('img,svg,a')) continue;
  const w = document.createRange(); w.setStart(n, m.index + m[1].length); w.setEnd(n, m.index + m[1].length + m[2].length);
  const at = w.getBoundingClientRect(), rest = document.createRange(); rest.setStart(n, n.length); rest.setEnd(box, box.childNodes.length);
  const next = [...rest.getClientRects()].find((r) => r.width > 2), before = document.createRange(); before.setStart(box, 0); before.setEnd(n, m.index);
  const same = [...before.getClientRects()].some((r) => r.width > 2 && r.bottom > at.top && r.top < at.bottom && r.left < at.left - 4);
  if (at.width && next && next.top >= at.bottom - 2 && same) hang.push(box);
}
add('Matchup broken unevenly: "at" or "vs" left at the end of a line', hang);
const row = document.querySelector('#hm-nav .hm-nav-row'), brand = document.querySelector('#hm-nav .hm-nav-brand');
if (row && brand) {
  const r = row.getBoundingClientRect(), b = brand.getBoundingClientRect();
  out.menu = { moved: Math.round(row.scrollLeft), nameEnds: Math.round(b.right - r.left) };
  if (b.left < r.left - 1 && b.right > r.left + 8) out.faults.push({ kind: 'HoopsMatic name cut off in the menu', count: 1, where: ['menu moved ' + Math.round(row.scrollLeft) + 'px'] });
}
add('Stuck to the screen and taller than half of it', all.filter((e) => /fixed|sticky/.test(getComputedStyle(e).position) && e.getBoundingClientRect().height > document.documentElement.clientHeight / 2));
// For the scan: the other kinds of page in this section.
const base = '/' + (location.pathname.split('/')[1] || ''), kinds = {};
for (const a of document.querySelectorAll('a[href]')) {
  const u = new URL(a.href, location.href), p = u.pathname;
  if (u.origin !== location.origin || base === '/' || !p.startsWith(base + '/') || p === location.pathname || /\.[a-z0-9]{2,5}$|\/(api|admin)\//i.test(p)) continue;
  const parts = p.slice(base.length).split('/').filter(Boolean), key = parts.length + ':' + (parts.length > 1 ? parts[0] : /\d/.test(parts[0]) ? '#' : '');
  if (parts.length && !kinds[key]) kinds[key] = u.origin + p;
}
out.links = Object.values(kinds);
return out;
