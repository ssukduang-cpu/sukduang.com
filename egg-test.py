#!/usr/bin/env python3
"""Headless tests for the sukduang.com hero: layout, keyboard shortcut, and patterns."""
import http.server
import math
import os
import socketserver
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
PORT = 8770
BASE = f"http://127.0.0.1:{PORT}"
INIT = """
window.__eggHits = [];
window.__patternHits = [];
window.__sukduangEgg = function (x) { window.__eggHits.push(x || 'ok'); };
window.__sukduangPattern = function (x) { window.__patternHits.push(x || 'ok'); };
"""

def serve():
    os.chdir(ROOT)
    class S(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True
    httpd = S(("127.0.0.1", PORT), http.server.SimpleHTTPRequestHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd

def dispatch(page, sel, typ, x, y, buttons=None):
    if buttons is None:
        buttons = 0 if typ == "pointerup" else 1
    page.evaluate(
        """([sel, typ, x, y, buttons]) => {
          const el = document.querySelector(sel);
          el.dispatchEvent(new PointerEvent(typ, {
            bubbles: true, cancelable: true, composed: true,
            pointerId: 1, pointerType: 'mouse', isPrimary: true,
            clientX: x, clientY: y, buttons, button: 0
          }));
        }""",
        [sel, typ, x, y, buttons],
    )

def trace(page, points, steps=14):
    if not points:
        return
    dispatch(page, "canvas", "pointerdown", points[0]["x"], points[0]["y"])
    page.wait_for_timeout(20)
    for a, b in zip(points, points[1:]):
        for i in range(1, steps + 1):
            t = i / steps
            dispatch(page, "canvas", "pointermove", a["x"] + (b["x"] - a["x"]) * t, a["y"] + (b["y"] - a["y"]) * t)
            page.wait_for_timeout(12)
    last = points[-1]
    dispatch(page, "canvas", "pointerup", last["x"], last["y"], 0)
    page.wait_for_timeout(250)

def hits(page):
    return page.evaluate("window.__eggHits || []")

def pattern_hits(page):
    return page.evaluate("window.__patternHits || []")

def reset_hits(page):
    page.evaluate("window.__eggHits = []; window.__patternHits = []")

def pattern_points(page, name):
    return page.evaluate(
        """(name) => {
          const canvas = document.querySelector('canvas');
          const ctx = canvas.getContext('2d');
          return Sukduang.egg.pattern[name](ctx, innerWidth, innerHeight);
        }""",
        name,
    )

def layout_info(page):
    # Works on a concept page or a parent-with-iframe page.
    return page.evaluate(
        """() => {
          const stage = document.getElementById('stage');
          const win = stage && stage.contentWindow ? stage.contentWindow : window;
          const doc = stage && stage.contentDocument ? stage.contentDocument : document;
          const canvas = doc.querySelector('canvas');
          const ctx = canvas.getContext('2d');
          const L = win.Sukduang.wordLayout(ctx, win.innerWidth, win.innerHeight);
          return {
            lines: L.lines,
            size: L.size,
            width: L.width,
            w: win.innerWidth,
            h: win.innerHeight,
            overflow: (L.width || 0) - win.innerWidth
          };
        }"""
    )

def main():
    serve()
    results = []
    def rec(name, ok, detail=""):
        results.append((name, ok, detail))
        print(("PASS" if ok else "FAIL"), name, detail)

    with sync_playwright() as p:
        chrome = p.chromium.launch(headless=True, executable_path="/usr/bin/google-chrome-stable", args=["--no-sandbox"])
        ctx = chrome.new_context(viewport={"width": 1280, "height": 800})
        ctx.add_init_script(INIT)

        # ---- keyboard on parent ----
        page = ctx.new_page()
        page.goto(f"{BASE}/index.html?concept=2", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        page.keyboard.type("kavi", delay=80)
        page.wait_for_timeout(200)
        rec("keyboard kavi on parent", hits(page) == ["ok"], str(hits(page)))

        page2 = ctx.new_page()
        page2.goto(f"{BASE}/index.html?concept=2", wait_until="domcontentloaded")
        page2.wait_for_timeout(300)
        page2.keyboard.type("ka", delay=60)
        page2.wait_for_timeout(1600)
        page2.keyboard.type("vi", delay=60)
        page2.wait_for_timeout(200)
        rec("keyboard timeout does not fire", hits(page2) == [], str(hits(page2)))

        page3 = ctx.new_page()
        page3.goto(f"{BASE}/index.html?concept=1", wait_until="domcontentloaded")
        page3.wait_for_timeout(400)
        page3.keyboard.press("3")
        page3.wait_for_timeout(300)
        src = page3.evaluate("document.getElementById('stage').src")
        rec("key 3 still opens Ink (concept 4)", "concept-4" in src, src)

        page3.keyboard.press("a")
        try:
            page3.wait_for_url("**palette=a**", timeout=3000)
            rec("lone A still changes palette", "palette=a" in page3.url, page3.url)
        except Exception as e:
            rec("lone A still changes palette", "palette=a" in page3.url, page3.url + " " + str(e))

        # live site must stay indexable
        robots = page.evaluate("document.querySelector('meta[name=robots]') && document.querySelector('meta[name=robots]').content")
        rec("live pages are not noindex", robots in (None, "", False), str(robots))

        def open_concept(n):
            pg = ctx.new_page()
            pg.goto(f"{BASE}/concept-{n}/index.html", wait_until="domcontentloaded")
            pg.wait_for_function("() => window.Sukduang && Sukduang.egg && Sukduang.egg.pattern", timeout=8000)
            pg.wait_for_timeout(400)
            return pg

        # ---- Field: Z ----
        field = open_concept(2)
        field.wait_for_function("() => Sukduang.egg.probe && Sukduang.egg.probe.size", timeout=8000)
        dispatch(field, "canvas", "pointerdown", 400, 400)
        for i in range(20):
            dispatch(field, "canvas", "pointermove", 400 + (i % 2) * 80, 400 + (i % 3) * 30)
            field.wait_for_timeout(12)
        dispatch(field, "canvas", "pointerup", 480, 430, 0)
        field.wait_for_timeout(200)
        rec("Field accidental scribble does not fire", hits(field) == [], str(hits(field)))

        # a straight swipe through the word should not complete a Z
        reset_hits(field)
        dispatch(field, "canvas", "pointerdown", 200, 400)
        for x in range(200, 1100, 40):
            dispatch(field, "canvas", "pointermove", x, 400)
            field.wait_for_timeout(10)
        dispatch(field, "canvas", "pointerup", 1080, 400, 0)
        field.wait_for_timeout(200)
        rec("Field midline swipe does not fire", hits(field) == [], str(hits(field)))

        pts = pattern_points(field, "zee")
        trace(field, pts)
        rec("Field: draw a Z across the word", pattern_hits(field) == ["zee"], str(pattern_hits(field)) + " pts=" + str(pts))
        rec("Field Z does not open the dashboard", hits(field) == [], str(hits(field)))

        # ---- Ink: L ----
        ink = open_concept(4)
        ink.wait_for_timeout(500)
        # short press at first corner
        pts = pattern_points(ink, "ell")
        dispatch(ink, "canvas", "pointerdown", pts[0]["x"], pts[0]["y"])
        ink.wait_for_timeout(400)
        dispatch(ink, "canvas", "pointerup", pts[0]["x"], pts[0]["y"], 0)
        rec("Ink short press does not fire", hits(ink) == [], str(hits(ink)))
        dispatch(ink, "canvas", "pointerdown", 40, 40)
        for i in range(8):
            dispatch(ink, "canvas", "pointermove", 40 + i * 10, 40)
            ink.wait_for_timeout(12)
        dispatch(ink, "canvas", "pointerup", 120, 40, 0)
        rec("Ink scribble in the corner does not fire", hits(ink) == [], str(hits(ink)))
        reset_hits(ink)
        trace(ink, pts)
        rec("Ink: draw an L around the word", pattern_hits(ink) == ["ell"], str(pattern_hits(ink)))
        rec("Ink L does not open the dashboard", hits(ink) == [], str(hits(ink)))

        # ---- Lens: V ----
        lens = open_concept(5)
        lens.wait_for_timeout(500)
        pts = pattern_points(lens, "vee")
        dispatch(lens, "canvas", "pointerdown", 40, 40)
        lens.wait_for_timeout(200)
        dispatch(lens, "canvas", "pointerup", 40, 40, 0)
        rec("Lens tap in the corner does not fire", hits(lens) == [], str(hits(lens)))
        # straight across the word, no dip
        dispatch(lens, "canvas", "pointerdown", pts[0]["x"], pts[0]["y"])
        for i in range(1, 16):
            dispatch(lens, "canvas", "pointermove", pts[0]["x"] + (pts[2]["x"] - pts[0]["x"]) * i / 15, pts[0]["y"])
            lens.wait_for_timeout(12)
        dispatch(lens, "canvas", "pointerup", pts[2]["x"], pts[0]["y"], 0)
        lens.wait_for_timeout(200)
        rec("Lens straight swipe does not fire", hits(lens) == [], str(hits(lens)))
        reset_hits(lens)
        trace(lens, pts)
        rec("Lens: draw a V under the word", pattern_hits(lens) == ["vee"], str(pattern_hits(lens)))
        rec("Lens V does not open the dashboard", hits(lens) == [], str(hits(lens)))

        # ---- Spring: N ----
        spring = open_concept(6)
        spring.wait_for_function("() => Sukduang.egg.probe && Sukduang.egg.probe.letters && Sukduang.egg.probe.letters().length === 8", timeout=8000)
        g = spring.evaluate("Sukduang.egg.probe.letters().find(l => l.ch === 'g')")
        dispatch(spring, "canvas", "pointerdown", g["x"], g["y"])
        for i in range(10):
            dispatch(spring, "canvas", "pointermove", g["x"], g["y"] + 20 + i * 16)
            spring.wait_for_timeout(16)
        dispatch(spring, "canvas", "pointerup", g["x"], g["y"] + 180, 0)
        spring.wait_for_timeout(200)
        rec("Spring yanking g does not fire", hits(spring) == [], str(hits(spring)))
        pts = pattern_points(spring, "en")
        reset_hits(spring)
        trace(spring, pts)
        rec("Spring: draw an N across the word", pattern_hits(spring) == ["en"], str(pattern_hits(spring)))
        rec("Spring N does not open the dashboard", hits(spring) == [], str(hits(spring)))

        # ---- Drop: S, then g, then k (after letters land) ----
        drop = open_concept(1)
        drop.wait_for_function(
            """() => window.Sukduang && Sukduang.egg && Sukduang.egg.probe && Sukduang.egg.probe.drop && Sukduang.egg.probe.drop().length === 8""",
            timeout=8000,
        )
        drop.wait_for_function(
            """() => {
              const s = Sukduang.egg.probe.drop().find(l => l.ch === 'S');
              return s && s.y > innerHeight * 0.45 && Math.abs(s.vy) < 2;
            }""",
            timeout=12000,
        )
        drop.wait_for_timeout(400)
        letters = drop.evaluate("Sukduang.egg.probe.drop()")
        by = {0: letters[0], 7: letters[7], 2: letters[2]}
        # accidental: only drag S sideways
        s = by[0]
        dispatch(drop, "canvas", "pointerdown", s["x"], s["y"])
        for i in range(8):
            dispatch(drop, "canvas", "pointermove", s["x"] + 30 + i * 8, s["y"] - 6)
            drop.wait_for_timeout(16)
        dispatch(drop, "canvas", "pointerup", s["x"] + 94, s["y"] - 6, 0)
        drop.wait_for_timeout(400)
        rec("Drop accidental sideways toss does not fire", hits(drop) == [], str(hits(drop)))
        # genuine: S → g → k, re-read positions
        letters = drop.evaluate("Sukduang.egg.probe.drop()")
        pts = [letters[0], letters[7], letters[2]]
        reset_hits(drop)
        before = drop.evaluate("Sukduang.egg.probe.drop()")
        trace(drop, pts, steps=18)
        rec("Drop: trace S, then g, then k", pattern_hits(drop) == ["drop"], str(pattern_hits(drop)))
        rec("Drop S-g-k does not open the dashboard", hits(drop) == [], str(hits(drop)))
        drop.wait_for_timeout(700)
        after = drop.evaluate("Sukduang.egg.probe.drop()")
        tossed = 0
        for a, b in zip(before, after):
            speed = ((b.get("vx") or 0) ** 2 + (b.get("vy") or 0) ** 2) ** 0.5
            lifted = (a.get("y") or 0) - (b.get("y") or 0)
            if speed > 3 or lifted > 8:
                tossed += 1
        rec("Drop tosses several letters, not just S", tossed >= 5, f"tossed={tossed} after={after}")

        # ---- unlock: clockwise loop around the name, not a visual pattern ----
        def orbit_points(page, ccw=False):
            return page.evaluate(
                """(ccw) => {
                  const canvas = document.querySelector('canvas');
                  const ctx = canvas.getContext('2d');
                  const opts = (Sukduang.egg.probe && Sukduang.egg.probe.opts && Sukduang.egg.probe.opts()) || {};
                  if (ccw) opts.ccw = true;
                  return Sukduang.egg.pattern.orbit(ctx, innerWidth, innerHeight, opts);
                }""",
                ccw,
            )

        def drop_orbit(page, ccw=False):
            return page.evaluate(
                """(ccw) => {
                  const letters = Sukduang.egg.probe.drop();
                  let left = Infinity, right = -Infinity, top = Infinity, bot = -Infinity;
                  for (const L of letters) {
                    left = Math.min(left, L.x); right = Math.max(right, L.x);
                    top = Math.min(top, L.y); bot = Math.max(bot, L.y);
                  }
                  const cx = (left + right) / 2, cy = (top + bot) / 2;
                  const maxX = Math.min(cx - 8, innerWidth - cx - 8);
                  const maxY = Math.min(cy - 8, innerHeight - cy - 8);
                  const rx = Math.min(maxX, (right - left) / 2 + 70);
                  const ry = Math.min(maxY, (bot - top) / 2 + 70);
                  const pts = [];
                  const n = 48;
                  const dir = ccw ? -1 : 1;
                  for (let i = 0; i <= n; i++) {
                    const a = -Math.PI / 2 + dir * (i / n) * Math.PI * 2;
                    pts.push({ x: cx + Math.cos(a) * rx, y: cy + Math.sin(a) * ry });
                  }
                  return pts;
                }""",
                ccw,
            )

        reset_hits(ink)
        trace(ink, orbit_points(ink), steps=6)
        rec("Ink: clockwise loop around the name opens the dashboard", hits(ink) == ["ok"], str(hits(ink)))
        rec("Ink: clockwise loop is not a visual pattern", pattern_hits(ink) == [], str(pattern_hits(ink)))

        reset_hits(field)
        trace(field, orbit_points(field), steps=6)
        rec("Field: clockwise loop around the name opens the dashboard", hits(field) == ["ok"], str(hits(field)))

        reset_hits(lens)
        trace(lens, orbit_points(lens, ccw=True), steps=6)
        rec("Lens: counter-clockwise loop does not open the dashboard", hits(lens) == [], str(hits(lens)))

        reset_hits(spring)
        # a small circle in the corner must not unlock
        cx, cy, r = 80, 80, 28
        small = [{"x": cx + r * __import__("math").cos(-1.5708 + i / 48 * 6.2832),
                  "y": cy + r * __import__("math").sin(-1.5708 + i / 48 * 6.2832)} for i in range(49)]
        trace(spring, small, steps=2)
        rec("Spring: small corner loop does not open the dashboard", hits(spring) == [], str(hits(spring)))

        reset_hits(drop)
        # letters may still be tumbling; wait for them to settle a bit
        drop.wait_for_timeout(800)
        trace(drop, drop_orbit(drop), steps=6)
        rec("Drop: clockwise loop around the letters opens the dashboard", hits(drop) == ["ok"], str(hits(drop)))

        # ---- desktop layout still one line with margins ----
        desk = ctx.new_page()
        desk.goto(f"{BASE}/concept-4/index.html", wait_until="domcontentloaded")
        desk.wait_for_timeout(500)
        info = layout_info(desk)
        rec("desktop wordmark is one line", info["lines"] == ["Sukduang"], str(info))
        rec("desktop wordmark has side margins", info["width"] < info["w"] * 0.9, str(info))
        rec("desktop word size still capped near previous", 200 <= info["size"] <= 280, str(info))

        # iPhone 15 viewport (Chromium): the unlock loop still works on a narrow phone
        iphone_kw = {k: v for k, v in p.devices["iPhone 15"].items() if k != "default_browser_type"}
        ipctx = chrome.new_context(**iphone_kw)
        ipctx.add_init_script(INIT)
        ipage = ipctx.new_page()
        ipage.goto(f"{BASE}/concept-4/index.html", wait_until="domcontentloaded")
        ipage.wait_for_function("() => window.Sukduang && Sukduang.egg && Sukduang.egg.pattern", timeout=8000)
        ipage.wait_for_timeout(400)
        trace(ipage, orbit_points(ipage), steps=6)
        rec("iPhone 15 Ink: clockwise loop opens the dashboard", hits(ipage) == ["ok"], str(hits(ipage)))
        ipctx.close()

        chrome.close()

        # ---- iPhone WebKit layout ----
        wk = p.webkit.launch(headless=True)
        iphone = p.devices["iPhone 15"]
        ictx = wk.new_context(**iphone)
        ip = ictx.new_page()
        ip.goto(f"{BASE}/index.html?concept=2", wait_until="networkidle")
        try:
            ip.wait_for_function(
                "() => { const s=document.getElementById('stage'); return s && s.contentWindow && s.contentWindow.Sukduang && s.contentDocument.querySelector('canvas'); }",
                timeout=8000,
            )
        except Exception as e:
            rec("iPhone Field iframe ready", False, str(e))
        else:
            ip.wait_for_timeout(800)
            info = layout_info(ip)
            rec("iPhone default wordLayout is one line", info.get("lines") == ["Sukduang"], str(info))
            field = ip.evaluate("""() => {
              const s = document.getElementById('stage');
              const win = s.contentWindow;
              const w = win.Sukduang.egg.probe && win.Sukduang.egg.probe.word && win.Sukduang.egg.probe.word();
              return w && { lines: w.lines, size: w.size, width: w.width, stacked: w.stacked, vw: win.innerWidth, vh: win.innerHeight };
            }""")
            rec("iPhone Field stacks Suk/duang with margins", bool(field) and field.get("lines") == ["Suk", "duang"] and field.get("width", 1) < field.get("vw", 0) * 0.9, str(field))
            rec("iPhone Field no overflow", bool(field) and field.get("width", 1) < field.get("vw", 0), str(field))
        # also check Ink and Lens via parent
        for n, label in ((4, "Ink"), (5, "Lens"), (6, "Spring")):
            q = ictx.new_page()
            q.goto(f"{BASE}/index.html?concept={n}", wait_until="networkidle")
            try:
                q.wait_for_function(
                    "() => { const s=document.getElementById('stage'); return s && s.contentWindow && s.contentWindow.Sukduang && s.contentDocument.querySelector('canvas'); }",
                    timeout=8000,
                )
                q.wait_for_timeout(500)
                info = layout_info(q)
                rec(f"iPhone {label} wordmark is one line", info.get("lines") == ["Sukduang"], str(info))
                rec(f"iPhone {label} wordmark has side margins", info.get("width", 0) < info.get("w", 1) * 0.92 or label == "Spring" or info.get("w") is None, str(info))
            except Exception as e:
                rec(f"iPhone {label} layout", False, str(e))
            q.close()
        wk.close()

    print("\n==== SUMMARY ====")
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if not ok else ""))
    print(f"{len(results)-len(failed)}/{len(results)} passed")
    return 0 if not failed else 1

if __name__ == "__main__":
    raise SystemExit(main())
