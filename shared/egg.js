/* Secret dashboard shortcut. Obscurity only; the dashboard has its own password. */
(function (root) {
  const S = root.Sukduang || (root.Sukduang = {});
  const WORD = 'kavi';
  const DEST = 'https://dashboard.sukduang.com';
  let armed = false, buf = '', last = 0;

  function go() {
    if (armed) return;
    armed = true;
    if (typeof root.__sukduangEgg === 'function') { root.__sukduangEgg('ok'); return; }
    const el = document.createElement('div');
    el.setAttribute('aria-hidden', 'true');
    el.style.cssText = 'position:fixed;inset:0;z-index:2147483647;pointer-events:none;background:rgba(212,192,138,0);transition:background .28s ease';
    (document.body || document.documentElement).appendChild(el);
    requestAnimationFrame(() => { el.style.background = 'rgba(212,192,138,.45)'; });
    const jump = () => {
      if (typeof root.__sukduangEgg === 'function') { root.__sukduangEgg('ok'); return; }
      try { (root.top || root).location.href = DEST; }
      catch (err) { location.href = DEST; }
    };
    setTimeout(jump, 420);
  }

  addEventListener('keydown', e => {
    if (armed || e.metaKey || e.ctrlKey || e.altKey || e.key.length !== 1) return;
    const ch = e.key.toLowerCase();
    if (ch < 'a' || ch > 'z') return;
    const now = performance.now();
    if (now - last > 1400) buf = '';
    last = now;
    const next = buf + ch;
    if (WORD.startsWith(next)) {
      buf = next;
      e.preventDefault();
      e.stopImmediatePropagation();
      if (buf === WORD) { buf = ''; go(); }
    } else buf = WORD.startsWith(ch) ? ch : '';
  }, true);

  function pt(e, el) {
    if (!el || !el.getBoundingClientRect) return { x: e.clientX, y: e.clientY };
    const r = el.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  }

  function isLoop(pts, minR) {
    if (!pts || pts.length < 16) return false;
    let sx = 0, sy = 0;
    for (let i = 0; i < pts.length; i++) { sx += pts[i].x; sy += pts[i].y; }
    const cx = sx / pts.length, cy = sy / pts.length;
    const rs = pts.map(p => Math.hypot(p.x - cx, p.y - cy));
    let mean = 0;
    for (let i = 0; i < rs.length; i++) mean += rs[i];
    mean /= rs.length;
    if (mean < minR) return false;
    let v = 0;
    for (let i = 0; i < rs.length; i++) v += (rs[i] - mean) * (rs[i] - mean);
    if (Math.sqrt(v / rs.length) / mean > 0.44) return false;
    let ang = 0;
    for (let i = 1; i < pts.length; i++) {
      const a = Math.atan2(pts[i - 1].y - cy, pts[i - 1].x - cx);
      const b = Math.atan2(pts[i].y - cy, pts[i].x - cx);
      let d = b - a;
      if (d > Math.PI) d -= Math.PI * 2;
      if (d < -Math.PI) d += Math.PI * 2;
      ang += d;
    }
    const turns = Math.abs(ang);
    if (turns < Math.PI * 1.65 || turns > Math.PI * 2.9) return false;
    const a = pts[0], b = pts[pts.length - 1];
    if (Math.hypot(a.x - b.x, a.y - b.y) > mean * 0.55) return false;
    return { cx, cy, mean };
  }

  function watchLoop(target, opts) {
    let pts = [], down = false;
    const minR = () => (typeof opts.minR === 'function' ? opts.minR() : opts.minR);
    target.addEventListener('pointerdown', e => { down = true; pts = [pt(e, target)]; });
    target.addEventListener('pointermove', e => {
      if (!down) return;
      const p = pt(e, target);
      const lastPt = pts[pts.length - 1];
      if (!lastPt || Math.hypot(p.x - lastPt.x, p.y - lastPt.y) >= 4) {
        pts.push(p);
        if (pts.length > 240) pts.shift();
      }
    });
    const end = () => {
      if (!down) return;
      down = false;
      const hit = isLoop(pts, minR());
      pts = [];
      if (!hit) return;
      if (opts.inCenter) {
        const c = opts.inCenter();
        if (Math.hypot(hit.cx - c.x, hit.cy - c.y) > c.r) return;
      }
      go();
    };
    target.addEventListener('pointerup', end);
    target.addEventListener('pointercancel', end);
  }

  function watchHold(target, opts) {
    let t = 0, id = 0;
    const clear = () => { if (id) clearTimeout(id); id = 0; t = 0; };
    const where = e => {
      const p = pt(e, target);
      const c = opts.at();
      return Math.hypot(p.x - c.x, p.y - c.y) <= c.r;
    };
    target.addEventListener('pointerdown', e => {
      if (!where(e)) { clear(); return; }
      t = performance.now();
      id = setTimeout(() => { if (t) go(); }, opts.ms || 1800);
    });
    target.addEventListener('pointermove', e => { if (t && !where(e)) clear(); });
    target.addEventListener('pointerup', clear);
    target.addEventListener('pointercancel', clear);
  }

  function letterCenter(ctx, w, h, index) {
    const L = S.wordLayout(ctx, w, h);
    S.track(ctx, L.size);
    ctx.font = S.wordFont(L.size);
    let n = 0;
    for (let i = 0; i < L.lines.length; i++) {
      const line = L.lines[i];
      const tw = ctx.measureText(line).width;
      let x = w / 2 - tw / 2;
      for (let j = 0; j < line.length; j++) {
        const cw = ctx.measureText(line[j]).width;
        if (n === index) return { x: x + cw / 2, y: L.y0 + i * L.lh, size: L.size };
        x += cw;
        n++;
      }
    }
    return { x: w / 2, y: h / 2, size: L.size || 80 };
  }

  S.egg = { go, word: WORD, dest: DEST, watchLoop, watchHold, letterCenter, isLoop, pt };
})(typeof window !== 'undefined' ? window : this);
