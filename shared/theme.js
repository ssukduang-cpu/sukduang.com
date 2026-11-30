(function (root) {
  const DEFAULT_PALETTE = 'c';
  const PALETTES = {
    a: {
      id: 'a',
      name: 'Harbour',
      feel: 'Evening harbour — warm ivory, deep ink-navy, a quiet brass note.',
      paper: '#F2EEE6',
      ink: '#1B2A4A',
      accent: '#C2A36B',
      field: '#F2EEE6',
      dot: '#1B2A4A',
      glow: false,
      scheme: 'light',
      hint: 0.6,
      footer: 0.55,
      hairline: 0.22,
      rule: 0.35
    },
    b: {
      id: 'b',
      name: 'Quarry',
      feel: 'Soft greige and stone, punctuated by a single saturated cobalt.',
      paper: '#E4E0D8',
      ink: '#2C2A27',
      accent: '#2F4CB0',
      field: '#E4E0D8',
      dot: '#2C2A27',
      glow: false,
      scheme: 'light',
      hint: 0.6,
      footer: 0.55,
      hairline: 0.22,
      rule: 0.35
    },
    c: {
      id: 'c',
      name: 'Ember',
      feel: 'Charcoal night, pale sand type, a low gold glow.',
      paper: '#161513',
      ink: '#E6DCC8',
      accent: '#D4C08A',
      field: '#11100E',
      dot: '#E6DCC8',
      glow: true,
      scheme: 'dark',
      hint: 0.8,
      footer: 0.72,
      hairline: 0.42,
      rule: 0.55
    }
  };

  const KEY_LAST = 'sukduang-hero-last';
  // Hang (3) is retired from the rotation. Ids stay stable so ?concept= still works.
  const ROTATION = [1, 2, 4, 5, 6];
  const WEIGHTS = { 1: 0.15, 2: 0.40, 4: 0.15, 5: 0.15, 6: 0.15 };
  const LABELS = { 1: 'Drop', 2: 'Field', 4: 'Ink', 5: 'Lens', 6: 'Spring' };
  const CONCEPTS = {
    1: 'drop', 2: 'field', 4: 'ink', 5: 'lens', 6: 'spring',
    drop: 1, field: 2, ink: 4, lens: 5, spring: 6
  };

  function idFromSearch(search) {
    const q = new URLSearchParams(search || (root.location && location.search) || '').get('palette');
    if (q == null || q === '') return DEFAULT_PALETTE;
    const id = String(q).toLowerCase();
    return PALETTES[id] ? id : DEFAULT_PALETTE;
  }

  function conceptFromSearch(search) {
    const q = new URLSearchParams(search || (root.location && location.search) || '').get('concept');
    if (!q) return null;
    const key = String(q).toLowerCase();
    let n = Number(key);
    if (ROTATION.indexOf(n) >= 0) return n;
    n = CONCEPTS[key];
    return ROTATION.indexOf(n) >= 0 ? n : null;
  }

  function applyPalette(id) {
    const p = PALETTES[PALETTES[id] ? id : idFromSearch()] || PALETTES[DEFAULT_PALETTE];
    const r = document.documentElement;
    r.dataset.palette = p.id;
    r.style.setProperty('--paper', p.paper);
    r.style.setProperty('--ink', p.ink);
    r.style.setProperty('--accent', p.accent);
    r.style.setProperty('--field', p.field);
    r.style.setProperty('--dot', p.dot);
    r.style.setProperty('--hint-opacity', String(p.hint));
    r.style.setProperty('--footer-opacity', String(p.footer));
    r.style.setProperty('--hairline', String(p.hairline));
    r.style.setProperty('--rule', String(p.rule));
    r.style.background = p.paper;
    r.style.color = p.ink;
    r.style.colorScheme = p.scheme;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = p.paper;
    return p;
  }

  function colors() {
    const s = getComputedStyle(document.documentElement);
    const read = n => (s.getPropertyValue(n) || '').trim();
    const id = document.documentElement.dataset.palette || DEFAULT_PALETTE;
    const p = PALETTES[id] || PALETTES[DEFAULT_PALETTE];
    return {
      paper: read('--paper') || p.paper,
      ink: read('--ink') || p.ink,
      accent: read('--accent') || p.accent,
      field: read('--field') || p.field,
      dot: read('--dot') || p.dot,
      glow: !!p.glow,
      hairline: p.hairline
    };
  }

  function inkRgba(a) {
    const hex = (colors().ink || '#000').replace('#', '');
    const h = hex.length === 3 ? hex.split('').map(c => c + c).join('') : hex;
    const n = parseInt(h, 16);
    if (Number.isNaN(n)) return 'rgba(0,0,0,' + a + ')';
    return 'rgba(' + (n >> 16 & 255) + ',' + (n >> 8 & 255) + ',' + (n & 255) + ',' + a + ')';
  }

  function remember(n) {
    try { localStorage.setItem(KEY_LAST, String(n)); } catch (e) {}
  }

  function pickConcept() {
    let last = null;
    try { last = localStorage.getItem(KEY_LAST); } catch (e) {}
    const pool = ROTATION.filter(n => String(n) !== String(last));
    const ids = pool.length ? pool : ROTATION.slice();
    const total = ids.reduce((s, n) => s + WEIGHTS[n], 0);
    let r = Math.random() * total, acc = 0, chosen = ids[0];
    for (let i = 0; i < ids.length; i++) {
      acc += WEIGHTS[ids[i]];
      if (r <= acc) { chosen = ids[i]; break; }
    }
    remember(chosen);
    return chosen;
  }

  function withQuery(url, params) {
    const u = new URL(url, location.href);
    Object.keys(params).forEach(k => {
      if (params[k] == null || params[k] === '') u.searchParams.delete(k);
      else u.searchParams.set(k, params[k]);
    });
    return u.pathname + u.search + u.hash;
  }

  const TYPE = {
    serif: '"Newsreader","Iowan Old Style",Georgia,serif',
    sans: '"Inter Tight",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif',
    weight: '500',
    tracking: 0.05
  };
  function wordFont(size) { return TYPE.weight + ' ' + size + 'px ' + TYPE.serif; }
  function track(ctx, size) { if (ctx && 'letterSpacing' in ctx) ctx.letterSpacing = (size * TYPE.tracking) + 'px'; }
  function measureTracked(ctx, text, size) {
    ctx.font = wordFont(size);
    const gaps = Math.max(0, text.length - 1) * size * TYPE.tracking;
    if (!ctx || !('letterSpacing' in ctx)) return ctx.measureText(text).width + gaps;
    ctx.letterSpacing = (size * TYPE.tracking) + 'px';
    const withSp = ctx.measureText(text).width;
    ctx.letterSpacing = '0px';
    const bare = ctx.measureText(text).width;
    ctx.letterSpacing = (size * TYPE.tracking) + 'px';
    // Some engines already include letterSpacing in measureText; don't double-count.
    if (Math.abs(withSp - bare) > gaps * 0.3) return withSp;
    return bare + gaps;
  }
  function wordLayout(ctx, w, h, opts) {
    // Default: one line, scaled to the viewport width with side margins.
    // The 0.82 width fraction and 280px cap keep the existing desktop size.
    // opts.stack: on a narrow portrait screen, two lines ('Suk' / 'duang') so
    // Field's letter strokes are large enough for the dots to resolve.
    const stack = !!(opts && opts.stack && w / h < 0.85 && w < 700);
    const lines = stack ? ['Suk', 'duang'] : ['Sukduang'];
    const sample = stack ? 'duang' : 'Sukduang';
    ctx.font = wordFont(100);
    track(ctx, 100);
    const raw = ctx.measureText(sample).width;
    // Desktop keeps the previous measureText sizing. On narrow screens, use the
    // more conservative width so letter-spacing can't clip the ends.
    const unit = w < 700 ? Math.max(raw, measureTracked(ctx, sample, 100)) : raw;
    const size = Math.min(w * 0.82 / (unit / 100), h * (stack ? 0.2 : 0.36), stack ? 1e9 : 280);
    ctx.font = wordFont(size);
    track(ctx, size);
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    const lh = size * 0.95;
    const y0 = h / 2 - (lines.length - 1) * lh / 2 - size * 0.04;
    return { lines, size, y0, lh, width: measureTracked(ctx, sample, size), stacked: stack };
  }
  function paintWordmark(ctx, w, h, color) {
    const L = wordLayout(ctx, w, h);
    ctx.fillStyle = color;
    L.lines.forEach((t, i) => ctx.fillText(t, w / 2, L.y0 + i * L.lh));
    return L;
  }

  root.Sukduang = {
    DEFAULT_PALETTE, PALETTES, CONCEPTS, ROTATION, WEIGHTS, LABELS, TYPE,
    idFromSearch, conceptFromSearch,
    applyPalette, colors, inkRgba, pickConcept, remember, withQuery,
    wordFont, track, measureTracked, wordLayout, paintWordmark
  };
})(typeof window !== 'undefined' ? window : this);
