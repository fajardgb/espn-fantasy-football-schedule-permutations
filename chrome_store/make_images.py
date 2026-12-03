# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "pypdfium2"]
# ///
"""
Make the Chrome Web Store screenshots and promo tile.

Runs the real extension pages in headless Chrome against the anonymized demo
league (tests/fixtures/espn_completed_season.json), so the images always match
the current code, name and icon. Nothing touches ESPN, and the login values in
the popup screenshot are made up.

Usage (from the project root; needs Google Chrome installed):
    uv run chrome_store/make_images.py

Writes chrome_store/images/screenshot-1 … screenshot-5 (1280×800) and
promo-small-440x280.png. Set CHROME=/path/to/chrome if Chrome isn't in the
usual place.
"""

import base64
import functools
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / 'chrome_extension'
OUT = ROOT / 'chrome_store' / 'images'
FIXTURE = ROOT / 'tests' / 'fixtures' / 'espn_completed_season.json'
BIG_ICON = ROOT / 'chrome_store' / 'icon' / 'icon.svg'
CHROME_PATHS = [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    '/usr/bin/google-chrome',
]

# Loaded before the report page's own scripts: answers ESPN requests with the
# demo league, records where each section is, and (with ?pdf=1) clicks
# Download PDF and puts the file's bytes into the page so --dump-dom returns it.
REPORT_STUB = """
const realFetch = window.fetch.bind(window);
window.fetch = async (url, options) => {
  if (String(url).includes('lm-api-reads.fantasy.espn.com')) {
    const data = await (await realFetch('fixture.json')).json();
    data.settings.name = 'Demo League';
    return new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } });
  }
  return realFetch(url, options);
};
const put = (id, text) => {
  const p = document.createElement('pre'); p.id = id; p.textContent = text; p.hidden = true; document.body.append(p);
};
HTMLAnchorElement.prototype.click = async function () {
  const bytes = new Uint8Array(await (await realFetch(this.href)).arrayBuffer());
  let bin = '';
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  put('captured', btoa(bin));
};
const timer = setInterval(() => {
  const bar = document.getElementById('page-bar');
  if (!bar || bar.hidden) return;
  clearInterval(timer);
  setTimeout(() => {
    put('rects', JSON.stringify([...document.querySelectorAll('#report-root section')].map((s) => {
      const r = s.getBoundingClientRect();
      return [s.querySelector('h2')?.textContent || 'table', r.top + scrollY, r.bottom + scrollY];
    })));
    if (location.search.includes('pdf=1')) document.getElementById('download-pdf').click();
  }, 500);
}, 100);
"""

# Shared look of the 1280×800 screenshots
FRAME_CSS = """
* { box-sizing: border-box; margin: 0; }
html, body { width: 1280px; height: 800px; overflow: hidden; }
body { font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif; color: #0b0b0b;
       background: linear-gradient(160deg, #eaf2fc 0%, #f4f3f0 55%);
       display: flex; flex-direction: column; align-items: center; }
.cap { text-align: center; padding: 34px 40px 22px; }
.cap h1 { font-size: 38px; letter-spacing: -0.02em; }
.cap p { font-size: 19px; color: #52514e; margin-top: 8px; }
.card { background: #fff; border-radius: 14px; overflow: hidden;
        box-shadow: 0 10px 40px rgba(20,40,80,0.16), 0 1px 3px rgba(0,0,0,0.08); }
.card img { display: block; }
.brand { position: absolute; left: 22px; bottom: 14px; display: flex; align-items: center; gap: 10px;
         font-size: 15px; color: #52514e; font-weight: 600; }
.brand img { width: 32px; height: 32px; }
"""

WORDS = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five'}

STEPS = """<ol style="list-style:none; padding:0; display:grid; gap:26px; font-size:24px; max-width:470px">
<li><b style="color:#2a78d6">1.</b> Open your league on <b>fantasy.espn.com</b></li>
<li><b style="color:#2a78d6">2.</b> Click the extension. Your league fills in automatically</li>
<li><b style="color:#2a78d6">3.</b> Click <b>Build report</b>. It takes a few seconds</li>
<li style="font-size:18px; color:#52514e">Works with public and private leagues. Everything runs in your browser.</li>
</ol>"""


def find_chrome() -> str:
    for path in [os.environ.get('CHROME'), *CHROME_PATHS]:
        if path and Path(path).exists():
            return path
    sys.exit('Google Chrome not found. Install it, or set CHROME=/path/to/chrome.')


class Browser:
    """Headless Chrome, with a fresh profile per run (a reused one restores old scroll positions)."""

    def __init__(self, work: Path):
        self.chrome, self.work, self.runs = find_chrome(), work, 0

    def run(self, url: str, *args: str, budget: int = 60000) -> str:
        self.runs += 1
        profile = self.work / f'profile{self.runs}'
        result = subprocess.run(
            [self.chrome, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
             f'--user-data-dir={profile}', f'--virtual-time-budget={budget}', *args, url],
            capture_output=True, timeout=300)
        shutil.rmtree(profile, ignore_errors=True)
        return result.stdout.decode('utf-8', 'replace')


def serve(directory: Path) -> ThreadingHTTPServer:
    """The report page imports modules, so it needs http://, not file://."""
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(directory)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def capture_report(browser: Browser, work: Path) -> dict:
    """Screenshot the report page, crop its sections, and render the PDF's pages."""
    site = work / 'site'
    shutil.copytree(EXT, site, ignore=shutil.ignore_patterns('tests', '__pycache__', 'node_modules'))
    shutil.copy(FIXTURE, site / 'fixture.json')
    (site / 'stub.js').write_text(REPORT_STUB)
    page = site / 'report.html'
    page.write_text(page.read_text().replace('<meta charset="utf-8">',
                                             '<meta charset="utf-8">\n<script src="stub.js"></script>', 1))
    server = serve(site)
    url = f'http://127.0.0.1:{server.server_port}/report.html?league=12345678&year=2025'
    try:
        dom = browser.run(url + '&pdf=1', '--window-size=1280,4000', '--dump-dom')
        browser.run(url, '--window-size=1280,4000', '--force-device-scale-factor=2',
                    f'--screenshot={work / "page.png"}')
    finally:
        server.shutdown()

    found = {key: re.search(rf'id="{key}"[^>]*>([^<]*)', dom) for key in ('rects', 'captured')}
    if not all(found.values()):
        sys.exit('The report page did not finish building. Open it in Chrome to look for errors.')
    sections = {name: (top, bottom) for name, top, bottom in json.loads(html.unescape(found['rects'][1]))}
    (work / 'report.pdf').write_bytes(base64.b64decode(found['captured'][1]))

    images = {}
    shot = Image.open(work / 'page.png').convert('RGB')
    for title, name in (('Playoff odds', 'playoff'), ('Schedule luck', 'luck'),
                        ('What if you had their schedule?', 'swap')):
        top, bottom = sections[title]
        images[name] = work / f'crop_{name}.png'
        shot.crop((80, round(top * 2) - 24, shot.width - 80, round(bottom * 2) + 24)).save(images[name])
    pdf = pdfium.PdfDocument(work / 'report.pdf')
    images['pdf'] = []
    for i in range(len(pdf)):
        images['pdf'].append(work / f'pdf_page{i + 1}.png')
        pdf[i].render(scale=2).to_pil().save(images['pdf'][-1])
    return images


def capture_popup(browser: Browser, work: Path) -> Path:
    """The popup on a league page, logged in, with the optional Python-tool section hidden."""
    scenario = {
        'url': 'https://fantasy.espn.com/football/league?leagueId=12345678&seasonId=2025',
        'cookies': {'espn_s2': 'AECx9kQ' + 'x' * 300 + '7b2D', 'SWID': '{9F3C1A2B-4D5E-6F70-8192-A3B4C5D6E7F8}'},
        'body': {'settings': {'name': 'Demo League', 'size': 12, 'isPublic': False}},
    }
    fake_chrome = (
        f'<script>const SC = {json.dumps(scenario)};'
        'window.chrome = { tabs: { query: async () => [{ url: SC.url }], create() {} },'
        '  cookies: { get: async ({ name }) => ({ value: SC.cookies[name] }) }, runtime: { getURL: (p) => p } };'
        'window.fetch = async () => ({ status: 200, ok: true, json: async () => SC.body });</script>'
        '<style>.python, details { display: none !important; }</style>')
    source = (EXT / 'popup.html').read_text()
    source = source.replace('href="popup.css"', f'href="{(EXT / "popup.css").as_uri()}"')
    source = source.replace('<script type="module" src="popup.js"></script>',
                            fake_chrome + f'<script type="module" src="{(EXT / "popup.js").as_uri()}"></script>')
    (work / 'popup.html').write_text(source)
    browser.run((work / 'popup.html').as_uri(), '--window-size=800,900', '--force-device-scale-factor=2',
                f'--screenshot={work / "popup.png"}', budget=4000)

    # Trim to the popup's width (380px, so 760 at 2x) and cut the empty space below it
    shot = Image.open(work / 'popup.png').convert('RGB').crop((0, 0, 760, 1800))
    background = shot.getpixel((shot.width - 2, shot.height - 2))
    pixels = shot.load()
    bottom = shot.height
    while bottom > 1 and all(pixels[x, bottom - 1] == background for x in range(0, shot.width, 4)):
        bottom -= 1
    out = work / 'popup_cropped.png'
    shot.crop((0, 0, shot.width, min(shot.height, bottom + 30))).save(out)
    return out


def frame(browser: Browser, work: Path, out: str, title: str, subtitle: str, body: str, name: str):
    page = work / f'{out}.html'
    page.write_text(
        f'<!doctype html><meta charset="utf-8"><style>{FRAME_CSS}</style>'
        f'<div class="cap"><h1>{title}</h1><p>{subtitle}</p></div>{body}'
        f'<div class="brand"><img src="{BIG_ICON.as_uri()}">{html.escape(name)}</div>')
    browser.run(page.as_uri(), '--window-size=1280,800', f'--screenshot={OUT / out}.png', budget=3000)


def promo_tile(browser: Browser, work: Path, name: str):
    # "Fantasy Football<br>Schedule Luck": two lines fit the tile best
    first, found, rest = name.partition(' Schedule')
    heading = f'{html.escape(first)}<br>Schedule{html.escape(rest)}' if found else html.escape(name)
    page = work / 'promo.html'
    page.write_text(f"""<!doctype html><meta charset="utf-8"><style>
* {{ margin: 0; box-sizing: border-box; }}
html, body {{ width: 440px; height: 280px; overflow: hidden; }}
body {{ font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif; color: #fff; padding: 26px 30px;
        background: linear-gradient(150deg, #2a78d6 0%, #104281 100%); }}
img {{ width: 84px; height: 84px; display: block; margin-left: -3px; filter: drop-shadow(0 4px 10px rgba(0,0,0,.3)); }}
h1 {{ font-size: 32px; letter-spacing: -0.02em; margin-top: 14px; line-height: 1.12; }}
p {{ font-size: 16px; margin-top: 10px; color: #dbe9fb; line-height: 1.35; }}
</style><img src="{BIG_ICON.as_uri()}"><h1>{heading}</h1>
<p>How much did your schedule<br>decide your ESPN season?</p>""")
    browser.run(page.as_uri(), '--window-size=440,280', f'--screenshot={OUT / "promo-small-440x280.png"}', budget=2000)


def main():
    name = json.loads((EXT / 'manifest.json').read_text())['name']
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='store-images-') as tmp:
        work = Path(tmp)
        browser = Browser(work)
        print('Building the demo report in Chrome (about a minute)...')
        images = capture_report(browser, work)
        popup = capture_popup(browser, work)

        card = lambda image: (f'<div class="card"><img src="{image.as_uri()}" '
                              'style="max-width:1180px; max-height:590px"></div>')
        frame(browser, work, 'screenshot-1-playoff-odds', 'How lucky was every team in your league?',
              'Playoff odds from replaying your league’s real scores against 100,000 random schedules',
              card(images['playoff']), name)
        frame(browser, work, 'screenshot-2-luck', 'See who got lucky, and who got robbed',
              'Each team’s actual win % vs. the win % its scores earned', card(images['luck']), name)
        frame(browser, work, 'screenshot-3-what-if', 'What if you had their schedule?',
              'Any team’s record with every other team’s real schedule, next to its actual record',
              card(images['swap']), name)
        tilts = [(-3, 14), (0, 0), (3, 14)]
        pages = ''.join(
            f'<div class="card" style="transform: rotate({tilts[i % 3][0]}deg) translateY({tilts[i % 3][1]}px)">'
            f'<img src="{p.as_uri()}" style="height:480px"></div>' for i, p in enumerate(images['pdf'][:3]))
        count = len(images['pdf'])
        frame(browser, work, 'screenshot-4-pdf', 'Share a PDF with your league',
              f'The full-season report on {WORDS.get(count, count)} page{"s" if count != 1 else ""}, '
              'ready for your group chat',
              f'<div style="display:flex; gap:28px; align-items:flex-start; margin-top:6px">{pages}</div>', name)
        frame(browser, work, 'screenshot-5-popup', 'Two clicks from your league page',
              'No account, no install beyond the extension',
              f'<div style="display:flex; gap:70px; align-items:center; margin-top:4px">{STEPS}'
              f'<div class="card"><img src="{popup.as_uri()}" style="max-height:560px; width:auto"></div></div>',
              name)
        promo_tile(browser, work, name)

    # Shrink the files and check each is the size the store requires
    for image in sorted(OUT.glob('*.png')):
        with Image.open(image) as im:
            size = im.size
            im.convert('RGB').save(image, optimize=True)
        want = (440, 280) if image.name.startswith('promo') else (1280, 800)
        status = 'ok' if size == want else f'WRONG SIZE, expected {want[0]}×{want[1]}'
        print(f'  {image.relative_to(ROOT)}  {size[0]}×{size[1]}  {status}')
    if count != 3:
        print(f'Note: the PDF now has {count} pages; screenshot 4 shows the first three.')
    print('Done. Upload them on the Store listing tab, in numbered order.')


if __name__ == '__main__':
    main()
