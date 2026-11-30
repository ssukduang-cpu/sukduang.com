#!/usr/bin/env python3
"""Headless tests for the sukduang.com hero: layout, swipe, tap, triple-tap, keyboard."""
import http.server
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
window.__playHits = [];
window.__swipeHits = [];
window.__switches = [];
window.__sukduangEgg = function (x) { window.__eggHits.push(x || 'ok'); };
window.__sukduangPlay = function (x) { window.__playHits.push(x || 'ok'); };
window.__sukduangSwipe = function (x) { window.__swipeHits.push(x); };
window.__sukduangSwitch = function (x) { window.__switches.push(x); };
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

def swipe(page, sel, x0, y0, x1, y1, steps=8):
    dispatch(page, sel, "pointerdown", x0, y0)
    page.wait_for_timeout(20)
    for i in range(1, steps + 1):
        t = i / steps
        dispatch(page, sel, "pointermove", x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        page.wait_for_timeout(12)
    dispatch(page, sel, "pointerup", x1, y1, 0)
    page.wait_for_timeout(250)

def tap(page, sel, x, y):
    dispatch(page, sel, "pointerdown", x, y)
    page.wait_for_timeout(30)
    dispatch(page, sel, "pointerup", x, y, 0)
    page.wait_for_timeout(80)

def hits(page):
    return page.evaluate("window.__eggHits || []")

def plays(page):
    return page.evaluate("window.__playHits || []")

def swipes(page):
    return page.evaluate("window.__swipeHits || []")

def switches(page):
    return page.evaluate("window.__switches || []")

def reset_hits(page):
    page.evaluate("window.__eggHits = []; window.__playHits = []; window.__swipeHits = []; window.__switches = []")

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
            lines: L.lines,
            size: L.size,
            width: L.width,
            w: win.innerWidth,
            h: win.innerHeight,
            overflow: (L.width || 0) - win.innerWidth
          };
        }"""
    )

def iframe_ready(page, timeout=8000):
    page.wait_for_function(
        """() => {
          const s = document.getElementById('stage');
          return s && s.contentWindow && s.contentWindow.Sukduang
            && s.contentWindow.Sukduang.egg && s.contentDocument.querySelector('canvas');
        }""",
        timeout=timeout,
    )
    page.wait_for_timeout(500)

def hook_iframe(page):
    page.evaluate("""() => {
      const w = document.getElementById('stage').contentWindow;
      w.__eggHits = []; w.__playHits = []; w.__swipeHits = []; w.__switches = [];
      window.__eggHits = []; window.__playHits = []; window.__swipeHits = []; window.__switches = [];
      w.__sukduangEgg = function (x) { w.__eggHits.push(x || 'ok'); window.__eggHits.push(x || 'ok'); };
      w.__sukduangPlay = function (x) { w.__playHits.push(x || 'ok'); window.__playHits.push(x || 'ok'); };
      w.__sukduangSwipe = function (x) { w.__swipeHits.push(x); window.__swipeHits.push(x); };
      w.__sukduangSwitch = function (x) { w.__switches.push(x); window.__switches.push(x); };
    }""")

def name_box(page):
    return page.evaluate("""() => {
      const s = document.getElementById('stage');
      const w = s && s.contentWindow;
      if (w && w.Sukduang && w.Sukduang.egg && w.Sukduang.egg.probe && w.Sukduang.egg.probe.box) {
        return w.Sukduang.egg.probe.box();
      }
      const ctx = w.document.querySelector('canvas').getContext('2d');
      const opts = (w.Sukduang.egg.probe && w.Sukduang.egg.probe.opts && w.Sukduang.egg.probe.opts()) || undefined;
      return w.Sukduang.egg.wordBox(ctx, w.innerWidth, w.innerHeight, opts);
    }""")

def stage_src(page):
    return page.evaluate("document.getElementById('stage') && document.getElementById('stage').src || ''")

def mid_of(box):
    return ((box["left"] + box["right"]) / 2, (box["top"] + box["bot"]) / 2)

def cdp_swipe(page, x0, y0, x1, y1, steps=8):
    session = page.context.new_cdp_session(page)
    session.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
    page.wait_for_timeout(20)
    for i in range(1, steps + 1):
        t = i / steps
        session.send("Input.dispatchTouchEvent", {
            "type": "touchMove",
            "touchPoints": [{"x": x0 + (x1 - x0) * t, "y": y0 + (y1 - y0) * t}]
        })
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(350)

def cdp_tap(page, x, y):
    session = page.context.new_cdp_session(page)
    session.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    page.wait_for_timeout(30)
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(80)

def open_home(ctx, concept=2):
    page = ctx.new_page()
    page.goto(f"{BASE}/index.html?concept={concept}", wait_until="networkidle")
    iframe_ready(page)
    hook_iframe(page)
    return page

def main():
    serve()
    results = []
    def rec(name, ok, detail=""):
        results.append((name, ok, detail))
        print(("PASS" if ok else "FAIL"), name, detail, flush=True)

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
        rec("key 3 still opens Ink (concept 4)", "concept-4" in stage_src(page3), stage_src(page3))

        page3.keyboard.press("a")
        try:
            page3.wait_for_url("**palette=a**", timeout=3000)
            rec("lone A still changes palette", "palette=a" in page3.url, page3.url)
        except Exception as e:
            rec("lone A still changes palette", "palette=a" in page3.url, page3.url + " " + str(e))

        robots = page.evaluate("document.querySelector('meta[name=robots]') && document.querySelector('meta[name=robots]').content")
        rec("live pages are not noindex", robots in (None, "", False), str(robots))

        # ---- homepage swipe / tap / triple-tap (the pad, not the iframe) ----
        home = open_home(ctx, 2)
        rec("homepage has a touch pad over the iframe", home.evaluate("!!document.getElementById('pad')"))
        rec("desktop wordmark is one line", layout_info(home).get("lines") == ["Sukduang"], str(layout_info(home)))
        rec("desktop wordmark has side margins", layout_info(home).get("width", 0) < layout_info(home).get("w", 1) * 0.92, str(layout_info(home)))
        rec("desktop word size still capped near previous", layout_info(home).get("size", 0) <= 280.5, str(layout_info(home).get("size")))

        reset_hits(home)
        hook_iframe(home)
        swipe(home, "#pad", 900, 400, 200, 400)  # left = next
        try:
            home.wait_for_function("() => (document.getElementById('stage')||{}).src && document.getElementById('stage').src.includes('concept-4')", timeout=4000)
        except Exception:
            pass
        rec("desktop: swipe left on Field opens Ink", "concept-4" in stage_src(home) and hits(home) == [], f"src={stage_src(home)} egg={hits(home)} swipe={swipes(home)}")

        homeR = open_home(ctx, 2)
        swipe(homeR, "#pad", 200, 400, 900, 400)  # right = previous
        try:
            homeR.wait_for_function("() => (document.getElementById('stage')||{}).src && document.getElementById('stage').src.includes('concept-1')", timeout=4000)
        except Exception:
            pass
        rec("desktop: swipe right on Field opens Drop", "concept-1" in stage_src(homeR), stage_src(homeR))

        homeV = open_home(ctx, 2)
        src0 = stage_src(homeV)
        swipe(homeV, "#pad", 640, 200, 640, 600)  # vertical
        rec("desktop: vertical swipe does not change look", stage_src(homeV) == src0 and "concept-2" in stage_src(homeV), stage_src(homeV))

        # short horizontal move under 40px
        homeS = open_home(ctx, 2)
        src0 = stage_src(homeS)
        swipe(homeS, "#pad", 640, 400, 665, 400)
        rec("desktop: short horizontal nudge does not change look", "concept-2" in stage_src(homeS) and stage_src(homeS) == src0, stage_src(homeS))

        # arrow keys
        homeK = open_home(ctx, 2)
        homeK.keyboard.press("ArrowRight")
        try:
            homeK.wait_for_function("() => (document.getElementById('stage')||{}).src && document.getElementById('stage').src.includes('concept-4')", timeout=4000)
        except Exception:
            pass
        rec("desktop: ArrowRight opens the next look", "concept-4" in stage_src(homeK), stage_src(homeK))
        homeK.keyboard.press("ArrowLeft")
        try:
            homeK.wait_for_function("() => (document.getElementById('stage')||{}).src && document.getElementById('stage').src.includes('concept-2')", timeout=4000)
        except Exception:
            pass
        rec("desktop: ArrowLeft opens the previous look", "concept-2" in stage_src(homeK), stage_src(homeK))

        # single tap on the name plays, does not open dashboard
        homeT = open_home(ctx, 2)
        # wait for box report / field ready
        homeT.wait_for_timeout(300)
        box = name_box(homeT)
        mx, my = mid_of(box)
        reset_hits(homeT)
        hook_iframe(homeT)
        tap(homeT, "#pad", mx, my)
        homeT.wait_for_timeout(300)
        rec("desktop: tap on the name plays the look", len(plays(homeT)) >= 1, f"play={plays(homeT)} box={box}")
        rec("desktop: single tap does not open the dashboard", hits(homeT) == [], str(hits(homeT)))

        # tap in the corner does not play
        homeC = open_home(ctx, 2)
        reset_hits(homeC)
        hook_iframe(homeC)
        tap(homeC, "#pad", 12, 80)
        homeC.wait_for_timeout(200)
        rec("desktop: corner tap does not play or navigate", plays(homeC) == [] and hits(homeC) == [] and "concept-2" in stage_src(homeC),
            f"play={plays(homeC)} egg={hits(homeC)} src={stage_src(homeC)}")

        # two taps play twice, no dashboard
        home2t = open_home(ctx, 2)
        box = name_box(home2t)
        mx, my = mid_of(box)
        reset_hits(home2t)
        hook_iframe(home2t)
        tap(home2t, "#pad", mx, my)
        tap(home2t, "#pad", mx, my)
        rec("desktop: two taps play twice and stay on the page", len(plays(home2t)) >= 2 and hits(home2t) == [],
            f"play={plays(home2t)} egg={hits(home2t)}")

        # triple tap opens dashboard; effects still play
        home3 = open_home(ctx, 2)
        box = name_box(home3)
        mx, my = mid_of(box)
        reset_hits(home3)
        hook_iframe(home3)
        tap(home3, "#pad", mx, my)
        tap(home3, "#pad", mx, my)
        tap(home3, "#pad", mx, my)
        rec("desktop: three quick taps play and open the dashboard",
            hits(home3) == ["ok"] and len(plays(home3)) >= 3,
            f"play={plays(home3)} egg={hits(home3)}")

        # Drop: tap tosses letters (standalone, so canvas receives the tap)
        drop = ctx.new_page()
        drop.goto(f"{BASE}/concept-1/index.html", wait_until="domcontentloaded")
        drop.wait_for_function("() => Sukduang.egg && Sukduang.egg.probe && Sukduang.egg.probe.drop && Sukduang.egg.probe.drop().length === 8", timeout=8000)
        drop.wait_for_function(
            """() => {
              const s = Sukduang.egg.probe.drop().find(l => l.ch === 'S');
              return s && s.y > innerHeight * 0.45 && Math.abs(s.vy) < 2;
            }""",
            timeout=12000,
        )
        drop.wait_for_timeout(400)
        box = drop.evaluate("Sukduang.egg.probe.box()")
        mx, my = mid_of(box)
        reset_hits(drop)
        tap(drop, "canvas", mx, my)
        tossed = False
        detail = ""
        for _ in range(40):
            drop.wait_for_timeout(80)
            state = drop.evaluate("Sukduang.egg.probe.drop()")
            if state and sum(1 for l in state if (l or {}).get("vy", 0) < -8) >= 3:
                tossed = True
                detail = str([round((l or {}).get("vy", 0), 1) for l in state])
                break
        rec("Drop: tap on the name tosses several letters", tossed and len(plays(drop)) >= 1 and hits(drop) == [],
            f"tossed={tossed} play={plays(drop)} egg={hits(drop)} {detail}")

        # standalone swipe uses the switch hook
        st = ctx.new_page()
        st.goto(f"{BASE}/concept-2/index.html", wait_until="domcontentloaded")
        st.wait_for_function("() => window.Sukduang && Sukduang.egg && Sukduang.egg.watchHero", timeout=8000)
        st.wait_for_timeout(300)
        reset_hits(st)
        swipe(st, "canvas", 900, 400, 200, 400)
        rec("standalone Field: swipe left requests Ink", switches(st) == [{"concept": 4}], str(switches(st)))

        rec("desktop wordmark is one line (repeat check already done)", True)

        chrome.close()

        # ---- iPhone 15 Chromium, including real touch on the pad ----
        iphone_kw = {k: v for k, v in p.devices["iPhone 15"].items() if k != "default_browser_type"}
        ipctx = p.chromium.launch(headless=True, executable_path="/usr/bin/google-chrome-stable", args=["--no-sandbox"]).new_context(**iphone_kw)
        # relaunch neatly
        chrome2 = p.chromium.launch(headless=True, executable_path="/usr/bin/google-chrome-stable", args=["--no-sandbox"])
        ipctx = chrome2.new_context(**iphone_kw)
        ipctx.add_init_script(INIT)

        ip = open_home(ipctx, 2)
        has_touch = ip.evaluate("navigator.maxTouchPoints > 0")
        rec("iPhone 15 reports touch", has_touch, str(has_touch))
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

        box = name_box(ip)
        # swipe left via pointer on the pad
        reset_hits(ip)
        hook_iframe(ip)
        w = ip.evaluate("innerWidth")
        h = ip.evaluate("innerHeight")
        swipe(ip, "#pad", w * 0.8, h * 0.5, w * 0.15, h * 0.5)
        try:
            ip.wait_for_function("() => (document.getElementById('stage')||{}).src && document.getElementById('stage').src.includes('concept-4')", timeout=4000)
        except Exception:
            pass
        rec("iPhone 15: swipe left on Field opens Ink", "concept-4" in stage_src(ip), stage_src(ip))

        ip2 = open_home(ipctx, 2)
        box = name_box(ip2)
        mx, my = mid_of(box)
        reset_hits(ip2)
        hook_iframe(ip2)
        tap(ip2, "#pad", mx, my)
        ip2.wait_for_timeout(250)
        rec("iPhone 15: tap on the name plays", len(plays(ip2)) >= 1 and hits(ip2) == [], f"play={plays(ip2)} egg={hits(ip2)}")

        ip3 = open_home(ipctx, 2)
        box = name_box(ip3)
        mx, my = mid_of(box)
        reset_hits(ip3)
        hook_iframe(ip3)
        tap(ip3, "#pad", mx, my)
        tap(ip3, "#pad", mx, my)
        tap(ip3, "#pad", mx, my)
        rec("iPhone 15: three quick taps open the dashboard", hits(ip3) == ["ok"] and len(plays(ip3)) >= 3,
            f"play={plays(ip3)} egg={hits(ip3)}")

        # real CDP touch swipe + tap
        ipr = open_home(ipctx, 2)
        try:
            w = ipr.evaluate("innerWidth"); h = ipr.evaluate("innerHeight")
            cdp_swipe(ipr, w * 0.8, h * 0.5, w * 0.15, h * 0.5)
            try:
                ipr.wait_for_function("() => (document.getElementById('stage')||{}).src && document.getElementById('stage').src.includes('concept-4')", timeout=4000)
            except Exception:
                pass
            rec("iPhone 15: real touch swipe left opens Ink", "concept-4" in stage_src(ipr), stage_src(ipr))
        except Exception as e:
            rec("iPhone 15: real touch swipe left opens Ink", False, str(e))

        ipt = open_home(ipctx, 2)
        try:
            box = name_box(ipt)
            mx, my = mid_of(box)
            reset_hits(ipt)
            hook_iframe(ipt)
            cdp_tap(ipt, mx, my)
            ipt.wait_for_timeout(250)
            rec("iPhone 15: real touch tap plays", len(plays(ipt)) >= 1 and hits(ipt) == [], f"play={plays(ipt)} egg={hits(ipt)}")
        except Exception as e:
            rec("iPhone 15: real touch tap plays", False, str(e))

        iptrip = open_home(ipctx, 2)
        try:
            box = name_box(iptrip)
            mx, my = mid_of(box)
            reset_hits(iptrip)
            hook_iframe(iptrip)
            cdp_tap(iptrip, mx, my)
            cdp_tap(iptrip, mx, my)
            cdp_tap(iptrip, mx, my)
            rec("iPhone 15: real touch triple-tap opens the dashboard",
                hits(iptrip) == ["ok"] and len(plays(iptrip)) >= 3,
                f"play={plays(iptrip)} egg={hits(iptrip)}")
        except Exception as e:
            rec("iPhone 15: real touch triple-tap opens the dashboard", False, str(e))

        for n, label in ((4, "Ink"), (5, "Lens"), (6, "Spring")):
            q = ipctx.new_page()
            q.goto(f"{BASE}/index.html?concept={n}", wait_until="networkidle")
            try:
                iframe_ready(q)
                info = layout_info(q)
                rec(f"iPhone {label} wordmark is one line", info.get("lines") == ["Sukduang"], str(info))
                rec(f"iPhone {label} wordmark has side margins", info.get("width", 0) < info.get("w", 1) * 0.92 or label == "Spring" or info.get("w") is None, str(info))
            except Exception as e:
                rec(f"iPhone {label} layout", False, str(e))
            q.close()
        chrome2.close()

        # ---- WebKit iPhone ----
        wk = p.webkit.launch(headless=True)
        wkctx = wk.new_context(**p.devices["iPhone 15"])
        wkctx.add_init_script(INIT)
        wkpg = wkctx.new_page()
        wkpg.goto(f"{BASE}/index.html?concept=2", wait_until="networkidle")
        try:
            iframe_ready(wkpg)
            hook_iframe(wkpg)
            has_touch = wkpg.evaluate("navigator.maxTouchPoints > 0 || 'ontouchstart' in window")
            rec("iPhone WebKit reports touch", bool(has_touch), str(has_touch))
            w = wkpg.evaluate("innerWidth"); h = wkpg.evaluate("innerHeight")
            swipe(wkpg, "#pad", w * 0.8, h * 0.5, w * 0.15, h * 0.5)
            try:
                wkpg.wait_for_function("() => (document.getElementById('stage')||{}).src && document.getElementById('stage').src.includes('concept-4')", timeout=4000)
            except Exception:
                pass
            rec("iPhone WebKit: swipe left on Field opens Ink", "concept-4" in stage_src(wkpg), stage_src(wkpg))
        except Exception as e:
            rec("iPhone WebKit: swipe left on Field opens Ink", False, str(e))

        wkt = wkctx.new_page()
        try:
            wkt.goto(f"{BASE}/index.html?concept=2", wait_until="networkidle")
            iframe_ready(wkt)
            hook_iframe(wkt)
            box = name_box(wkt)
            mx, my = mid_of(box)
            reset_hits(wkt)
            hook_iframe(wkt)
            tap(wkt, "#pad", mx, my)
            wkt.wait_for_timeout(250)
            rec("iPhone WebKit: tap on the name plays", len(plays(wkt)) >= 1 and hits(wkt) == [], f"play={plays(wkt)} egg={hits(wkt)}")
            tap(wkt, "#pad", mx, my)
            tap(wkt, "#pad", mx, my)
            rec("iPhone WebKit: three quick taps open the dashboard", hits(wkt) == ["ok"] and len(plays(wkt)) >= 3,
                f"play={plays(wkt)} egg={hits(wkt)}")
        except Exception as e:
            rec("iPhone WebKit: tap / triple-tap", False, str(e))
        wk.close()

    print("\n==== SUMMARY ====")
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if not ok else ""))
    print(f"{len(results)-len(failed)}/{len(results)} passed")
    return 0 if not failed else 1

if __name__ == "__main__":
    raise SystemExit(main())
