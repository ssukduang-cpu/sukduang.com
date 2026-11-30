/* Secret dashboard shortcut. Obscurity only; the dashboard has its own password.
   Hero controls: swipe left/right to change looks, tap the name to play the
   current look, triple-tap the name (or type "kavi") to open the dashboard. */
(function (root) {
  const S = root.Sukduang || (root.Sukduang = {});
  const WORD = 'kavi';
  const DEST = 'https://dashboard.sukduang.com/';
  const TAP_WINDOW = 800;
  const SWIPE_MIN = 40;
  const TAP_SLOP = 22;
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

  // Pointer and touch, without double-starting when a browser fires both.
  function bindPointerAndTouch(target, handlers) {
    let down = false, source = null;
    const begin = (kind, p) => {
      if (down) return;
      down = true;
      source = kind;
      if (handlers.down) handlers.down(p);
    };
    const move = (kind, p) => {
      if (!down || source !== kind) return;
      if (handlers.move) handlers.move(p);
    };
    const end = (kind, p) => {
      if (!down || (source && source !== kind)) return;
      down = false;
      source = null;
      if (handlers.up) handlers.up(p);
    };

    target.addEventListener('pointerdown', e => {
      if (e.button != null && e.button !== 0) return;
      begin('pointer', pt(e, target));
    });
    target.addEventListener('pointermove', e => { move('pointer', pt(e, target)); });
    target.addEventListener('pointerup', e => { end('pointer', pt(e, target)); });
    target.addEventListener('pointercancel', e => { end('pointer', pt(e, target)); });

    const touchOf = e => (e.changedTouches && e.changedTouches[0]) || (e.touches && e.touches[0]);
    target.addEventListener('touchstart', e => {
      const t = touchOf(e);
      if (!t) return;
      if (e.cancelable) e.preventDefault();
      begin('touch', pt(e, target, t));
    }, { passive: false });
    target.addEventListener('touchmove', e => {
      const t = touchOf(e);
      if (!t) return;
      if (e.cancelable) e.preventDefault();
      move('touch', pt(e, target, t));
    }, { passive: false });
    const tend = e => {
      const t = touchOf(e);
      end('touch', t ? pt(e, target, t) : null);
    };
    target.addEventListener('touchend', tend, { passive: false });
    target.addEventListener('touchcancel', tend, { passive: false });
  }

  function wordBox(ctx, w, h, opts) {
    const L = S.wordLayout(ctx, w, h, opts);
    const tw = L.width || (function () {
      S.track(ctx, L.size);
      ctx.font = S.wordFont(L.size);
      return S.measureTracked ? S.measureTracked(ctx, L.lines[0], L.size) : ctx.measureText(L.lines[0]).width;
    })();
    const lastY = L.y0 + (L.lines.length - 1) * L.lh;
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

  function validBox(box) {
    return !!(box && isFinite(box.left) && isFinite(box.right) && isFinite(box.top) && isFinite(box.bot)
      && box.right - box.left > 8 && box.bot - box.top > 8);
  }

  function inName(p, box) {
    if (!p || !validBox(box)) return false;
    const pad = Math.max(36, (box.size || 80) * 0.35);
    return p.x >= box.left - pad && p.x <= box.right + pad && p.y >= box.top - pad && p.y <= box.bot + pad;
  }

  function nextConcept(current, dir) {
    const order = (S.ROTATION && S.ROTATION.length) ? S.ROTATION : [1, 2, 4, 5, 6];
    const idx = order.indexOf(current);
    const i = idx < 0 ? 0 : idx;
    const n = order.length;
    // dir +1 = next (swipe left), dir -1 = previous (swipe right)
    return order[(i + (dir > 0 ? 1 : n - 1)) % n];
  }

  function requestLook(concept) {
    if (typeof root.__sukduangSwitch === 'function') {
      root.__sukduangSwitch({ concept: concept });
      return;
    }
    try {
      if (root.parent && root.parent !== root) {
        root.parent.postMessage({ type: 'sukduang-look', concept: concept }, root.location.origin);
        return;
      }
    } catch (err) {}
    try {
      const u = new URL(root.location.href);
      const base = u.pathname.replace(/concept-\d+\/index\.html$/, '') || '/';
      root.location.href = u.origin + (base.endsWith('/') ? base : base + '/') + 'index.html?concept=' + concept;
    } catch (err) {}
  }

  function watchHero(target, opts) {
    opts = opts || {};
    const boxOf = () => {
      if (typeof opts.box === 'function') return opts.box();
      return opts.box || null;
    };
    let start = null, lastPt = null, taps = [];
    const play = () => {
      if (typeof root.__sukduangPlay === 'function') root.__sukduangPlay('ok');
      if (typeof opts.onPlay === 'function') opts.onPlay();
    };
    const swipeTo = dir => {
      if (typeof root.__sukduangSwipe === 'function') root.__sukduangSwipe(dir);
      if (typeof opts.onSwipe === 'function') {
        opts.onSwipe(dir);
        return;
      }
      const cur = typeof opts.current === 'function' ? opts.current() : opts.current;
      requestLook(nextConcept(cur, dir));
    };

    bindPointerAndTouch(target, {
      down(p) { start = p; lastPt = p; },
      move(p) { lastPt = p; },
      up(p) {
        const a = start, b = p || lastPt;
        start = null;
        lastPt = null;
        if (!a || !b) return;
        const dx = b.x - a.x, dy = b.y - a.y;
        if (Math.abs(dx) >= SWIPE_MIN && Math.abs(dx) > Math.abs(dy) * 1.15) {
          swipeTo(dx < 0 ? 1 : -1);
          return;
        }
        if (Math.hypot(dx, dy) > TAP_SLOP) return;
        if (!inName(a, boxOf()) && !inName(b, boxOf())) return;
        const now = performance.now();
        taps = taps.filter(t => now - t <= TAP_WINDOW);
        taps.push(now);
        play();
        if (taps.length >= 3) {
          taps = [];
          go();
        }
      }
    });

    if (opts.keys) {
      addEventListener('keydown', e => {
        if (e.metaKey || e.ctrlKey || e.altKey) return;
        if (e.key === 'ArrowRight') { swipeTo(1); e.preventDefault(); }
        else if (e.key === 'ArrowLeft') { swipeTo(-1); e.preventDefault(); }
      });
    }
  }

  // Used inside a look: listen for a play message from the parent pad, and
  // keep the parent updated on where the name currently sits.
  function bindLook(opts) {
    opts = opts || {};
    const report = () => {
      if (!(root.parent && root.parent !== root)) return;
      let box = null;
      try { box = typeof opts.box === 'function' ? opts.box() : opts.box; } catch (err) {}
      if (!validBox(box)) return;
      try { root.parent.postMessage({ type: 'sukduang-box', box: box }, root.location.origin); } catch (err) {}
    };
    addEventListener('message', e => {
      if (e.origin !== root.location.origin) return;
      if (!e.data || e.data.type !== 'sukduang-play') return;
      if (typeof root.__sukduangPlay === 'function') root.__sukduangPlay('ok');
      if (typeof opts.onPlay === 'function') opts.onPlay();
    });
    report();
    addEventListener('resize', report);
    return { report };
  }

  function isEmbed() {
    try { return new URLSearchParams(root.location.search).get('embed') === '1' || (root.parent && root.parent !== root); }
    catch (err) { return root.parent && root.parent !== root; }
  }

  S.egg = {
    go, word: WORD, dest: DEST, watchHero, bindLook, requestLook, nextConcept,
    wordBox, inName, bindPointerAndTouch, pt, isEmbed, TAP_WINDOW, SWIPE_MIN
  };
})(typeof window !== 'undefined' ? window : this);
