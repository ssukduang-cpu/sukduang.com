#!/usr/bin/env python3
"""Headless tests for the sukduang.com hero: one-line wordmark, physics eggs, kavi."""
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
SHOTS = Path("/workspace/hero-iphone/physics")
INIT = """
window.__eggHits = [];
window.__sukduangEgg = function (x) { window.__eggHits.push(x || 'ok'); };
"""

def serve():
    os.chdir(ROOT)
    class S(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True
    httpd = S(("127.0.0.1", PORT), http.server.SimpleHTTPRequestHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd

def dispatch(page, sel, typ, x, y, buttons=None, pointer_type="mouse"):
    if buttons is None:
        buttons = 0 if typ == "pointerup" else 1
    page.evaluate(
        """([sel, typ, x, y, buttons, pointerType]) => {
          const el = document.querySelector(sel);
          el.dispatchEvent(new PointerEvent(typ, {
            bubbles: true, cancelable: true, composed: true,
            pointerId: 1, pointerType, isPrimary: true,
            clientX: x, clientY: y, buttons, button: 0
          }));
        }""",
        [sel, typ, x, y, buttons, pointer_type],
    )

def hits(page):
    return page.evaluate("window.__eggHits || []")

def reset_hits(page):
    page.evaluate("window.__eggHits = []")

def layout_info(page):
    return page.evaluate(
        """() => {
          const stage = document.getElementById('stage');
          const win = stage && stage.contentWindow ? stage.contentWindow : window;
          const doc = stage && stage.contentDocument ? stage.contentDocument : document;
          const canvas = doc.querySelector('canvas');
          const ctx = canvas.getContext('2d');
          const L = win.Sukduang.wordLayout(ctx, win.innerWidth, win.innerHeight);
          return {
            lines: L.lines, size: L.size, width: L.width, stacked: L.stacked,
            w: win.innerWidth, h: win.innerHeight,
            overflow: (L.width || 0) - win.innerWidth
          };
        }"""
    )

def field_word(page):
    return page.evaluate(
        """() => {
          const stage = document.getElementById('stage');
          const win = stage && stage.contentWindow ? stage.contentWindow : window;
          const w = win.Sukduang.egg.probe && win.Sukduang.egg.probe.word && win.Sukduang.egg.probe.word();
          return w && { lines: w.lines, size: w.size, width: w.width, stacked: w.stacked,
                        vw: win.innerWidth, vh: win.innerHeight };
        }"""
    )

def wait_iframe(page):
    page.wait_for_function(
        "() => { const s=document.getElementById('stage'); return s && s.contentWindow && s.contentWindow.Sukduang && s.contentDocument.querySelector('canvas'); }",
        timeout=8000,
    )

def loop_points(cx, cy, r, n=36):
    pts = []
    for i in range(n + 1):
        a = -math.pi / 2 + (i / n) * math.pi * 2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def mouse_path(page, points, steps=8, up=True, delay=16):
    x0, y0 = points[0]
    page.mouse.move(x0, y0)
    page.mouse.down()
    page.wait_for_timeout(20)
    for a, b in zip(points, points[1:]):
        for i in range(1, steps + 1):
            t = i / steps
            page.mouse.move(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            page.wait_for_timeout(delay)
    if up:
        page.mouse.up()
        page.wait_for_timeout(250)

def pointer_path(page, points, steps=8, up=True, delay=16, pointer_type="touch"):
    x0, y0 = points[0]
    dispatch(page, "canvas", "pointerdown", x0, y0, 1, pointer_type)
    page.wait_for_timeout(20)
    for a, b in zip(points, points[1:]):
        for i in range(1, steps + 1):
            t = i / steps
            dispatch(page, "canvas", "pointermove", a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 1, pointer_type)
            page.wait_for_timeout(delay)
    if up:
        last = points[-1]
        dispatch(page, "canvas", "pointerup", last[0], last[1], 0, pointer_type)
        page.wait_for_timeout(250)

def cdp_touch_path(page, points, steps=8, up=True, delay=16):
    client = page.context.new_cdp_session(page)
    def send(typ, x, y):
        client.send("Input.dispatchTouchEvent", {"type": typ, "touchPoints": [{"x": x, "y": y, "id": 1}]})
    x0, y0 = points[0]
    send("touchStart", x0, y0)
    page.wait_for_timeout(20)
    for a, b in zip(points, points[1:]):
        for i in range(1, steps + 1):
            t = i / steps
            send("touchMove", a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            page.wait_for_timeout(delay)
    if up:
        last = points[-1]
        send("touchEnd", last[0], last[1])
        # some Chromium builds want an empty touchEnd
        try:
            client.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        except Exception:
            pass
        page.wait_for_timeout(250)
    return client

def wait_drop_landed(page, timeout=15000):
    page.wait_for_function(
        """() => window.Sukduang && Sukduang.egg && Sukduang.egg.probe && Sukduang.egg.probe.drop && Sukduang.egg.probe.drop().length === 8""",
        timeout=8000,
    )
    page.wait_for_function(
        """() => {
          const s = Sukduang.egg.probe.drop().find(l => l.ch === 'S');
          return s && s.y > innerHeight * 0.45 && Math.abs(s.vy) < 2;
        }""",
        timeout=timeout,
    )
    page.wait_for_timeout(300)

def open_concept(ctx, n):
    pg = ctx.new_page()
    pg.goto(f"{BASE}/concept-{n}/index.html", wait_until="domcontentloaded")
    pg.wait_for_function("() => window.Sukduang && Sukduang.egg", timeout=8000)
    pg.wait_for_timeout(400)
    return pg

def main():
    serve()
    SHOTS.mkdir(parents=True, exist_ok=True)
    results = []
    def rec(name, ok, detail=""):
        results.append((name, ok, detail))
        print(("PASS" if ok else "FAIL"), name, detail)

    with sync_playwright() as p:
        chrome = p.chromium.launch(headless=True, executable_path="/usr/bin/google-chrome-stable", args=["--no-sandbox"])
        ctx = chrome.new_context(viewport={"width": 1280, "height": 800})
        ctx.add_init_script(INIT)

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
        except Exception:
            pass
        rec("lone A still changes palette", "palette=a" in page3.url, page3.url)

        robots = page.evaluate("document.querySelector('meta[name=robots]') && document.querySelector('meta[name=robots]').content")
        rec("live pages are not noindex", robots in (None, "", False), str(robots))

        # ---- desktop typographic wordmark: one line, never stacked ----
        desk = ctx.new_page()
        desk.goto(f"{BASE}/concept-4/index.html", wait_until="domcontentloaded")
        desk.wait_for_timeout(500)
        info = layout_info(desk)
        rec("desktop wordmark is one line", info["lines"] == ["Sukduang"] and info.get("stacked") is False, str(info))
        rec("desktop wordmark has side margins", info["width"] < info["w"] * 0.9, str(info))
        rec("desktop word size still capped near previous", 200 <= info["size"] <= 280, str(info))

        for n, label in ((2, "Field"), (5, "Lens"), (6, "Spring")):
            pg = ctx.new_page()
            pg.goto(f"{BASE}/concept-{n}/index.html", wait_until="domcontentloaded")
            pg.wait_for_timeout(500)
            info = layout_info(pg)
            rec(f"desktop {label} wordmark is one line", info["lines"] == ["Sukduang"] and info.get("stacked") is False, str(info))
            pg.close()

        # ---- Field: clockwise loop around the name ----
        field = open_concept(ctx, 2)
        field.wait_for_function("() => Sukduang.egg.probe && Sukduang.egg.probe.size", timeout=8000)
        dispatch(field, "canvas", "pointerdown", 400, 400)
        for i in range(20):
            dispatch(field, "canvas", "pointermove", 400 + (i % 2) * 80, 400 + (i % 3) * 30)
            field.wait_for_timeout(12)
        dispatch(field, "canvas", "pointerup", 480, 430, 0)
        field.wait_for_timeout(200)
        rec("Field accidental scribble does not fire", hits(field) == [], str(hits(field)))

        reset_hits(field)
        size = field.evaluate("Sukduang.egg.probe.size()")
        r = max(90, min(size["W"], size["H"]) * 0.22)
        pts = loop_points(size["W"] / 2, size["H"] / 2, r)
        mouse_path(field, pts, steps=2, delay=12)
        rec("Field: loop around the name", hits(field) == ["ok"], str(hits(field)) + f" r={r}")

        # ---- Ink: hold 1800ms at the word center ----
        ink = open_concept(ctx, 4)
        ink.wait_for_function("() => Sukduang.egg.probe && Sukduang.egg.probe.heart", timeout=8000)
        h = ink.evaluate("Sukduang.egg.probe.heart()")
        dispatch(ink, "canvas", "pointerdown", 40, 40)
        ink.wait_for_timeout(400)
        dispatch(ink, "canvas", "pointerup", 40, 40, 0)
        rec("Ink short press in the corner does not fire", hits(ink) == [], str(hits(ink)))
        dispatch(ink, "canvas", "pointerdown", h["x"], h["y"])
        ink.wait_for_timeout(700)
        dispatch(ink, "canvas", "pointerup", h["x"], h["y"], 0)
        rec("Ink short hold at heart does not fire", hits(ink) == [], str(hits(ink)))
        dispatch(ink, "canvas", "pointerdown", h["x"], h["y"])
        ink.wait_for_timeout(2000)
        rec("Ink: hold at the word center", hits(ink) == ["ok"], str(hits(ink)))
        dispatch(ink, "canvas", "pointerup", h["x"], h["y"], 0)

        # ---- Lens: hold 1800ms on S ----
        lens = open_concept(ctx, 5)
        lens.wait_for_function("() => Sukduang.egg.probe && Sukduang.egg.probe.s", timeout=8000)
        s = lens.evaluate("Sukduang.egg.probe.s()")
        dispatch(lens, "canvas", "pointerdown", 40, 40)
        lens.wait_for_timeout(400)
        dispatch(lens, "canvas", "pointerup", 40, 40, 0)
        rec("Lens tap in the corner does not fire", hits(lens) == [], str(hits(lens)))
        dispatch(lens, "canvas", "pointerdown", s["x"], s["y"])
        lens.wait_for_timeout(700)
        dispatch(lens, "canvas", "pointerup", s["x"], s["y"], 0)
        rec("Lens short hold on S does not fire", hits(lens) == [], str(hits(lens)))
        dispatch(lens, "canvas", "pointerdown", s["x"], s["y"])
        lens.wait_for_timeout(2000)
        rec("Lens: hold on the letter S", hits(lens) == ["ok"], str(hits(lens)))
        dispatch(lens, "canvas", "pointerup", s["x"], s["y"], 0)

        # ---- Spring: pull g down past the threshold ----
        spring = open_concept(ctx, 6)
        spring.wait_for_function(
            "() => Sukduang.egg.probe && Sukduang.egg.probe.letters && Sukduang.egg.probe.letters().length === 8",
            timeout=8000,
        )
        g = spring.evaluate("Sukduang.egg.probe.letters().find(l => l.ch === 'g')")
        thresh = spring.evaluate("Math.max(140, innerHeight * 0.28)")
        # a short tug should not fire
        mouse_path(spring, [(g["x"], g["y"]), (g["x"], g["y"] + 60)], steps=6, delay=16)
        rec("Spring short tug on g does not fire", hits(spring) == [], str(hits(spring)))
        g = spring.evaluate("Sukduang.egg.probe.letters().find(l => l.ch === 'g')")
        mouse_path(spring, [(g["x"], g["y"]), (g["x"], g["y"] + thresh + 40)], steps=10, delay=20)
        rec("Spring: pull g down", hits(spring) == ["ok"], str(hits(spring)) + f" thresh={thresh}")

        # ---- Drop: wait for S to land, then toss it up ----
        drop = open_concept(ctx, 1)
        wait_drop_landed(drop)
        s = drop.evaluate("Sukduang.egg.probe.drop().find(l => l.ch === 'S')")
        # sideways toss, stay well below the top band
        mouse_path(drop, [(s["x"], s["y"]), (s["x"] + 120, s["y"] - 8)], steps=8, delay=16)
        drop.wait_for_timeout(400)
        rec("Drop accidental sideways toss does not fire", hits(drop) == [], str(hits(drop)))
        drop.wait_for_timeout(800)
        s = drop.evaluate("Sukduang.egg.probe.drop().find(l => l.ch === 'S')")
        top = drop.evaluate("innerHeight * 0.08")
        mouse_path(drop, [(s["x"], s["y"]), (s["x"], top)], steps=16, delay=20, up=False)
        drop.wait_for_timeout(400)
        rec("Drop: toss S up to the top", hits(drop) == ["ok"], str(hits(drop)) + f" S={s} top={top}")
        drop.mouse.up()

        chrome.close()

        # ---- iPhone 15 Chromium: one-line Field + real-touch drag of S and pull of g ----
        iphone = p.devices["iPhone 15"]
        chrome2 = p.chromium.launch(headless=True, executable_path="/usr/bin/google-chrome-stable", args=["--no-sandbox"])
        ictx = chrome2.new_context(**iphone)
        ictx.add_init_script(INIT)

        ip = ictx.new_page()
        ip.goto(f"{BASE}/index.html?concept=2", wait_until="networkidle")
        try:
            wait_iframe(ip)
            ip.wait_for_timeout(900)
            info = layout_info(ip)
            rec("iPhone 15 default wordLayout is one line", info.get("lines") == ["Sukduang"] and info.get("stacked") is False, str(info))
            rec("iPhone 15 default wordmark has side margins", info.get("width", 1) < info.get("w", 0) * 0.9, str(info))
            rec("iPhone 15 default wordmark no overflow", info.get("width", 1) < info.get("w", 0), str(info))
            fieldw = field_word(ip)
            rec("iPhone 15 Field is one line, not stacked", bool(fieldw) and fieldw.get("lines") == ["Sukduang"] and fieldw.get("stacked") is False, str(fieldw))
            rec("iPhone 15 Field no overflow", bool(fieldw) and fieldw.get("width", 1) < fieldw.get("vw", 0), str(fieldw))
            rec("iPhone 15 Field stays legible (size)", bool(fieldw) and fieldw.get("size", 0) >= 48, str(fieldw))
            ip.screenshot(path=str(SHOTS / "iphone-15-field.png"), full_page=False)
            rec("iPhone 15 Field screenshot saved", (SHOTS / "iphone-15-field.png").exists(), str(SHOTS / "iphone-15-field.png"))
        except Exception as e:
            rec("iPhone 15 Field iframe ready", False, str(e))

        for n, label in ((4, "Ink"), (5, "Lens"), (6, "Spring"), (1, "Drop")):
            q = ictx.new_page()
            q.goto(f"{BASE}/index.html?concept={n}", wait_until="networkidle")
            try:
                wait_iframe(q)
                q.wait_for_timeout(500)
                info = layout_info(q)
                rec(f"iPhone 15 {label} wordLayout is one line", info.get("lines") == ["Sukduang"] and info.get("stacked") is False, str(info))
                rec(f"iPhone 15 {label} wordmark no overflow", info.get("width", 1) < info.get("w", 0), str(info))
            except Exception as e:
                rec(f"iPhone 15 {label} layout", False, str(e))
            q.close()

        # real-touch CDP on concept pages (no iframe)
        drop_t = ictx.new_page()
        drop_t.goto(f"{BASE}/concept-1/index.html", wait_until="domcontentloaded")
        try:
            wait_drop_landed(drop_t)
            s = drop_t.evaluate("Sukduang.egg.probe.drop().find(l => l.ch === 'S')")
            top = drop_t.evaluate("innerHeight * 0.08")
            cdp_touch_path(drop_t, [(s["x"], s["y"]), (s["x"], top)], steps=16, delay=20, up=False)
            drop_t.wait_for_timeout(500)
            rec("Chromium iPhone real-touch toss of S", hits(drop_t) == ["ok"], str(hits(drop_t)) + f" S={s} top={top}")
            try:
                cdp_touch_path(drop_t, [(s["x"], top)], steps=1, delay=10, up=True)
            except Exception:
                pass
        except Exception as e:
            rec("Chromium iPhone real-touch toss of S", False, str(e))

        spring_t = ictx.new_page()
        spring_t.goto(f"{BASE}/concept-6/index.html", wait_until="domcontentloaded")
        try:
            spring_t.wait_for_function(
                "() => Sukduang.egg.probe && Sukduang.egg.probe.letters && Sukduang.egg.probe.letters().length === 8",
                timeout=8000,
            )
            g = spring_t.evaluate("Sukduang.egg.probe.letters().find(l => l.ch === 'g')")
            thresh = spring_t.evaluate("Math.max(140, innerHeight * 0.28)")
            cdp_touch_path(spring_t, [(g["x"], g["y"]), (g["x"], g["y"] + thresh + 50)], steps=12, delay=20, up=True)
            rec("Chromium iPhone real-touch pull of g", hits(spring_t) == ["ok"], str(hits(spring_t)) + f" thresh={thresh}")
        except Exception as e:
            rec("Chromium iPhone real-touch pull of g", False, str(e))

        chrome2.close()

        # ---- WebKit iPhone 15: layout + pointer/touch sequences ----
        wk = p.webkit.launch(headless=True)
        wctx = wk.new_context(**iphone)
        wctx.add_init_script(INIT)
        wp = wctx.new_page()
        wp.goto(f"{BASE}/index.html?concept=2", wait_until="networkidle")
        try:
            wait_iframe(wp)
            wp.wait_for_timeout(900)
            info = layout_info(wp)
            rec("WebKit iPhone Field wordLayout is one line", info.get("lines") == ["Sukduang"] and info.get("stacked") is False, str(info))
            fieldw = field_word(wp)
            rec("WebKit iPhone Field is one line, not stacked", bool(fieldw) and fieldw.get("lines") == ["Sukduang"] and fieldw.get("stacked") is False, str(fieldw))
            wp.screenshot(path=str(SHOTS / "iphone-15-field-webkit.png"), full_page=False)
        except Exception as e:
            rec("WebKit iPhone Field layout", False, str(e))

        wdrop = wctx.new_page()
        wdrop.goto(f"{BASE}/concept-1/index.html", wait_until="domcontentloaded")
        try:
            wait_drop_landed(wdrop)
            s = wdrop.evaluate("Sukduang.egg.probe.drop().find(l => l.ch === 'S')")
            top = wdrop.evaluate("innerHeight * 0.08")
            pointer_path(wdrop, [(s["x"], s["y"]), (s["x"], top)], steps=16, delay=20, up=False, pointer_type="touch")
            wdrop.wait_for_timeout(500)
            rec("WebKit iPhone touch toss of S", hits(wdrop) == ["ok"], str(hits(wdrop)) + f" S={s}")
            pointer_path(wdrop, [(s["x"], top)], steps=1, delay=10, up=True, pointer_type="touch")
        except Exception as e:
            rec("WebKit iPhone touch toss of S", False, str(e))

        wspring = wctx.new_page()
        wspring.goto(f"{BASE}/concept-6/index.html", wait_until="domcontentloaded")
        try:
            wspring.wait_for_function(
                "() => Sukduang.egg.probe && Sukduang.egg.probe.letters && Sukduang.egg.probe.letters().length === 8",
                timeout=8000,
            )
            g = wspring.evaluate("Sukduang.egg.probe.letters().find(l => l.ch === 'g')")
            thresh = wspring.evaluate("Math.max(140, innerHeight * 0.28)")
            pointer_path(wspring, [(g["x"], g["y"]), (g["x"], g["y"] + thresh + 50)], steps=12, delay=20, up=True, pointer_type="touch")
            rec("WebKit iPhone touch pull of g", hits(wspring) == ["ok"], str(hits(wspring)))
        except Exception as e:
            rec("WebKit iPhone touch pull of g", False, str(e))
        wk.close()

    print("\n==== SUMMARY ====")
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if not ok else ""))
    print(f"{len(results)-len(failed)}/{len(results)} passed")
    return 0 if not failed else 1

if __name__ == "__main__":
    raise SystemExit(main())
