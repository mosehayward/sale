#!/usr/bin/env python3
"""Builds barcelona/index.html and barcelona/images/ from tools/barcelona_items.py.
Usage: python3 tools/build_barcelona.py /path/to/photos [/more/photos ...]
Items with review=True get a yellow highlight (for Mose to check); remove the flag once approved.
Photos are auto-rotated, resized to 1600 px and stripped of EXIF (including GPS)."""
import html, os, sys, shutil
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from barcelona_items import SECTIONS, ITEMS, BUNDLES, UPDATED  # noqa: E402

OUT = os.path.join(ROOT, "barcelona")
IMG = os.path.join(OUT, "images")
src_dirs = sys.argv[1:]
src_dir = bool(src_dirs)
e = html.escape

def find_src(stem):
    hits = [os.path.join(d, f) for d in src_dirs for f in os.listdir(d) if f.startswith("PXL_") and (f[4:].startswith(stem) or f[13:].startswith(stem))]
    if len(hits) > 1:
        raise SystemExit(f"photo {stem} is ambiguous: {hits}")
    if hits:
        return hits[0]
    raise SystemExit(f"photo {stem} not found")

def image_for(item_id, n, stem):
    name = f"{item_id}-{n:02d}.jpg"
    dest = os.path.join(IMG, name)
    if src_dir:
        im = ImageOps.exif_transpose(Image.open(find_src(stem))).convert("RGB")
        im.thumbnail((1600, 1600))
        im.save(dest, "JPEG", quality=80, optimize=True, progressive=True)
    with Image.open(dest) as im:
        w, h = im.size
    return name, w, h

os.makedirs(IMG, exist_ok=True)
if not os.path.exists(os.path.join(IMG, "mose.jpg")):
    shutil.copy(os.path.join(ROOT, "lisbon", "images", "mose.jpg"), IMG)

def article(it):
    sold = it.get("sold")
    imgs = []
    for n, (stem, alt) in enumerate(it["photos"], 1):
        name, w, h = image_for(it["id"], n, stem)
        lazy = '' if it is ITEMS[0] else ' loading="lazy"'
        imgs.append(f'<a href="images/{name}" target="_blank"><img src="images/{name}" alt="{e(alt)}" width="{w}" height="{h}"{lazy}></a>')
    hint = '<div class="hint">Swipe for more photos, tap to enlarge</div>' if len(imgs) > 1 else '<div class="hint">Tap to enlarge</div>'
    dl = lambda fs: f'<dl>{"".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in fs)}</dl>' if fs else ''
    facts = it["facts"]
    parts = "".join(f'<div class="part"><h4>{e(p["title"])}</h4><p>{e(p["text"])}</p>{dl(p.get("facts", []))}</div>' for p in it.get("parts", []))
    return f'''
  <article class="item{' sold' if sold else ''}{' review' if it.get('review') else ''}" id="{it['id']}">
    <div class="gallery">{''.join(imgs)}</div>
    {hint}
    <div class="top">
      <h3>{e(it['title'])}</h3>
      <div class="price{' small' if len(it['price'])>8 else ''}">{e(it['price'])}</div>
    </div>
    <span class="status">{'Sold' if sold else 'Available'}</span>
    <p>{e(it['text'])}</p>
    {dl(facts)}
    {parts}
  </article>'''

nav, body = [], []
for sid, label in SECTIONS:
    its = [i for i in ITEMS if i["section"] == sid]
    if not its:
        continue
    avail = sum(1 for i in its if not i.get("sold"))
    nav.append(f'<a href="#{sid}">{e(label)} <span>{avail}</span></a>')
    body.append(f'\n  <section id="{sid}">\n  <h2>{e(label)}</h2>')
    for it in its:
        for b in BUNDLES:
            if b.get("before") == it["id"]:
                body.append(f'\n  <div class="bundle"><strong>{e(b["title"])}</strong><br>{e(b["text"])}</div>')
        body.append(article(it))
        for b in BUNDLES:
            if b.get("after") == it["id"]:
                body.append(f'\n  <div class="bundle"><strong>{e(b["title"])}</strong><br>{e(b["text"])}</div>')
    body.append("\n  </section>")

page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>For sale in Barcelona – Mose Hayward</title>
<meta name="description" content="Stereo system, PowerBlock dumbbells, sous vide, kitchen gear, leather bags and more. Pickup in El Born / Sant Pere, Barcelona.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&family=Young+Serif&display=swap" rel="stylesheet">
<style>
  :root{{--paper:#FBEEE0;--glow:#F8D9B5;--ground:#F4C48D;--accent:#F0A24B;--ink:#1E1208;--ink-soft:#5A3E22;--espresso:#33190C;--line:#D6B294}}
  *{{box-sizing:border-box}}
  html{{scroll-behavior:smooth;scroll-padding-top:64px}}
  body{{margin:0;background:var(--paper);color:var(--ink);font:17px/1.6 "Space Grotesk",system-ui,sans-serif}}
  .wrap{{max-width:720px;margin:0 auto;padding:28px 20px 64px}}
  a{{color:var(--ink);text-decoration-color:var(--accent);text-underline-offset:3px;text-decoration-thickness:2px}}
  h1,h2,h3{{font-family:"Young Serif",Georgia,serif;font-weight:400;line-height:1.15;margin:0}}
  h1{{font-size:40px;margin:26px 0 10px}}
  h2{{font-size:30px;margin:56px 0 0;padding-bottom:8px;border-bottom:2px solid var(--accent)}}
  h3{{font-size:23px}}
  .me{{display:flex;align-items:center;gap:12px;font-family:"Young Serif",Georgia,serif;font-size:18px}}
  .me img{{width:64px;height:64px;border-radius:50%;object-fit:cover;border:2px solid var(--ground)}}
  .sub{{font-size:19px;color:var(--ink-soft);margin:0 0 18px}}
  .info{{margin:0;padding:14px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-size:16px}}
  .info p{{margin:2px 0}}
  nav{{position:sticky;top:0;z-index:5;background:var(--paper);display:flex;gap:6px;overflow-x:auto;padding:10px 0;margin-top:14px;border-bottom:1px solid var(--line)}}
  nav a{{flex:0 0 auto;font-size:14px;font-weight:500;text-decoration:none;border:1px solid var(--line);border-radius:4px;padding:4px 10px;color:var(--ink-soft)}}
  nav a span{{color:var(--accent);font-weight:700}}
  nav a:hover{{background:var(--glow)}}
  .item{{margin-top:40px;padding-top:32px;border-top:3px double var(--line)}}
  h2+.item,h2+.bundle{{border-top:0;padding-top:0}}
  .bundle+.item{{border-top:0;padding-top:0}}
  .item.review{{background:#FFF27A;margin-left:-14px;margin-right:-14px;padding:24px 14px 14px;border-radius:4px}}
  .part{{margin-top:18px;padding-left:14px;border-left:3px solid var(--ground)}}
  h4{{font-family:"Young Serif",Georgia,serif;font-weight:400;font-size:19px;margin:0}}
  .part p{{margin:4px 0}}
  .gallery{{display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:6px}}
  .gallery a{{flex:0 0 auto;scroll-snap-align:start}}
  .gallery img{{display:block;height:300px;width:auto;border-radius:3px}}
  .hint{{font-size:13px;color:var(--ink-soft);margin:2px 0 12px}}
  .top{{display:flex;justify-content:space-between;align-items:baseline;gap:14px}}
  .price{{font-family:"Young Serif",Georgia,serif;font-size:26px;white-space:nowrap}}
  .price.small{{font-size:17px;font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;color:var(--ink-soft)}}
  .status{{display:inline-block;margin-top:6px;font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;background:var(--ground);padding:2px 8px;border-radius:3px}}
  .item.sold .price{{text-decoration:line-through;color:var(--ink-soft)}}
  .item.sold .status{{background:var(--ink);color:var(--paper)}}
  .item.sold .gallery{{opacity:.5}}
  .item p{{margin:10px 0}}
  dl{{display:grid;grid-template-columns:max-content 1fr;gap:2px 16px;margin:12px 0;font-size:16px}}
  dt{{color:var(--ink-soft)}} dd{{margin:0}}
  .bundle{{margin-top:36px;background:var(--espresso);color:var(--paper);padding:18px 20px;border-radius:4px}}
  .bundle strong{{font-family:"Young Serif",Georgia,serif;font-weight:400;font-size:22px}}
  footer{{margin-top:56px;padding-top:16px;border-top:1px solid var(--line);font-size:15px;color:var(--ink-soft)}}
  footer p{{margin:6px 0}}
  @media (max-width:520px){{h1{{font-size:32px}}.gallery img{{height:250px}}}}
</style>
</head>
<body>
<div class="wrap">
  <div class="me"><img src="images/mose.jpg" alt="Mose Hayward" width="64" height="64"><span>Mose Hayward</span></div>

  <h1>For sale in Barcelona</h1>
  <p class="sub">I'm selling my flat and moving, so lots of good things need new homes.</p>

  <div class="info">
    <p><strong>Pickup only</strong> on Carrer Carders, Sant Pere / Santa Caterina, El Born (Ciutat Vella). 5th floor, no lift: bring a friend for the heavy things.</p>
    <p>Cash or Bizum at pickup. Unless noted, everything is in excellent condition and works like new.</p>
    <p>Contact: <a href="tel:+34643875410">+34 643 875 410</a> (call or <a href="https://wa.me/34643875410">WhatsApp</a>) · WhatsApp <a href="https://wa.me/13197750646">+1 319 775 0646</a> · <a href="mailto:m+stuff@mosehayward.com">m+stuff@mosehayward.com</a></p>
  </div>

  <nav aria-label="Sections">{''.join(nav)}</nav>
{''.join(body)}

  <!-- FREE STUFF section goes here later -->

  <footer>
    <p>Last updated {e(UPDATED)}. If an item is listed as available, it's still available.</p>
    <p>Also selling in Lisbon: <a href="../lisbon/">see what's there</a>.</p>
  </footer>
</div>
</body>
</html>
'''
with open(os.path.join(OUT, "index.html"), "w") as f:
    f.write(page)
print("items:", len(ITEMS), "images:", len(os.listdir(IMG)))
