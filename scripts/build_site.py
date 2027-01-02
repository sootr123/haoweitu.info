"""Build every page of haoweitu.info from content/*.json.

    python3 scripts/build_images.py   # only when images were added or changed
    python3 scripts/build_site.py

Writes index.html, work/index.html, work/<id>/index.html, about/index.html,
404.html and sitemap.xml. Edit content/, not the generated HTML.
"""
import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://haoweitu.info"
PLACE = "Naarm (Melbourne, Australia)"
CSS_V = JS_V = None  # filled with file mtimes so browsers pick up new versions

C = lambda name: json.loads((ROOT / "content" / name).read_text(encoding="utf-8"))
PROJECTS = C("projects.json")["projects"]
IMAGES = C("images.json")
LAYOUTS = C("project-layouts.json")["projects"]
INDEX_LAYOUTS = C("index-layouts.json")["projects"]
ABOUT = C("about.json")
ABOUT_IMAGES = C("about-images.json") if (ROOT / "content/about-images.json").exists() else {}
PERSON = C("person.jsonld.json")
MEDIA = C("media.json") if (ROOT / "content/media.json").exists() else {}

FILTERS = [
    ("packaging", "Packaging", "包裝"),
    ("campaign", "Campaign", "倡議"),
    ("digital", "Digital", "數位"),
    ("identity", "Identity", "識別"),
    ("exhibition", "Exhibition", "展覽"),
    ("book", "Book", "書籍"),
    ("poster", "Poster", "海報"),
    ("research", "Research", "研究"),
    ("object", "Object", "物件"),
]
LINKS_FOOT = ["Instagram", "LinkedIn", "Behance", "Threads"]
EMAIL = "haowei@haoweitu.info"


# ── helpers ────────────────────────────────────────────
def esc(s):
    return html.escape(s or "", quote=True)


def bi(d, raw=False):
    """{en, zh} -> paired spans; collapses to one string when both match."""
    if d is None:
        return ""
    if isinstance(d, str):
        return d if raw else esc(d)
    en, zh = d.get("en", ""), d.get("zh", "") or d.get("en", "")
    f = (lambda s: s) if raw else esc
    if en == zh:
        return f(en)
    return f'<span class="en">{f(en)}</span><span class="zh" lang="zh-Hant">{f(zh)}</span>'


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def pad(n):
    return f"{n:02d}"


def img_meta(pid, stem):
    m = IMAGES[pid][stem]
    w, h = m["w"], m["h"]
    long = max(w, h)
    s = min(1, 800 / long)
    return w, h, round(w * s), round(h * s)


def img_url(pid, stem, size=1600):
    return f"/assets/work/{pid}/{stem}-{size}.webp"


def img_tag(p, im, sizes, lazy=True, cls=""):
    pid, stem = p["id"], im["file"]
    w, h, w8, _ = img_meta(pid, stem)
    srcset = f'{img_url(pid, stem, 800)} {w8}w, {img_url(pid, stem)} {w}w'
    load = ' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"'
    c = f' class="{cls}"' if cls else ""
    tag = (f'<img{c} src="{img_url(pid, stem)}" srcset="{srcset}" sizes="{sizes}" '
            f'width="{w}" height="{h}" alt="{esc(im["alt"])}"{load}>')
    if im.get("display_crop"):
        x0, y0, x1, y1 = im["display_crop"]
        cw, ch = x1 - x0, y1 - y0
        positioning = f'width:{100 / cw:g}%;left:{-100 * x0 / cw:g}%;top:{-100 * y0 / ch:g}%'
        tag = tag.replace('<img', f'<img style="{positioning}"', 1)
        return f'<span class="image-window" style="aspect-ratio:{w * cw / (h * ch):.6f}">{tag}</span>'
    return tag


def cover(p):
    return next(i for i in p["images"] if i["file"] == p["cover"])


def short(p):
    return p.get("short") or p["title"]


def year(p):
    return str(p["year"]) if p.get("year") else ""


def link(label):
    return next(l for l in ABOUT["links"] if l["label"] == label)


# ── page frame ─────────────────────────────────────────
def page(path, title, desc, body, *, image=None, jsonld=None, current=None, og_type="website", body_cls=""):
    url = SITE + path
    og_img = image or SITE + img_url(PROJECTS[0]["id"], PROJECTS[0]["cover"])
    nav = [("/work/", "Work", "作品", "work"), ("/about/", "About", "關於", "about"), ("#contact", "Contact", "聯絡", None)]
    here = ' aria-current="page"'
    count = f"<sup>{len(PROJECTS)}</sup>"
    nav_html = "".join(
        f'<a href="{h}"{here if key and key == current else ""}>'
        f'<span class="en">{en}</span><span class="zh">{zh}</span>{count if key == "work" else ""}</a>'
        for h, en, zh, key in nav)
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    foot_links = "".join(f'<a href="{esc(link(n)["href"])}" rel="noopener" target="_blank">{n}</a>' for n in LINKS_FOOT)
    return f"""<!doctype html>
<html lang="en" data-lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{url}">
<link rel="alternate" hreflang="zh-Hant" href="{url}?lang=zh">
<link rel="alternate" hreflang="x-default" href="{url}">
<meta name="author" content="Hao Wei Tu">
<meta name="business-profile-verification" content="3KDBFpk21xwpb1avEgjaJar7PWIoS1HRHU1-S8OYBDE">
<meta name="theme-color" content="#f0efea">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="HTU. — Hao Wei Tu 杜浩瑋">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_img}">
<meta property="og:locale" content="en_AU">
<meta property="og:locale:alternate" content="zh_TW">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="sitemap" type="application/xml" href="/sitemap.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&family=Noto+Sans+TC:wght@400;500;700&family=IBM+Plex+Mono:wght@400&display=swap">
<link rel="stylesheet" href="/assets/site.css?v={CSS_V}">
<script>try{{var l=new URLSearchParams(location.search).get("lang")||localStorage.getItem("lang");if(l==="zh"){{document.documentElement.dataset.lang="zh";document.documentElement.lang="zh-Hant"}}}}catch(e){{}}</script>
{ld}
</head>
<body class="{body_cls}">
<a class="skip" href="#main"><span class="en">Skip to content</span><span class="zh">跳到內容</span></a>
<header class="hd grid">
<a class="hd-logo" href="/" aria-label="HTU. — Hao Wei Tu, home">HTU.</a>
<nav class="hd-nav" aria-label="Main">{nav_html}</nav>
<div class="hd-lang" role="group" aria-label="Language"><button type="button" data-set-lang="en" aria-pressed="true">EN</button><span class="sep">/</span><button type="button" data-set-lang="zh" aria-pressed="false" lang="zh-Hant">中<span class="full">文</span></button></div>
</header>
<main id="main">
{body}
</main>
<footer class="ft" id="contact">
<a href="mailto:{EMAIL}">{EMAIL}</a>
<span class="ft-links">{foot_links}</span>
<span class="ft-clock num"><span><span>{PLACE}</span> <time data-tz="Australia/Melbourne"></time></span> <span><span class="en">Taipei</span><span class="zh">台北</span> <time data-tz="Asia/Taipei"></time></span></span>
<span>© {dt.date.today().year} HTU.</span>
</footer>
<div class="peek" aria-hidden="true"><img alt=""></div>
<script src="/assets/site.js?v={JS_V}" defer></script>
</body>
</html>
"""


def write(rel, text):
    f = ROOT / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


# ── shared bits ────────────────────────────────────────
def ratio(p, stem):
    w, h, *_ = img_meta(p["id"], stem)
    im = next(im for im in p["images"] if im["file"] == stem)
    if im.get("display_crop"):
        x0, y0, x1, y1 = im["display_crop"]
        return w * (x1 - x0) / (h * (y1 - y0))
    return w / h


def card_image(p, wide=False):
    """The cover, unless a wide slot needs a landscape picture and the project has one."""
    c = cover(p)
    if wide and ratio(p, c["file"]) < 1.3:
        land = [i for i in p["images"] if ratio(p, i["file"]) >= 1.3]
        if land:
            return land[0]
    return c


def index_rows(with_i=False):
    out = []
    for n, p in enumerate(PROJECTS):
        c = cover(p)
        client = ""
        if p.get("client"):
            # the index only has room for the main name; the project page has the rest
            client = bi({k: re.split(r",\s*with |，與|（", v)[0] for k, v in p["client"].items()})
        di = f' data-i="{n}"' if with_i and p.get("selected_pdf") else ""
        out.append(
            f'<li class="idx-row" style="--accent:{p["accent"]}" data-filters="{" ".join(p["filters"])}"{di} '
            f'data-peek="{img_url(p["id"], c["file"], 800)}">'
            f'<a href="/work/{p["id"]}/"><span class="idx-num num">{pad(n + 1)}</span>'
            f'<span class="idx-title">{bi(short(p))}</span>'
            f'<span class="idx-disc">{bi(p["discipline"])}</span>'
            f'<span class="idx-client">{client}</span>'
            f'<span class="idx-year num">{year(p)}</span></a></li>')
    return "\n".join(out)


# ── home ───────────────────────────────────────────────
def home_features():
    """Two articles and a talk, read one after another beside the fixed HTU. mark."""
    stories = []
    for article in C("press.json")["articles"]:
        images = article.get("images") or [{"src": article["image"], "width": article["width"], "height": article["height"], "alt": f'{article["publisher"]} article — website preview'}]
        columns = " ".join(f'{im["width"] / im["height"]:.4f}fr' for im in images)
        shots = "".join(f'<img src="{esc(im["src"])}" width="{im["width"]}" height="{im["height"]}" loading="lazy" decoding="async" alt="{esc(im["alt"])}">' for im in images)
        media = (f'<a class="story-shots" style="grid-template-columns:{columns}" href="{esc(article["url"])}" target="_blank" rel="noopener" '
                 f'aria-label="Read the original {esc(article["publisher"])} article">{shots}</a>')
        stories.append(home_story(len(stories) + 1, article["publisher"], article["url"], media, article["title"], article["description"],
                                  {"en": "Read the original ↗", "zh": "閱讀原文 ↗"}))
    yt = re.search(r"embed/([\w-]+)", ABOUT["bio"].get("video") or "")
    if yt:
        vid = yt.group(1)
        title = "Generative AI as a human-centered visualisation tool"
        media = (f'<div class="story-film"><iframe src="https://www.youtube-nocookie.com/embed/{vid}?rel=0" title="{title} — Hao Wei Tu, TEDxSwinburne University" '
                 f'loading="lazy" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>')
        stories.append(home_story(len(stories) + 1, "TEDxSwinburne", f"https://www.youtube.com/watch?v={vid}", media, {"en": title, "zh": title},
                                  {"en": "Images can help us discuss ideas we cannot yet see. A talk on generative AI, visual communication and the conversations an image can begin.",
                                   "zh": "圖像能否幫助我們討論還看不見的概念？談生成式 AI、視覺溝通，以及一張圖像如何成為對話的起點。"},
                                  {"en": "Watch on YouTube ↗", "zh": "在 YouTube 觀看 ↗"}))
    return f'<aside class="home-stories" id="reading" aria-label="Articles and a talk">{"".join(stories)}</aside>'


def home_story(number, source, url, media, title, text, action):
    domain = urlsplit(url).netloc.removeprefix("www.")
    return f'''<article class="home-story">
<header class="home-story-head"><span class="num">{number}</span><span>{esc(source)}</span><a href="{esc(url)}" target="_blank" rel="noopener">{esc(domain)} ↗</a></header>
{media}
<div class="home-story-copy"><h2>{bi(title)}</h2><p>{bi(text)}</p><a href="{esc(url)}" target="_blank" rel="noopener">{bi(action)}</a></div>
</article>'''


def home_logos():
    logos = []
    for logo in ABOUT["recognition_logos"]:
        logos.append(
            f'<li><a{link_attrs(logo["href"])} title="{esc(logo["alt"])}">'
            f'<img src="{esc(logo["src"])}" alt="{esc(logo["alt"])}" width="{logo["width"]}" height="{logo["height"]}" '
            f'style="--logo-width:{logo["display_width"]}px" loading="lazy" decoding="async"></a></li>')
    return f'''<section class="home-logos" aria-labelledby="home-logos-heading">
<header class="home-logos-heading"><h2 class="lbl" id="home-logos-heading">{bi({"en":"Awards, talks & research", "zh":"獎項、演講與研究"})}</h2>
<a href="/about/#recognition">{bi({"en":"View profile ↗", "zh":"查看簡歷 ↗"})}</a></header>
<ul class="home-logos-list">{"".join(logos)}</ul>
</section>'''


def link_attrs(href):
    """Attributes for an outbound link; none when the original page no longer exists."""
    return f' href="{esc(href)}" target="_blank" rel="noopener"' if href else ""


def build_home():
    home = C("home.json")
    body = f"""
<div class="home-split">
<section class="hero" aria-label="HTU.">
<div class="hero-top"><div class="hero-intro"><span class="lbl">{bi(home['intro']['eyebrow'])}</span><p class="lede">{bi(home['intro']['body'])}</p></div></div>
<h1 class="mark" aria-label="HTU. — Hao Wei Tu 杜浩瑋"><span class="mark-type" aria-hidden="true">HTU<span class="mark-point"></span></span><span class="ground-lens" aria-hidden="true"></span></h1>
<div class="hero-bar grid"><span class="lbl place-label"><span class="en">{PLACE} / Taipei</span><span class="zh">{PLACE}／台北</span></span><a class="hero-down" href="/work/"><span class="en">View selected work</span><span class="zh">瀏覽作品選輯</span><span aria-hidden="true">↗</span></a></div>
</section>
{home_features()}
</div>
{home_logos()}
<section class="home-note grid" aria-label="About the practice">
<p><span class="en">Identity, books, exhibitions and design research. From the construction of a letter to the way an image is read in space.</span><span class="zh">品牌識別、書籍、展覽與設計研究。從一個字母的結構，到圖像在空間中被觀看的方式。</span></p>
<a href="/about/"><span class="en">About Hao Wei Tu<br>Biography, awards &amp; research ↗</span><span class="zh">關於杜浩瑋<br>簡歷、獎項與研究 ↗</span></a>
</section>
"""
    ld = json.loads(json.dumps(PERSON))
    for node in ld.get("@graph", []):
        if node.get("@type") == "ProfilePage":
            node["dateModified"] = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    write("index.html", page(
        "/", "HTU. — Hao Wei Tu 杜浩瑋, communication designer & researcher",
        f"Portfolio of Hao Wei Tu (杜浩瑋): identities, books, exhibitions and research between {PLACE} and Taipei.",
        body, jsonld=ld, og_type="profile", body_cls="home"))


# ── work index ─────────────────────────────────────────
def work_row(p, n):
    """A short project introduction beside an authored group of previews.

    Rows keep the fixed order of projects.json; n is the row's number in it."""
    plan = INDEX_LAYOUTS[p["id"]]
    panels = []
    for item in plan["items"]:
        if item["kind"] == "loop":
            media = next(m for m in p["media"] if m.get("name") == item["name"])
            tag, r = loop_tag(p, media)
        elif item["kind"] == "custom":
            im = item if item.get("src") else p["index_image"]
            r = im["w"] / im["h"]
            tag = f'<img src="{esc(im["src"])}" width="{im["w"]}" height="{im["h"]}" alt="{esc(im["alt"])}" loading="lazy" decoding="async">'
        else:
            im = next(im for im in p["images"] if im["file"] == item["file"])
            r = ratio(p, im["file"])
            tag = img_tag(p, im, "(max-width: 720px) 46vw, 28vw")
        panels.append(f'<span style="flex:{r:.4f}">{tag}</span>')
    tags = ", ".join(x for x in [p["discipline"]["en"], year(p)] if x)
    tags_zh = "，".join(x for x in [p["discipline"]["zh"], year(p)] if x)
    return (f'<li class="w-row" id="{p["id"]}" data-filters="{" ".join(p["filters"])}"><a href="/work/{p["id"]}/">'
            f'<span class="w-text"><span class="w-title">{bi(short(p))}</span>'
            f'<span class="w-tags mono"><span class="w-index num">{n:02d}</span>{bi({"en": tags, "zh": tags_zh})}</span>'
            f'<span class="w-description">{bi(p["index_description"])}</span></span>'
            f'<span class="w-strip" data-count="{len(panels)}" style="--group-width:{plan["width"] * 100:g}%;--group-max:{plan.get("max_width",300)}px">{"".join(panels)}</span></a></li>')


def build_work():
    counts = {k: sum(k in p["filters"] for p in PROJECTS) for k, *_ in FILTERS}
    filt = [f'<button type="button" data-filter="all" aria-pressed="true"><span class="en">All</span><span class="zh">全部</span></button>']
    filt += [f'<button type="button" data-filter="{k}" aria-pressed="false"><span class="en">{en}</span><span class="zh">{zh}</span></button>'
             for k, en, zh in sorted(FILTERS, key=lambda f: -counts[f[0]]) if counts[k]]
    rows = "\n".join(work_row(p, n) for n, p in enumerate(PROJECTS, 1))
    body = f"""
<div class="page">
<header class="w-header"><h1 class="w-hd"><span class="en">Selected work</span><span class="zh">作品選輯</span></h1><p class="w-intro"><span class="en">Identity, editorial, exhibitions<br>and design research. 2017–now.</span><span class="zh">品牌識別、書籍、展覽與設計研究。<br>2017 至今。</span></p></header>
<div class="w-tools mono" role="group" aria-label="Filter">{"".join(filt)}<button type="button" class="motion-toggle" data-pause-previews aria-pressed="false" aria-label="Pause motion previews / 暫停動態預覽"><span class="en">Pause motion</span><span class="zh">暫停動態</span></button></div>
<ul class="w-list" data-view="index">
{rows}
</ul>
</div>
"""
    write("work/index.html", page(
        "/work/", "Work — HTU. Hao Wei Tu 杜浩瑋",
        "Selected work by Hao Wei Tu: brand identities, book covers, exhibition campaigns, packaging and design research.",
        body, current="work", body_cls="work"))


# ── project pages ──────────────────────────────────────
def loop_tag(p, m):
    meta = MEDIA.get(p["id"], {}).get(m["name"])
    if not meta:
        return None, 1
    base = f"/assets/media/{p['id']}/{m['name']}"
    w, h = meta["w"], meta["h"]
    tag = (f'<video class="loop" autoplay muted loop playsinline preload="none" poster="{base}.jpg" width="{w}" height="{h}" '
           f'aria-label="{esc(m["title"]["en"])}"><source src="{base}.mp4" type="video/mp4"></video>')
    return tag, w / h


def case_image(p, file, lazy=True):
    im = next(im for im in p["images"] if im["file"] == file)
    return (f'<figure class="case-figure">{img_tag(p, im, "(max-width: 720px) 92vw, 1100px", lazy=lazy)}'
            f'<figcaption class="mono">{bi(im.get("caption", im["alt"]))}</figcaption></figure>')


def case_item(p, key):
    """One cell of a row: an image file, or "loop:<name>" for a silent video. Returns (html, ratio)."""
    if not key.startswith("loop:"):
        return case_image(p, key), ratio(p, key)
    m = next(m for m in p["media"] if m.get("name") == key[5:])
    tag, r = loop_tag(p, m)
    if not tag:
        raise SystemExit(f"{p['id']}: run build_media.py first, {key} has no video")
    return f'<figure class="case-figure">{tag}<figcaption class="mono">{bi(m["title"])}</figcaption></figure>', r


def case_sections(p, plan):
    result = []
    for n, section in enumerate(plan["sections"]):
        layout = section["layout"]
        if "images" in section:
            media_class = f"case-media layout-{layout}"
            style = ""
            cells = [case_item(p, key) for key in section["images"]]
            if section.get("equal_height"):
                # Widths follow the originals' aspect ratios so their heights match.
                columns = " ".join(f"minmax(0,{r:.8f}fr)" for _, r in cells)
                media_class += " equal-height"
                style = f' style="--case-columns:{columns}"'
            visual = f'<div class="{media_class}"{style}>{"".join(html for html, _ in cells)}</div>'
        else:
            ids = section.get("media", [])
            entries = [m for key in ids for m in p.get("media", []) if key == m.get("name", m.get("id"))]
            if layout == "film":
                visual = films({**p, "media": entries}, img_url(p["id"], p["cover"]))
            else:
                cards = []
                for m in entries:
                    tag, r = loop_tag(p, m)
                    if tag:
                        cards.append(f'<figure class="case-figure">{tag}<figcaption class="mono">{bi(m["title"])}</figcaption></figure>')
                columns = {4: "four", 3: "three", 2: "pair"}.get(len(cards), "wide")
                visual = f'<div class="case-media layout-{columns}">{"".join(cards)}</div>' if cards else ""
        if not visual:
            continue
        text = f'<p>{bi(section["text"])}</p>' if section.get("text") else ""
        heading = f'<h2 id="section-{n}">{bi(section["heading"])}</h2>' if section.get("heading") else ""
        if heading or text:
            result.append(f'<section class="case-section"><div class="case-copy">{heading}{text}</div>{visual}</section>')
        else:
            # A row without its own copy continues the row above.
            result.append(f'<section class="case-section is-continued">{visual}</section>')
    return "\n".join(result)


def films(p, poster):
    out = []
    for m in p.get("media", []):
        title = bi(m["title"])
        if m["kind"] == "film":
            if not MEDIA.get(p["id"], {}).get(m["name"]):
                continue
            src = f"/assets/media/{p['id']}/{m['name']}.mp4"
            poster = f"/assets/media/{p['id']}/{m['name']}.jpg"
            poster += f'?v={int((ROOT / poster.lstrip("/")).stat().st_mtime)}'
            out.append(f'<figure class="film rv"><button class="film-play" type="button" data-video="{src}" aria-label="Play: {esc(m["title"]["en"])}" '
                       f'style="background-image:url(\'{poster}\')"><span class="film-btn" aria-hidden="true"></span>'
                       f'<span class="film-label">{title}</span></button>'
                       + (f'<figcaption class="mono"><a href="{esc(m["watch_url"])}" target="_blank" rel="noopener">YouTube ↗</a></figcaption>' if m.get("watch_url") else "") + '</figure>')
        elif m["kind"] in ("youtube", "behance"):
            src = (f"https://www.youtube-nocookie.com/embed/{m['id']}?autoplay=1&rel=0" if m["kind"] == "youtube"
                   else f"https://www-ccv.adobe.io/v1/player/ccv/{m['id']}/embed?api_key=behance1&bgcolor=%23191919")
            host = "YouTube" if m["kind"] == "youtube" else "Behance"
            out.append(f'<figure class="film rv"><button class="film-play" type="button" data-src="{src}" aria-label="Play: {esc(m["title"]["en"])}" '
                       f'style="background-image:url(\'{poster}\')"><span class="film-btn" aria-hidden="true"></span>'
                       f'<span class="film-label">{title}<span class="mute"> — {host}</span></span></button></figure>')
    if not out:
        return ""
    return f'<section class="films" aria-label="Films">{"".join(out)}</section>'


def build_projects():
    total = len(PROJECTS)
    for n, p in enumerate(PROJECTS):
        nxt = PROJECTS[(n + 1) % total]
        prv = PROJECTS[n - 1]
        c = cover(p)
        meta = [("Discipline", "類型", bi(p["discipline"]))]
        if p.get("client"):
            meta.append(("Client / context", "客戶／脈絡", bi(p["client"])))
        if year(p):
            meta.append(("Year", "年份", f'<span class="num">{year(p)}</span>'))
        meta_html = "".join(f'<div><dt><span class="en">{en}</span><span class="zh">{zh}</span></dt><dd>{v}</dd></div>' for en, zh, v in meta)
        paras = (
            "".join(f'<p class="en">{esc(t)}</p>' for t in p["description"]["en"]) +
            "".join(f'<p class="zh" lang="zh-Hant">{esc(t)}</p>' for t in p["description"]["zh"]))
        credits = "".join(f"<li>{bi(cr)}</li>" for cr in p["credits"])
        side = f'<div class="side-block"><h2><span class="en">Credits</span><span class="zh">團隊</span></h2><ul>{credits}</ul></div>'
        if p.get("recognition"):
            items = []
            for r in p["recognition"]:
                label = bi({"en": r["en"], "zh": r["zh"]})
                label = f'<a href="{esc(r["href"])}" rel="noopener" target="_blank">{label}</a>' if r.get("href") else label
                items.append(f'<li><span class="yr num">{r["year"]}</span><span>{label}</span></li>')
            side += f'<div class="side-block"><h2><span class="en">Recognition</span><span class="zh">獲獎</span></h2><ul class="rec">{"".join(items)}</ul></div>'
        plan = LAYOUTS[p["id"]]
        lead = plan["lead"]
        tags = ", ".join(x for x in [p["discipline"]["en"], year(p)] if x)
        tags_zh = "，".join(x for x in [p["discipline"]["zh"], year(p)] if x)
        body = f"""
<article class="page proj">
<header class="p-head grid"><h1 class="p-title">{bi(short(p))}</h1><p class="p-tags mono">{bi({"en": tags, "zh": tags_zh})}</p></header>
<div class="case-lead layout-{lead['width']}">{case_image(p, lead['image'], lazy=False)}</div>
<section class="p-text grid">
<div class="p-body">{paras}</div>
<aside class="p-side"><dl class="p-meta">{meta_html}</dl>{side}</aside>
</section>
{case_sections(p, plan)}
<nav class="p-next"><a href="/work/"><span class="en">Index</span><span class="zh">作品列表</span></a><a href="/work/{nxt['id']}/" rel="next"><span class="en">Next</span><span class="zh">下一件</span>: {bi(short(nxt))} →</a></nav>
</article>
"""
        desc = p["description"]["en"][0]
        desc = desc if len(desc) < 300 else desc[:297].rsplit(" ", 1)[0] + "…"
        ld = {
            "@context": "https://schema.org", "@type": "CreativeWork",
            "name": p["title"]["en"], "alternateName": p["title"]["zh"] if p["title"]["zh"] != p["title"]["en"] else None,
            "url": f"{SITE}/work/{p['id']}/", "image": SITE + img_url(p["id"], c["file"]),
            "description": " ".join(p["description"]["en"]), "genre": p["discipline"]["en"],
            "creator": {"@id": f"{SITE}/#person"},
        }
        if p.get("year"):
            ld["dateCreated"] = str(p["year"])
        ld = {k: v for k, v in ld.items() if v is not None}
        write(f"work/{p['id']}/index.html", page(
            f"/work/{p['id']}/", f"{p['title']['en']} — HTU. Hao Wei Tu 杜浩瑋", desc, body,
            image=SITE + img_url(p["id"], c["file"]), jsonld=ld, current="work", og_type="article", body_cls="project"))


# ── about ──────────────────────────────────────────────
def about_asset(src, size="full"):
    return ABOUT_IMAGES.get(src, {}).get(size) or "/" + quote(src)


def zoom_picture(src, alt, position=""):
    """A picture that opens larger on the page; without JavaScript it opens the file."""
    size = ABOUT_IMAGES.get(src, {})
    dims = f' width="{size["w"]}" height="{size["h"]}"' if size else ""
    rule = "object-fit:contain" if position == "whole" else f"object-position:{position}"
    style = f' style="{esc(rule)}"' if position else ""
    full = esc(about_asset(src))
    return f'<a class="ab-zoom" href="{full}" data-zoom target="_blank" rel="noopener"><img src="{full}"{dims} alt="{esc(alt)}"{style} loading="lazy" decoding="async"></a>'


def hover_photo(r, name=""):
    """Moving the mouse over a record shows its photograph, or the project it was given for."""
    gallery = r.get("gallery") or r.get("photo", {}).get("gallery")
    if gallery:
        return f' data-peek="{esc(about_asset(gallery[0]["src"], "preview"))}"'
    projects = ABOUT["editorial"]["hover_projects"]
    pid = r.get("hover") or projects.get(r.get("href")) or projects.get(name)
    p = next((p for p in PROJECTS if p["id"] == pid), None)
    return f' data-peek="{img_url(pid, cover(p)["file"], 800)}"' if p else ""


def row_html(r):
    """One line of a record list, with its sub-entries in view."""
    def link(text, rec):
        if rec.get("href"):
            return f'<a href="{esc(rec["href"])}" rel="noopener" target="_blank">{text}</a>'
        if rec.get("gallery"):  # no page to visit, so the name opens the photograph; this also serves touch screens
            g = rec["gallery"][0]
            return f'<a href="{esc(about_asset(g["src"]))}" data-zoom data-alt="{esc(g["alt"])}" target="_blank" rel="noopener">{text}</a>'
        return text
    main = link(bi({lang: strip_tags(r["title"][lang]) for lang in ("en", "zh")}), r)
    sub = f'<span class="row-sub">{bi(r["sub"], raw=True)}</span>' if r.get("sub") else ""
    items = "".join(
        f'<li{hover_photo(it, strip_tags(it["name"]["en"]))}><span class="num mute">{esc(it["year"])}</span><span>{link(bi({lang: strip_tags(it["name"][lang]) for lang in ("en", "zh")}), it)}</span>'
        f'<span>{bi(it["result"], raw=True)}</span></li>' for it in r.get("items") or [])
    more = f'<ul class="row-more">{items}</ul>' if items else ""
    return (f'<li class="row"><div class="row-line"{hover_photo(r)}><span class="row-yr num">{esc(r["year"])}</span>'
            f'<span class="row-main"><b>{main}</b>{sub}</span><span class="row-res">{esc(r.get("result") or "")}</span></div>{more}</li>')


def press_row(r):
    t = {"en": strip_tags(r["title"]["en"]), "zh": strip_tags(r["title"]["zh"])}
    if r.get("items"):
        items = [{"year": "", "name": it["title"], "href": it["href"], "result": it["pub"]} for it in r["items"]]
        sub = r.get("count")
        return row_html({"year": r["year"], "title": t, "href": None, "sub": sub, "result": "", "items": items, "gallery": r.get("gallery")})
    return row_html({"year": r["year"], "title": t, "href": r.get("href"), "sub": None,
                     "result": strip_tags((r.get("pub") or {}).get("en", "")), "items": [], "gallery": r.get("gallery")})


def build_about():
    b, ed = ABOUT["bio"], ABOUT["editorial"]
    yt = re.search(r"embed/([\w-]+)", b.get("video") or "")
    vid = yt.group(1) if yt else ""
    video = (f'<div class="ab-talk-player"><button class="video-btn" type="button" data-yt="{vid}" '
             f'aria-label="Play: TEDxSwinburne talk by Hao Wei Tu" '
             f'style="background-image:url(\'https://i.ytimg.com/vi/{vid}/hqdefault.jpg\')">'
             f'<span class="ab-play">▶ <span class="en">Watch the talk</span><span class="zh">觀看演講</span></span></button></div>') if vid else ""

    def heading(key, en, zh):
        return f'<h2 class="ab-heading" id="{key}-h">{bi({"en": en, "zh": zh})}</h2>'

    def preview(key, en, zh, body):
        """A long list that shows its first part and fades; one button opens the rest. Without JavaScript it is all open."""
        return (f'<div class="ab-preview" data-preview><div class="ab-preview-body" id="{key}-all">{body}</div>'
                f'<button type="button" class="ab-preview-button" aria-expanded="false" aria-controls="{key}-all"><span class="when-closed">{bi({"en": en, "zh": zh})}</span>'
                f'<span class="when-open">{bi({"en": "Show less", "zh": "收合"})}</span><span aria-hidden="true">↓</span></button></div>')

    crops = ed["image_positions"]

    def card(r):
        """A record led by its photograph. Two photographs share the card side by side."""
        gallery = r["gallery"]
        title = bi({lang: strip_tags(r["title"][lang]) for lang in ("en", "zh")})
        if r.get("href"):
            title = f'<a href="{esc(r["href"])}" target="_blank" rel="noopener">{title}<span aria-hidden="true">&nbsp;↗</span></a>'
        sub = f'<p>{bi(r["sub"], raw=True)}</p>' if r.get("sub") else ""
        pair = len(gallery) > 1
        columns = " ".join(f'{ABOUT_IMAGES[g["src"]]["w"] / ABOUT_IMAGES[g["src"]]["h"]:.4f}fr' for g in gallery)
        pics = "".join(zoom_picture(g["src"], g["alt"], "" if pair else crops.get(g["src"], "")) for g in gallery)
        return (f'<li class="ab-card{" is-pair" if pair else ""}"><div class="ab-card-pics"{f" style={chr(34)}grid-template-columns:{columns}{chr(34)}" if pair else ""}>{pics}</div>'
                f'<div class="ab-card-meta"><span class="num">{esc(r["year"])}</span><span>{esc(strip_tags(r.get("result") or ""))}</span></div><h3>{title}</h3>{sub}</li>')

    selected = [ABOUT["recognition"][r["group"]]["rows"][r["row"]] for r in ed["selected_recognition"]]
    award_cards = "".join(card(r) for r in selected if r.get("gallery"))
    award_rows = "".join(row_html(r) for r in selected if not r.get("gallery"))
    groups = ABOUT["recognition"][2:4]
    archive = "".join(f'<div class="ab-archive-group"><h3>{bi(g["title"], raw=True)}</h3>'
                      f'<ul class="rows">{"".join(row_html(r) for r in g["rows"])}</ul></div>' for g in groups)
    awards_more = preview("awards", "Show all awards & exhibitions, 2018–2025", "顯示 2018–2025 全部獎項與展覽", archive)
    service = [r for r in ABOUT["recognition"][4]["rows"] if r.get("result") != "Finalist"]
    service_cards = "".join(card(r) for r in service if r.get("gallery"))
    service_rows = "".join(row_html(r) for r in service if not r.get("gallery"))
    all_bio = f'<p>{bi(b["lede"], raw=True)}</p>' + "".join(f'<p>{bi(p, raw=True)}</p>' for p in b["paragraphs"])
    bio_more = f'<div class="ab-full-bio"><h2 class="lbl mute">{bi({"en": "Biography", "zh": "簡歷"})}</h2>{all_bio}</div>'

    client_links = {"Rainbow Town": "rainbow-town", "Attakai": "attakai", "Downtown Grocer": "downtown-grocer", "Fishmonger": "fishmonger", "HNZ Constructions": "hnz-constructions"}
    clients = []
    for c in ABOUT["clients"]:
        name = strip_tags(c["name"])
        title = f'<a href="/work/{client_links[name]}/">{esc(name)} ↗</a>' if name in client_links else esc(name)
        clients.append(f'<li>{title}</li>')

    features = []
    for i in ed["selected_press"]:
        r = ABOUT["press"][i]
        g = r["gallery"][0]
        features.append(f'<li class="ab-card"><a class="ab-card-link" href="{esc(r["href"])}" target="_blank" rel="noopener">'
                        f'<span class="ab-card-pics"><img src="{esc(about_asset(g["src"]))}" alt="{esc(g["alt"])}" style="object-position:{esc(crops.get(g["src"], "50% 0"))}" loading="lazy" decoding="async"></span>'
                        f'<span class="ab-card-meta"><span class="num">{esc(r["year"])}</span><span>{bi(r["pub"])}</span></span>'
                        f'<h3>{bi(r["title"], raw=True)}<span aria-hidden="true">&nbsp;↗</span></h3></a></li>')
    printed = ed["print_feature"]
    cover, spread = printed["images"]

    def print_page(im):
        return (f'<a class="ab-zoom" href="{esc(im["src"])}" data-zoom target="_blank" rel="noopener"><img src="{esc(im["src"])}" width="{im["width"]}" height="{im["height"]}" '
                f'alt="{esc(im["alt"])}" loading="lazy" decoding="async"></a>')
    print_feature = (f'<article class="ab-print">{print_page(spread)}<div class="ab-print-foot">{print_page(cover)}'
                     f'<div><h3>{bi(printed["title"])}</h3><p>{bi(printed["detail"])}</p>'
                     f'<a class="ab-text-link" href="{esc(printed["href"])}" target="_blank" rel="noopener">{bi({"en": "Read online ↗", "zh": "線上閱讀 ↗"})}</a></div></div></article>')
    press_rows = "".join(press_row(r) for i, r in enumerate(ABOUT["press"]) if i not in ed["selected_press"] + ed["listed_press"])
    press_listed = "".join(press_row(ABOUT["press"][i]) for i in ed["listed_press"])
    press_more = preview("coverage", "Show all interviews & coverage", "顯示全部專訪與報導", f'<ul class="rows">{press_rows}</ul>')
    links = "".join(f'<a href="{esc(l["href"])}" rel="noopener" target="_blank">{esc(l["label"])} <span aria-hidden="true">↗</span></a>'
                    for l in ABOUT["links"] if not l["href"].startswith("mailto:"))
    sections = [("profile", "Profile", "簡介"), ("talk", "TEDx talk", "TEDx 演講"), ("press", "In print & online", "專訪與報導"), ("recognition", "Selected recognition", "獲獎選錄"),
                ("exchange", "Teaching & exchange", "教學與交流"), ("clients", "Selected clients", "合作品牌"), ("elsewhere", "Elsewhere", "其他平台")]
    names = {key: (en, zh) for key, en, zh in sections}
    index = "".join(f'<a href="#{key}">{bi({"en": en, "zh": zh})}</a>' for key, en, zh in sections)

    body = f"""
<div class="ab-split">
<div class="ab-side">
<h1>Hao Wei Tu <span lang="zh-Hant">杜浩瑋</span></h1>
<img class="ab-portrait-main" src="/assets/about/portrait-tedx-2000.webp" srcset="/assets/about/portrait-tedx-1000.webp 1000w, /assets/about/portrait-tedx-2000.webp 2000w" sizes="(min-width: 901px) 72vw, 100vw" alt="Hao Wei Tu speaking at TEDxSwinburne" width="2000" height="1333" fetchpriority="high">
<div class="ab-side-foot"><nav class="ab-index" aria-label="About sections">{index}</nav>
<p class="ab-contact"><span>{PLACE} ↔ Taipei</span><a href="mailto:{EMAIL}">{EMAIL} ↗</a></p></div>
</div>
<div class="ab-main">
<section class="ab-section" id="profile" aria-label="Profile">
<p class="ab-intro">{bi(ed["intro"])}</p>
<div class="ab-practice-copy"><div><h2 class="lbl mute">{bi({"en":"Design practice", "zh":"設計實務"})}</h2><p>{bi(ed["practice"])}</p></div><div><h2 class="lbl mute">{bi({"en":"Research", "zh":"研究"})}</h2><p>{bi(ed["research"])}</p></div></div>
{bio_more}
</section>

<section class="ab-section" id="talk" aria-labelledby="talk-h">
{heading("talk", *names["talk"])}
<div class="ab-talk">{video}<div class="ab-card-meta"><span class="num">2025</span><span>TEDxSwinburne</span></div><h3>Generative AI as a human-centered visualisation tool</h3><p>{bi(ed["talk"])}</p><a class="ab-text-link" href="https://www.youtube.com/watch?v={vid}" target="_blank" rel="noopener">YouTube ↗</a></div>
</section>

<section class="ab-section" id="press" aria-labelledby="press-h">
{heading("press", *names["press"])}
{print_feature}
<ul class="ab-cards is-square">{"".join(features)}</ul>
<ul class="rows">{press_listed}</ul>
{press_more}
</section>

<section class="ab-section" id="recognition" aria-labelledby="recognition-h">
{heading("recognition", *names["recognition"])}
<ul class="ab-cards">{award_cards}</ul>
<ul class="rows">{award_rows}</ul>
{awards_more}
</section>

<section class="ab-section" id="exchange" aria-labelledby="exchange-h">
{heading("exchange", *names["exchange"])}
<ul class="ab-cards">{service_cards}</ul>
<ul class="rows">{service_rows}</ul>
</section>

<section class="ab-section" id="clients" aria-labelledby="clients-h">
{heading("clients", *names["clients"])}
<p class="ab-credit">D&amp;D Creative · {PLACE} · 2022–{bi({"en":"present", "zh":"至今"})}</p><ul class="ab-client-list">{"".join(clients)}</ul>
</section>

<section class="ab-section" id="elsewhere" aria-labelledby="elsewhere-h">
{heading("elsewhere", *names["elsewhere"])}
<div class="ab-link-list">{links}</div>
</section>
</div>
</div>
"""
    write("about/index.html", page(
        "/about/", "About — HTU. Hao Wei Tu 杜浩瑋",
        f"Biography, design practice, research, awards and conversations with Hao Wei Tu, a communication designer working between {PLACE} and Taipei.",
        body, current="about", body_cls="about"))


def build_404():
    body = """<section class="lost"><p class="lbl mute">404</p><p class="title">HTU<span style="color:var(--accent)">?</span></p>
<p><span class="en">This page has moved or never existed.</span><span class="zh">這個頁面已經搬走，或從來不存在。</span></p>
<p><a href="/work/"><span class="en">See the work</span><span class="zh">看作品</span></a> · <a href="/"><span class="en">Home</span><span class="zh">首頁</span></a></p></section>"""
    write("404.html", page("/404.html", "Not found — HTU.", "Page not found.", body).replace(
        '<meta name="robots" content="index, follow, max-image-preview:large">', '<meta name="robots" content="noindex">'))


def build_sitemap():
    today = dt.date.today().isoformat()
    urls = ["/", "/work/", "/about/"] + [f"/work/{p['id']}/" for p in PROJECTS]
    items = "\n".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{items}\n</urlset>\n')


def build_llms():
    """Keep the Portfolio section of llms.txt in step with the work pages."""
    f = ROOT / "llms.txt"
    if not f.exists():
        return
    text = f.read_text(encoding="utf-8")
    lines = [f"- {p['title']['en']} ({p['discipline']['en']}{', ' + year(p) if year(p) else ''}): {SITE}/work/{p['id']}/"
             for p in PROJECTS]
    section = "## Portfolio\n\n" + "\n".join(lines) + "\n\n"
    if "## Portfolio" in text:
        text = re.sub(r"## Portfolio\n.*?(?=^## )", section, text, flags=re.S | re.M)
    else:
        text = text.replace("## Contact", section + "## Contact", 1)
    f.write_text(text, encoding="utf-8")


def main():
    global CSS_V, JS_V
    CSS_V = int((ROOT / "assets/site.css").stat().st_mtime)
    JS_V = int((ROOT / "assets/site.js").stat().st_mtime)
    missing = [(p["id"], i["file"]) for p in PROJECTS for i in p["images"] if i["file"] not in IMAGES.get(p["id"], {})]
    if missing:
        raise SystemExit(f"run scripts/build_images.py first; no image data for {missing}")
    ids = {p["id"] for p in PROJECTS}
    for d in (ROOT / "work").iterdir() if (ROOT / "work").exists() else []:
        if d.is_dir() and d.name not in ids:
            shutil.rmtree(d)
            print("removed page", d.name)
    build_home()
    build_work()
    build_projects()
    build_about()
    build_404()
    build_sitemap()
    build_llms()
    from build_mentorship import build as build_mentorship
    build_mentorship(page)
    print(f"built home, work, {len(PROJECTS)} projects, about, mentorship, 404, sitemap")


if __name__ == "__main__":
    main()
