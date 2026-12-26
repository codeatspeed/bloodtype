"""Draws the pictures of the README and docs/brand/social.png in Chromium, from the pages and fonts in docs/.

    .venv/bin/python scripts/build_pictures.py        (needs Playwright with Chromium)
"""
import functools
import http.server
import pathlib
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
STYLE = """body { width: 1200px; padding: 64px 72px 72px; background: radial-gradient(90% 90% at 78% 112%, #5a0509, transparent 70%) #040202; }
h2 { font-size: 92px; line-height: .95; margin: 0 0 34px -.03em; } .panel, .prose { box-shadow: 0 0 110px -14px rgb(214 8 14 / .55); }
#secrets, #logs { font-size: 21px } #trojan { font-size: 23px } .prose textarea { font-size: 25px; line-height: 1.62 } .cap label { display: none }"""
# For each picture: its heading, and the editor of the playground that it shows.
CARDS = {
    "secrets": ("Sharing your screen?", "secrets"),
    "logs": ("Find the error.", "logs"),
    "trojan": ("This passed review.", "trojan"),
    "slop": ("Sounds familiar?", "slop"),
}


def main():
    handler = functools.partial(type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=ROOT / "docs")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as p:
        browser = p.chromium.launch()

        def page(name, width, height, scale):
            tab = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=scale, reduced_motion="reduce")
            tab.goto(url + name)
            tab.wait_for_selector("[data-typed]")
            tab.evaluate("document.fonts.ready.then(() => true)")
            return tab

        for name, (heading, editor) in CARDS.items():
            tab = page("playground.html", 1200, 800, 1.5)
            tab.add_style_tag(content=STYLE)
            tab.evaluate("""([heading, id]) => {
                const box = document.getElementById(id).parentElement, h2 = Object.assign(document.createElement('h2'), {textContent: heading})
                document.body.replaceChildren(h2, box); fit(document.getElementById(id)) }""", [heading, editor])
            tab.evaluate("document.fonts.ready.then(() => true)")
            tab.evaluate("document.querySelectorAll('textarea').forEach(fit)")
            tab.locator("body").screenshot(path=ROOT / f"assets/{name}.png")
        tab = page("index.html", 1280, 640, 1.5)
        tab.add_style_tag(content=".home .hero { height: 640px } .home nav a:not(:first-child), .go { display: none !important } .home .pitch { padding-top: 88px } .home .hero .drip { mask-image: none }")
        tab.screenshot(path=ROOT / "docs/brand/social.png")
        tab = page("index.html", 1280, 1000, 1.5)
        top, bottom = tab.evaluate("['#names', '#compare'].map((s, i) => { const r = document.querySelector(s).getBoundingClientRect(); return scrollY + (i ? r.bottom + 36 : r.top - 36) })")
        tab.screenshot(path=ROOT / "assets/voice.png", full_page=True, clip={"x": 0, "y": top, "width": 1280, "height": bottom - top})
        tab = page("index.html", 1280, 1000, 1.5)
        top, bottom = tab.evaluate("(() => { const r = document.querySelector('.lists').getBoundingClientRect(); return [scrollY + r.top - 24, scrollY + r.bottom + 24] })()")
        tab.screenshot(path=ROOT / "assets/lists.png", full_page=True, clip={"x": 0, "y": top, "width": 1280, "height": bottom - top})
    server.shutdown()


if __name__ == "__main__":
    main()
