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
add('Button or link smaller than 24 by 24', all.filter((e) => { if (!e.matches('button,[role=button],a[href]')) return false; const r = e.getBoundingClientRect(); return (r.width < 24 || r.height < 24) && !(e.tagName === 'A' && getComputedStyle(e).display === 'inline'); }));
add('Stuck to the screen and taller than half of it', all.filter((e) => /fixed|sticky/.test(getComputedStyle(e).position) && e.getBoundingClientRect().height > document.documentElement.clientHeight / 2));
return out;
