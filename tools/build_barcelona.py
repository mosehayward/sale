#!/usr/bin/env python3
"""Builds barcelona/index.html and barcelona/images/ from tools/barcelona_items.py.
Usage: python3 tools/build_barcelona.py /path/to/photos [/more/photos ...]
Text is in English in barcelona_items.py; Spanish and Catalan come from barcelona_i18n.py.
Items with review=True get a yellow highlight (for Mose to check); remove the flag once approved.
Photos are auto-rotated, resized to 1600 px and stripped of EXIF (including GPS)."""
import html, os, re, sys, shutil
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from barcelona_items import SECTIONS, SECTION_NOTES, ITEMS, BUNDLES, UPDATED  # noqa: E402
from barcelona_i18n import UI, T  # noqa: E402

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

LANGS = ("en", "es", "ca")
missing = set()

def euro_after(s):
    # Spanish/Catalan style: 567 € instead of €567
    return re.sub(r"€\s?([\d.,–-]+)", lambda m: m.group(1).replace(",", ".") + " €", s)

def L(s, inline=True):
    """English string -> three language spans."""
    if s in T:
        es, ca = T[s]
    else:
        if re.search(r"[A-Za-z]{3,}", s):
            missing.add(s)
        es = ca = euro_after(s)
    tag = "span"
    return "".join(f'<{tag} lang="{l}">{e(v)}</{tag}>' for l, v in zip(LANGS, (s, es, ca)))

def U(key, **kw):
    """UI string (may contain HTML) -> three language spans."""
    return "".join(f'<span lang="{l}">{v.format(**kw)}</span>' for l, v in zip(LANGS, UI[key]))

used_images = {"mose.jpg"}

def article(it):
    sold = it.get("sold")
    imgs = []
    for n, (stem, alt) in enumerate(it["photos"], 1):
        name, w, h = image_for(it["id"], n, stem)
        used_images.add(name)
        lazy = '' if it is ITEMS[0] else ' loading="lazy"'
        imgs.append(f'<a href="images/{name}" target="_blank"><img src="images/{name}" alt="{e(alt)}" width="{w}" height="{h}"{lazy}></a>')
    k = len(imgs)
    if k == 0:
        gallery = hint = ''
    elif k > 1:
        gallery = (f'<div class="gwrap"><div class="gallery">{"".join(imgs)}</div>'
                   f'<button type="button" class="gbtn gprev" aria-label="Previous photo" hidden>‹</button>'
                   f'<button type="button" class="gbtn gnext" aria-label="Next photo">›</button>'
                   f'<span class="gcount">1 / {k}</span></div>')
        hint = f'<div class="hint more">{U("photos", n=k)}</div>'
    else:
        gallery = f'<div class="gallery">{imgs[0]}</div>'
        hint = f'<div class="hint">{U("tap")}</div>'
    dl = lambda fs: f'<dl>{"".join(f"<dt>{L(a)}</dt><dd>{L(b)}</dd>" for a, b in fs)}</dl>' if fs else ''
    facts = it["facts"]
    parts = "".join(f'<div class="part"><h4>{L(p["title"])}</h4><p>{L(p["text"])}</p>{dl(p.get("facts", []))}</div>' for p in it.get("parts", []))
    return f'''
  <article class="item{' sold' if sold else ''}{' review' if it.get('review') else ''}" id="{it['id']}">
    {gallery}
    {hint}
    <div class="top">
      <h3>{L(it['title'])}</h3>
      <div class="price{' small' if len(it['price'])>8 else ''}">{L(it['price'])}</div>
    </div>
    <span class="status">{U('sold') if sold else U('available')}</span>
    <p>{L(it['text'])}</p>
    {dl(facts)}
    {parts}
  </article>'''

nav, body = [], []
for sid, label in SECTIONS:
    its = [i for i in ITEMS if i["section"] == sid]
    if not its:
        continue
    avail = sum(1 for i in its if not i.get("sold"))
    nav.append(f'<a href="#{sid}">{L(label)} <b>{avail}</b></a>')
    body.append(f'\n  <section id="{sid}">\n  <h2>{L(label)}</h2>')
    if sid in SECTION_NOTES:
        body.append(f'\n  <p class="snote">{L(SECTION_NOTES[sid])}</p>')
    for it in its:
        for b in BUNDLES:
            if b.get("before") == it["id"]:
                body.append(f'\n  <div class="bundle"><strong>{L(b["title"])}</strong><br>{L(b["text"])}</div>')
        body.append(article(it))
        for b in BUNDLES:
            if b.get("after") == it["id"]:
                body.append(f'\n  <div class="bundle"><strong>{L(b["title"])}</strong><br>{L(b["text"])}</div>')
    body.append("\n  </section>")

page = f'''<!DOCTYPE html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>For sale in Barcelona – Mose Hayward</title>
<meta name="description" content="Stereo system, PowerBlock dumbbells, sous vide, kitchen gear, leather bags and more. Pickup in El Born / Sant Pere, Barcelona.">
<meta property="og:type" content="website">
<meta property="og:url" content="__URL__">
<meta property="og:title" content="__OGTITLE__">
<meta property="og:description" content="__OGDESC__">
<meta property="og:image" content="https://sale.mosehayward.com/barcelona/images/__OGIMG__">
<meta property="og:locale" content="__LOCALE__">
<link rel="canonical" href="__URL__">
<link rel="alternate" hreflang="en" href="https://sale.mosehayward.com/barcelona/">
<link rel="alternate" hreflang="es" href="https://sale.mosehayward.com/barcelona/es/">
<link rel="alternate" hreflang="ca" href="https://sale.mosehayward.com/barcelona/ca/">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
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
  h1{{font-size:40px;margin:18px 0 10px}}
  h2{{font-size:30px;margin:56px 0 0;padding-bottom:8px;border-bottom:2px solid var(--accent)}}
  h3{{font-size:23px}}
  .me{{font-family:"Young Serif",Georgia,serif;font-size:20px}}
  .portrait{{float:left;width:160px;height:auto;margin:18px 22px 10px 0;border-radius:6px;border:2px solid var(--ground)}}
  .info{{overflow:hidden}}
  @media (max-width:520px){{.portrait{{width:110px;margin:16px 14px 8px 0}}}}
  .sub{{font-size:19px;color:var(--ink-soft);margin:0 0 18px}}
  .info{{margin:0;padding:14px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-size:16px}}
  .info p{{margin:2px 0}}
  nav{{clear:both;position:sticky;top:0;z-index:5;background:var(--paper);display:flex;gap:6px;overflow-x:auto;padding:10px 0;margin-top:14px;border-bottom:1px solid var(--line)}}
  nav a{{flex:0 0 auto;font-size:14px;font-weight:500;text-decoration:none;border:1px solid var(--line);border-radius:4px;padding:4px 10px;color:var(--ink-soft)}}
  nav a b{{color:var(--accent);font-weight:700}}
  .bar{{display:flex;justify-content:space-between;align-items:center;gap:12px}}
  .lang{{display:flex;gap:4px}}
  .lang button{{font:inherit;font-size:14px;font-weight:500;background:none;border:1px solid var(--line);color:var(--ink-soft);padding:4px 12px;border-radius:4px;cursor:pointer}}
  .lang button[aria-pressed="true"]{{background:var(--espresso);border-color:var(--espresso);color:var(--paper)}}
  html:not([lang="en"]) [lang="en"],html:not([lang="es"]) [lang="es"],html:not([lang="ca"]) [lang="ca"]{{display:none}}
  .snote{{margin:12px 0 0;color:var(--ink-soft)}}
  .gwrap{{position:relative}}
  .gwrap::after{{content:"";position:absolute;top:0;right:0;bottom:6px;width:48px;background:linear-gradient(to right,transparent,rgba(30,18,8,.35));pointer-events:none;border-radius:0 3px 3px 0}}
  .gwrap.end::after{{display:none}}
  .gbtn{{position:absolute;top:calc(50% - 26px);z-index:2;width:44px;height:44px;border-radius:50%;border:0;background:rgba(51,25,12,.85);color:#fff;font-size:30px;line-height:40px;cursor:pointer;box-shadow:0 2px 6px rgba(0,0,0,.3)}}
  .gprev{{left:8px}} .gnext{{right:8px}}
  .gbtn[hidden]{{display:none}}
  .gcount{{position:absolute;left:8px;top:8px;z-index:2;background:rgba(51,25,12,.85);color:#fff;font-size:13px;font-weight:700;padding:2px 9px;border-radius:12px}}
  .hint.more{{font-weight:700;color:var(--espresso)}}
  nav a:hover{{background:var(--glow)}}
  .item{{margin-top:40px;padding-top:32px;border-top:3px double var(--line)}}
  h2+.item,h2+.bundle{{border-top:0;padding-top:0}}
  .bundle+.item{{border-top:0;padding-top:0}}
  .item.review{{background:#FFF27A;margin-left:-14px;margin-right:-14px;padding:24px 14px 14px;border-radius:4px}}
  h2+.snote+.item,h2+.snote+.bundle{{border-top:0;padding-top:0;margin-top:20px}}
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
  <div class="bar">
    <div class="me">{U('brand')}</div>
    <div class="lang" role="group" aria-label="Language">
      <button type="button" data-set="en" aria-pressed="true">EN</button>
      <button type="button" data-set="es" aria-pressed="false">ES</button>
      <button type="button" data-set="ca" aria-pressed="false">CA</button>
    </div>
  </div>

  <img class="portrait" src="images/mose.jpg" alt="Mose Hayward" width="160" height="200">
  <h1>{U('h1')}</h1>
  <p class="sub">{U('sub')}</p>

  <div class="info">
    <p>{U('pickup')}</p>
    <p>{U('pay')}</p>
    <p>{U('prices')}</p>
    <p>{U('contact')} <a href="tel:+34643875410">+34 643 875 410</a> ({U('phone')}) · WhatsApp <a href="https://wa.me/13197750646">+1 319 775 0646</a> · <a href="mailto:m+stuff@mosehayward.com">m+stuff@mosehayward.com</a></p>
  </div>

  <nav aria-label="Sections">{''.join(nav)}</nav>
{''.join(body)}

  <!-- FREE STUFF section goes here later -->

  <footer>
    <p>{U('updated')}</p>
    <p>{U('lisbon')}</p>
  </footer>
</div>
<script>
(function(){{
  var page='__LANG__', html=document.documentElement, btns=document.querySelectorAll('.lang button');
  var titles={{en:{UI['title'][0]!r},es:{UI['title'][1]!r},ca:{UI['title'][2]!r}}};
  function set(l){{
    html.lang=l; document.title=titles[l];
    btns.forEach(function(b){{b.setAttribute('aria-pressed', b.dataset.set===l?'true':'false')}});
    try{{localStorage.setItem('lang',l)}}catch(e){{}}
  }}
  var saved=null; try{{saved=localStorage.getItem('lang')}}catch(e){{}}
  var q=new URLSearchParams(location.search).get('lang');
  var nav=(navigator.language||'').toLowerCase();
  var guess=nav.indexOf('ca')===0?'ca':nav.indexOf('es')===0?'es':'en';
  // /barcelona/es/ and /barcelona/ca/ always open in their language; the main page remembers the visitor's choice
  set(titles[q]?q:(page!=='en'?page:(titles[saved]?saved:guess)));
  btns.forEach(function(b){{b.addEventListener('click',function(){{set(b.dataset.set)}})}});

  document.querySelectorAll('.gwrap').forEach(function(w){{
    var g=w.querySelector('.gallery'), prev=w.querySelector('.gprev'), next=w.querySelector('.gnext'), cnt=w.querySelector('.gcount');
    var items=g.querySelectorAll('a'), n=items.length;
    function idx(){{var x=g.scrollLeft,best=0;items.forEach(function(a,i){{if(a.offsetLeft-g.offsetLeft<=x+20)best=i}});return best}}
    function update(){{
      var atEnd=g.scrollLeft+g.clientWidth>=g.scrollWidth-4;
      var i=atEnd?n-1:idx();
      cnt.textContent=(i+1)+' / '+n;
      prev.hidden=g.scrollLeft<=4; next.hidden=atEnd; w.classList.toggle('end',atEnd);
    }}
    function go(d){{var i=Math.max(0,Math.min(n-1,idx()+d));g.scrollTo({{left:items[i].offsetLeft-g.offsetLeft,behavior:'smooth'}})}}
    prev.addEventListener('click',function(){{go(-1)}}); next.addEventListener('click',function(){{go(1)}});
    g.addEventListener('scroll',update,{{passive:true}}); window.addEventListener('resize',update); update();
  }});
}})();
</script>
</body>
</html>
'''
BASE = "https://sale.mosehayward.com/barcelona/"
VARIANTS = {
    "en": ("", "en_US", "share.jpg",
           "For sale in Barcelona: stereo, home gym, coffee gear and more",
           "50+ items, pickup in El Born. English, español, català."),
    "es": ("es/", "es_ES", "share-es.jpg",
           "En venta en Barcelona: equipo de sonido, gimnasio en casa, café y más",
           "Más de 50 cosas, recogida en El Born. English, español, català."),
    "ca": ("ca/", "ca_ES", "share-ca.jpg",
           "En venda a Barcelona: equip de so, gimnàs a casa, cafè i més",
           "Més de 50 coses, recollida al Born. English, español, català."),
}
for lang, (sub, locale, ogimg, ogt, ogd) in VARIANTS.items():
    used_images.add(ogimg)
    out = (page.replace("__LANG__", lang).replace("__URL__", BASE + sub).replace("__LOCALE__", locale)
               .replace("__OGIMG__", ogimg).replace("__OGTITLE__", e(ogt)).replace("__OGDESC__", e(ogd))
               .replace("<title>" + UI["title"][0], "<title>" + UI["title"][LANGS.index(lang)]))
    if sub:
        out = (out.replace('src="images/', 'src="../images/').replace('href="images/', 'href="../images/')
                  .replace('href="../lisbon/"', 'href="../../lisbon/"'))
        os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    with open(os.path.join(OUT, sub, "index.html"), "w") as f:
        f.write(out)
for f in os.listdir(IMG):
    if f not in used_images:
        os.remove(os.path.join(IMG, f))
print("items:", len(ITEMS), "images:", len(os.listdir(IMG)))
for m in sorted(missing):
    print("NO TRANSLATION:", m)
