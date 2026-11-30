/* Secret dashboard shortcut. Obscurity only; the dashboard has its own password.
   Visual patterns (Z, L, V, N, S-g-k) stay on the hero. The door is a loop
   around the name (either direction), or typing "kavi". */
(function (root) {
  const S = root.Sukduang || (root.Sukduang = {});
  const WORD = 'kavi';
  const DEST = 'https://dashboard.sukduang.com/';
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

  function pt(e, el, from) {
    const src = from || e;
    const x = src.clientX, y = src.clientY;
    if (!el || !el.getBoundingClientRect) return { x: x, y: y };
    const r = el.getBoundingClientRect();
    return { x: x - r.left, y: y - r.top };
  }

  // Pointer + touch, so a real finger on iOS (especially inside the hero iframe) is heard.
  function bindStroke(target, handlers) {
    let down = false;
    const begin = p => {
      if (down) return;
      down = true;
      if (handlers.down) handlers.down(p);
    };
    const move = p => { if (down && handlers.move) handlers.move(p); };
    const end = p => {
      if (!down) return;
      down = false;
      if (handlers.up) handlers.up(p);
    };

    target.addEventListener('pointerdown', e => { begin(pt(e, target)); });
    target.addEventListener('pointermove', e => { move(pt(e, target)); });
    target.addEventListener('pointerup', e => { end(pt(e, target)); });
    target.addEventListener('pointercancel', e => { end(pt(e, target)); });

    const touchOf = e => (e.changedTouches && e.changedTouches[0]) || (e.touches && e.touches[0]);
    target.addEventListener('touchstart', e => {
      const t = touchOf(e);
      if (!t) return;
      if (e.cancelable) e.preventDefault();
      begin(pt(e, target, t));
    }, { passive: false });
    target.addEventListener('touchmove', e => {
      const t = touchOf(e);
      if (!t) return;
      if (e.cancelable) e.preventDefault();
      move(pt(e, target, t));
    }, { passive: false });
    const tend = e => {
      const t = touchOf(e);
      end(t ? pt(e, target, t) : null);
    };
    target.addEventListener('touchend', tend, { passive: false });
    target.addEventListener('touchcancel', tend, { passive: false });
  }

  function capPts(pts, max) {
    if (pts.length <= max) return pts;
    const out = [], n = pts.length;
    for (let i = 0; i < max - 1; i++) out.push(pts[Math.round(i * (n - 1) / (max - 1))]);
    out.push(pts[n - 1]);
    return out;
  }

  function smoothPts(pts, win) {
    if (!pts || pts.length < 3) return pts || [];
    win = win || 4;
    const out = [];
    for (let i = 0; i < pts.length; i++) {
      let sx = 0, sy = 0, n = 0;
      for (let j = i - win; j <= i + win; j++) {
        const k = Math.max(0, Math.min(pts.length - 1, j));
        sx += pts[k].x; sy += pts[k].y; n++;
      }
      out.push({ x: sx / n, y: sy / n });
    }
    return out;
  }

  function isLoop(pts, minR, opts) {
    pts = smoothPts(pts, 4);
    if (!pts || pts.length < 12) return false;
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
    // Wide wordmarks, and phone loops clipped to the screen, are long ovals.
    if (Math.sqrt(v / rs.length) / mean > 0.88) return false;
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
    if (turns < Math.PI * 1.35 || turns > Math.PI * 3.5) return false;
    // Clockwise is preferred, but a counter-clockwise loop around the name is the same door.
    if (opts && opts.clockwise && ang <= 0) return false;
    const a = (opts && opts.start) || pts[0], b = pts[pts.length - 1];
    if (Math.hypot(a.x - b.x, a.y - b.y) > mean * 0.95) return false;
    return { cx, cy, mean, clockwise: ang > 0 };
  }

  function watchLoop(target, opts) {
    let pts = [], down = false, start = null;
    const minR = () => (typeof opts.minR === 'function' ? opts.minR() : opts.minR);
    bindStroke(target, {
      down(p) { down = true; pts = [p]; start = p; },
      move(p) {
        if (!down) return;
        const lastPt = pts[pts.length - 1];
        if (!lastPt || Math.hypot(p.x - lastPt.x, p.y - lastPt.y) >= 3) {
          pts.push(p);
          if (pts.length > 800) pts = capPts(pts, 400);
        }
      },
      up() {
        if (!down) return;
        down = false;
        const hit = isLoop(pts, minR(), { clockwise: !!opts.clockwise, start: start });
        pts = [];
        start = null;
        if (!hit) return;
        if (opts.inCenter) {
          const c = opts.inCenter();
          if (Math.hypot(hit.cx - c.x, hit.cy - c.y) > c.r) return;
        }
        go();
      }
    });
  }

  function watchUnlock(target, opts) {
    const boxOf = () => (typeof opts.box === 'function' ? opts.box() : opts.box);
    watchLoop(target, {
      // Either direction: a closed loop around the name is already distinct.
      clockwise: false,
      minR: () => {
        const b = boxOf();
        if (!b) return 28;
        // On a narrow phone there is little room around the word, so the loop may be tight.
        const span = Math.min(Math.abs(b.right - b.left), Math.abs(b.bot - b.top));
        const roomX = Math.min(Math.abs(b.midX), Math.abs((opts.w ? opts.w() : (root.innerWidth || 400)) - b.midX));
        const room = Math.min(span * 0.18, roomX * 0.4);
        return Math.max(22, room);
      },
      inCenter: () => {
        const b = boxOf();
        if (!b) return { x: 0, y: 0, r: 0 };
        const rx = Math.abs(b.right - b.left) / 2;
        const ry = Math.abs(b.bot - b.top) / 2;
        return { x: b.midX, y: b.midY, r: Math.max(rx, ry) * 0.95 };
      }
    });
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

  function wordBox(ctx, w, h, opts) {
    const L = S.wordLayout(ctx, w, h, opts);
    const tw = L.width || (function () {
      S.track(ctx, L.size);
      ctx.font = S.wordFont(L.size);
      return S.measureTracked ? S.measureTracked(ctx, L.lines[0], L.size) : ctx.measureText(L.lines[0]).width;
    })();
    const lastY = L.y0 + (L.lines.length - 1) * L.lh;
    // Corners sit outside the letter bounds so a mid-word swipe can't hit top and bottom at once.
    return {
      left: w / 2 - tw / 2,
      right: w / 2 + tw / 2,
      top: L.y0 - L.size * 0.75,
      bot: lastY + L.size * 0.75,
      midX: w / 2,
      midY: (L.y0 + lastY) / 2,
      size: L.size,
      tw
    };
  }

  const pattern = {
    wordBox,
    // Z: along the top S→g, diagonal down to below S, along the bottom to g.
    zee(ctx, w, h, opts) {
      const b = wordBox(ctx, w, h, opts);
      return [
        { x: b.left, y: b.top },
        { x: b.right, y: b.top },
        { x: b.left, y: b.bot },
        { x: b.right, y: b.bot }
      ];
    },
    // L: down the S, then along the bottom to the g.
    ell(ctx, w, h, opts) {
      const b = wordBox(ctx, w, h, opts);
      return [
        { x: b.left, y: b.top },
        { x: b.left, y: b.bot },
        { x: b.right, y: b.bot }
      ];
    },
    // V: from the S, down under the middle of the word, up to the g.
    vee(ctx, w, h, opts) {
      const b = wordBox(ctx, w, h, opts);
      return [
        { x: b.left, y: b.midY },
        { x: b.midX, y: b.bot + b.size * 0.28 },
        { x: b.right, y: b.midY }
      ];
    },
    // N: up the S, diagonal down to the g, then up the g.
    en(ctx, w, h, opts) {
      const b = wordBox(ctx, w, h, opts);
      return [
        { x: b.left, y: b.bot },
        { x: b.left, y: b.top },
        { x: b.right, y: b.bot },
        { x: b.right, y: b.top }
      ];
    },
    // Oval around the name, clamped so it stays on a narrow phone screen.
    orbit(ctx, w, h, opts) {
      const b = wordBox(ctx, w, h, opts);
      const cx = b.midX, cy = b.midY;
      let rx = (b.right - b.left) / 2 + b.size * 0.35;
      let ry = (b.bot - b.top) / 2 + b.size * 0.25;
      const inset = 16;
      rx = Math.min(rx, Math.max(28, Math.min(cx, w - cx) - inset));
      ry = Math.min(ry, Math.max(28, Math.min(cy, h - cy) - inset));
      const pts = [];
      const n = 48;
      const dir = (opts && opts.ccw) ? -1 : 1;
      for (let i = 0; i <= n; i++) {
        const a = -Math.PI / 2 + dir * (i / n) * Math.PI * 2;
        pts.push({ x: cx + Math.cos(a) * rx, y: cy + Math.sin(a) * ry });
      }
      return pts;
    },
    letters(ctx, w, h, indexes) {
      return indexes.map(i => {
        const c = letterCenter(ctx, w, h, i);
        return { x: c.x, y: c.y };
      });
    }
  };

  function watchPattern(target, opts) {
    let down = false, next = 0, goals = [], pts = [];
    const radiusOf = g => {
      if (g && g.r) return g.r;
      const r = typeof opts.radius === 'function' ? opts.radius() : opts.radius;
      return r || 72;
    };
    const load = () => { goals = (typeof opts.points === 'function' ? opts.points() : opts.points) || []; };
    const hit = (p, g, mul) => Math.hypot(p.x - g.x, p.y - g.y) <= radiusOf(g) * (mul || 1);
    bindStroke(target, {
      down(p) {
        down = true;
        next = 0;
        load();
        pts = [p];
        if (goals[0] && hit(p, goals[0], 1.55)) next = 1;
      },
      move(p) {
        if (!down) return;
        const lastPt = pts[pts.length - 1];
        if (!lastPt || Math.hypot(p.x - lastPt.x, p.y - lastPt.y) >= 3) {
          pts.push(p);
          if (pts.length > 800) pts = capPts(pts, 400);
        }
        if (!goals.length) return;
        while (next < goals.length && hit(p, goals[next], next === 0 ? 1.55 : 1.3)) next++;
      },
      up() {
        if (!down) return;
        down = false;
        const ok = goals.length > 0 && next >= goals.length;
        const looped = isLoop(pts, 22, { start: pts[0] });
        next = 0;
        pts = [];
        if (!ok || looped) return;
        if (typeof root.__sukduangPattern === 'function') root.__sukduangPattern(opts.name || 'ok');
        if (typeof opts.onHit === 'function') opts.onHit();
      }
    });
  }

  S.egg = { go, word: WORD, dest: DEST, watchLoop, watchHold, watchUnlock, watchPattern, pattern, letterCenter, isLoop, pt, bindStroke };
})(typeof window !== 'undefined' ? window : this);
