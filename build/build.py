#!/usr/bin/env python3
"""Builds the static Kilted Farmers site from the content copied off Square Online.

Input:  raw/pages.json, raw/products.json, raw/images.json, images/
Output: the site files at the repo root (index.html, flavors/, recipe pages, ...)

Every link is relative, so the site works both at its preview address
(a sub-folder) and at www.thekiltedfarmer.com. Page addresses match the old
Square ones (/recipes, /garlic-parmesan-noodles, ...) so old links keep working.
"""
import html, json, os, re, shutil, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else ROOT
R = lambda p: os.path.join(ROOT, p)

PAGES = json.load(open(R('raw/pages.json')))
# each recipe page's photos, in recipe order, from the Square editor (the first copy missed most of them)
RECIPE_IMGS = json.load(open(R('raw/recipe_images.json'))) if os.path.exists(R('raw/recipe_images.json')) else {}
PRODUCTS = json.load(open(R('raw/products.json')))
IMGMAP = {k.split('?')[0]: v for k, v in json.load(open(R('raw/images.json'))).items()}
for f in ['IMG_2036_1709922488', 'IMG_3767_1720398911', 'IMG_0241_1697919747', 'IMG_0505_1699401573']:
    IMGMAP['https://cc170e6ce45aa8017ae9.cdn6.editmysite.com/uploads/b/cc170e6ce45aa8017ae9651e53ec881223fff274325db909543dfe14db4343ba/' + f + '.jpeg'] = f + '.jpg'

SITE = 'The Kilted Farmers'
EMAIL = 'thekiltedfarmerhomestead@gmail.com'
PHONE = '(517) 630-6066'
PHONE_TEL = '+15176306066'
ADDRESS = '119 South Main Street<br>Concord, MI 49237'
SHARE = 'https://share.thekiltedfarmer.com/'
SANTA = 'https://thepeoplesvoices.org/Kilted-Santa/'
# Justin's books, music and podcast: every bit they earn means less the pasta has to
AUTHOR_PAGE = 'https://www.amazon.com/author/justinfairchild'
AMAZON = lambda q: 'https://www.amazon.com/s?k=' + q.replace(' ', '+') + '&i=stripbooks'
BOOKS = [
    ('The Universe’s Guide to Being a Good Human', 'A funny, warm little guide to being a better human, full of laughs and things worth thinking about.', AUTHOR_PAGE),
    ('The Accuser', 'A novel told by Satan himself: how ownership became the trap, and the one man who decides to build a world without it.', AUTHOR_PAGE),
    ('The World We Choose', 'A look at the world we could build together if survival weren’t for sale.', 'https://a.co/d/007noScc'),
    ('Unchained: Living Without Money (ebook)', 'What life could look like without money, drawn from years of actually living it: giving freely, sharing what we have, and building community around contribution.', 'https://books2read.com/u/3G6AQd'),
    ('The Contributionist Guidebook (ebook)', 'A practical guide to Contributionism: how to start living by giving, and how to build it into your home and your community.', 'https://books2read.com/u/ml0OpP'),
]
PODCAST = [('Spotify', 'https://open.spotify.com/show/3GLBhspO4o9qGaOY7P0kK0'), ('Apple Podcasts', 'https://podcasts.apple.com/podcast/id1816647361')]
MUSIC = [('Listen on Spotify, Apple Music & more', 'https://distrokid.com/hyperfollow/everydaycitizens/millenial-feels')]
SANTA_GIVE = 'https://thepeoplesvoices.org/Kilted-Santa/giveforward.html'
SANTA_GOFUNDME = 'https://gofund.me/4cf21e0cc'
NO_SHIP = 'We’re not taking shipping orders right now. Pick up our pasta at our kitchen in Concord, at the farmers markets, or through the Community Share.'
GIFT = 'https://squareup.com/gift/MLFVC52SQYCHH/order'
FACEBOOK = 'https://www.facebook.com/thekiltedfarmer'
TWITTER = 'https://twitter.com/thekiltedfarmer'

INFO_PAGES = [  # (slug, nav label)
    ('about-us', 'About Us'),
    ('adopt-a-hive-program', 'Adopt-A-Hive Program'),
    ('local-suppliers', 'Local Suppliers'),
    ('news-excerpts', 'News'),
    ('the-kilted-santa-project', 'The Kilted Santa Project'),
]

def esc(s): return html.escape(s, quote=True)

def slugify(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

# ── flavors ──────────────────────────────────────────────────────────────
# Square kept register buttons (market prices, grant reimbursements) in the
# same list as the real flavors; only real flavors go on the public site.
NOT_FLAVORS = re.compile(r'^(grant|buy |1/2|aa |ann arbor|jxn|breaking bread|traditional pasta$|the community apiary)', re.I)

def clean_desc(s):
    s = re.sub(r'\s+', ' ', html.unescape(s or '')).strip()
    return s

flavors = {}
for p in PRODUCTS:
    if NOT_FLAVORS.search(p['name']) or not (p['imgs'] or len(p['desc']) > 100):
        continue
    slug = slugify(p['name'])
    imgs = [IMGMAP[u.split('?')[0]] for u in p['imgs'] if u.split('?')[0] in IMGMAP]
    f = flavors.get(slug)
    if f:  # Square had two "Red Bell Pepper Garlic Parsley" listings; merge them
        if len(p['desc']) > len(f['desc']): f['desc'] = clean_desc(p['desc'])
        f['imgs'] += [i for i in imgs if i not in f['imgs']]
        continue
    flavors[slug] = {'slug': slug, 'name': p['name'], 'desc': clean_desc(p['desc']), 'imgs': imgs, 'old': p.get('url') or ''}
FLAVORS = sorted(flavors.values(), key=lambda f: f['name'].lower())

# ── recipe pages ─────────────────────────────────────────────────────────
RETIRED = ('good-deed-loan-pledge',)  # finished projects, no longer on the site
RECIPE_SLUGS = [k for k in PAGES if k not in dict(INFO_PAGES) and k not in ('home', 'recipes') + RETIRED]
def page_title(slug):
    return re.sub(r'\s*\|.*$', '', PAGES[slug]['title']).strip()

# recipes index order and display names come from Square's recipes page
recipe_index = []
for m in re.finditer(r'<h2>(.*?)</h2>\s*(?:</div>\s*<div>\s*)*<a href="https?://(?:www\.)?thekiltedfarmer\.com/([a-z0-9-]+)"', PAGES['recipes']['html'], re.S):
    name = re.sub(r'<[^>]+>', '', m.group(1)).strip()
    if m.group(2) in PAGES: recipe_index.append((m.group(2), html.unescape(name)))
seen = {s for s, _ in recipe_index}
for s in RECIPE_SLUGS:
    if s not in seen: recipe_index.append((s, page_title(s)))

WORD_FIX = {'jalapeno': 'jalapeno', 'zuccini': 'zucchini', 'habenero': 'habanero', 'fettuccine': '', 'noodles': '', 'pasta': '', 'and': '', 'italian': ''}
def words(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return frozenset(w for w in (WORD_FIX.get(w, w) for w in re.findall(r'[a-z]+', s)) if w)
RECIPE_BY_WORDS = {}
for s, name in recipe_index:
    if s == 'sauce-recipes': continue
    RECIPE_BY_WORDS.setdefault(words(name), s)
    RECIPE_BY_WORDS.setdefault(words(page_title(s)), s)
def recipe_for(flavor_name):
    w = words(flavor_name)
    if w in RECIPE_BY_WORDS: return RECIPE_BY_WORDS[w]
    if w == frozenset({'traditional', 'egg'}): return RECIPE_BY_WORDS.get(frozenset({'egg'}))
    # otherwise the recipe page whose flavor words are all in this flavor's name, most specific first
    best = max((rw for rw in RECIPE_BY_WORDS if rw and rw <= w), key=len, default=None)
    return RECIPE_BY_WORDS[best] if best else None

# ── cleaning Square's page markup ────────────────────────────────────────
FLAVOR_BY_OLD = {}
for f in FLAVORS:
    m = re.search(r'/product/([^/]+)/', f['old'] or '')
    if m: FLAVOR_BY_OLD[m.group(1)] = f['slug']

def local_link(href, pre):
    m = re.match(r'https?://(?:www\.)?thekiltedfarmer\.com(/[^?#]*)?', href)
    if not m: return href
    path = (m.group(1) or '/').strip('/')
    if path in ('', 'home'): return pre + './'
    if path.startswith('s/shop'): return pre + 'flavors/'
    pm = re.match(r'product/([^/]+)', path)
    if pm: return pre + 'flavors/' + (FLAVOR_BY_OLD.get(pm.group(1), '') and FLAVOR_BY_OLD[pm.group(1)] + '.html')
    if path in RETIRED: return pre + './'
    if path in PAGES or path == 'recipes': return pre + path + '.html'
    return pre + './'

def clean(h, pre):
    def img(m):
        src = html.unescape(m.group(1)).split('?')[0]
        name = IMGMAP.get(src) or IMGMAP.get(src.replace('www.thekiltedfarmer.com', 'cc170e6ce45aa8017ae9.cdn6.editmysite.com'))
        return '<img src="%simages/%s" alt="%s" loading="lazy">' % (pre, name, m.group(2)) if name else ''
    h = re.sub(r'<img src="([^"]+)" alt="([^"]*)">', img, h)
    h = re.sub(r'href="([^"]+)"', lambda m: 'href="%s"' % esc(local_link(html.unescape(m.group(1)), pre)), h)
    h = re.sub(r'</?div>', '\n', h)
    # Square "buttons" were links wrapping a paragraph
    h = re.sub(r'<a href="([^"]+)">\s*<p>(.*?)</p>\s*</a>', lambda m: '<p><a class="btn" href="%s">%s</a></p>' % (m.group(1), m.group(2).strip()) if re.sub(r'<br>|\s', '', m.group(2)) else '', h, flags=re.S)
    h = re.sub(r'<p>(\s|<br>)*</p>', '', h)
    h = re.sub(r'<(h[2-4]|strong|em|li)>(\s|<br>)*</\1>', '', h)
    h = re.sub(r'(<br>\s*)+</(p|h[2-4]|li)>', r'</\2>', h)
    h = re.sub(r'<(p|h[2-4])>(\s|<br>)+', r'<\1>', h)
    # bare web addresses (the News page) become links
    def autolink(seg):
        return re.sub(r'(?<!["=>])(https?://[^\s<]+)', lambda m: '<a href="%s">%s</a>' % (m.group(1), m.group(1)), seg)
    parts = re.split(r'(<a\b.*?</a>|<[^>]+>)', h, flags=re.S)
    h = ''.join(p if p.startswith('<') else autolink(p) for p in parts)
    h = re.sub(r'\n\s*\n+', '\n', h)
    return h.strip()

# ── page shell ───────────────────────────────────────────────────────────
NAV = [('./', 'Home'), ('flavors/', 'Our Pastas'), ('recipes.html', 'Recipes'), (SHARE, 'Community Share'), ('books-music-podcast.html', 'Books, Music & Podcast')] + \
      [(s + '.html', l) for s, l in INFO_PAGES] + [(GIFT, 'Gift Card')]

def shell(title, body, pre, active='', desc='Handmade, flavored pastas made from locally sourced ingredients in Concord, Michigan.', wide=False):
    links = ''.join('<a href="%s"%s>%s</a>' % (h if h.startswith('http') else pre + h, ' class="on"' if h == active else '', esc(l)) for h, l in NAV)
    full_title = title + (' · ' + SITE if title != SITE else ' · Handmade pasta in Concord, MI')
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc[:300])}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(desc[:300])}">
<meta property="og:image" content="https://www.thekiltedfarmer.com/images/logo.jpg">
<meta name="theme-color" content="#1B4332">
<link rel="icon" href="{pre}images/logo.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{pre}site.css">
</head>
<body>
<header class="top">
  <a class="brand" href="{pre}./"><img src="{pre}images/logo.jpg" alt="The Kilted Farmers logo" width="56" height="56"><span><b>The Kilted Farmers</b><small>Handmade pasta · Concord, MI</small></span></a>
  <details class="menu"><summary aria-label="Menu"><span></span><span></span><span></span></summary><nav>{links}</nav></details>
</header>
<nav class="bar">{links}</nav>
<main class="{'wide' if wide else 'page'}">
{body}
</main>
<footer class="foot">
  <div class="foot-in">
    <div><img src="{pre}images/logo.jpg" alt="" width="64" height="64"></div>
    <div><b>The Kilted Farmers</b><br>{ADDRESS}<br><a href="tel:{PHONE_TEL}">{PHONE}</a><br><a href="mailto:{EMAIL}">{EMAIL}</a></div>
    <div class="soc"><a href="{FACEBOOK}">Facebook</a><a href="{TWITTER}">X / Twitter</a><a href="{SHARE}">Community Share</a><a href="{GIFT}">Gift cards</a></div>
  </div>
  <p class="copy">© 2026 The Kilted Farmers</p>
</footer>
</body>
</html>
'''

def write(path, text):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full) or '.', exist_ok=True)
    open(full, 'w').write(text)

def card(f, pre):
    img = f['imgs'][0] if f['imgs'] else 'logo.jpg'
    return '<a class="fcard" href="%sflavors/%s.html"><img src="%simages/%s" alt="%s" loading="lazy"><span>%s</span></a>' % (pre, f['slug'], pre, img, esc(f['name']), esc(f['name']))

BY_SLUG = {f['slug']: f for f in FLAVORS}

# ── home ─────────────────────────────────────────────────────────────────
def home():
    pre = ''
    popular = [BY_SLUG[s] for s in ['sourdough-pasta', 'garlic-parmesan-pasta', 'create-your-own-custom-pasta', 'acorn-squash-pasta'] if s in BY_SLUG]
    after = PAGES['home']['html'].split('Customer Review Photos', 1)[-1]
    reviews = re.findall(r'<h3>([^<]*)</h3>\s*(?:</?div>\s*)*<h4>([^<]*)</h4>', after)
    rv = ''.join('<figure class="review"><blockquote>“%s”</blockquote><figcaption>%s</figcaption></figure>' % (q.strip().strip('"').strip(), w.strip()) for q, w in reviews)
    hours_m = re.search(r'<p>(Monday.*?)</p>', PAGES['home']['html'], re.S)
    hours = hours_m.group(1) if hours_m else ''
    custom = BY_SLUG.get('create-your-own-custom-pasta')
    body = f'''
<section class="hero" style="background-image:linear-gradient(rgba(27,67,50,.55),rgba(27,67,50,.7)),url('images/IMG_2036_1709922488.jpg')">
  <div><h1>Welcome To The Kilted Farmer’s Market!</h1><p class="lead">America’s Best Hand Made Pastas</p>
  <p><a class="btn light" href="flavors/">See our pastas</a> <a class="btn ghost" href="recipes.html">Get your yum on</a></p></div>
</section>
<div class="page">
<section>
  <h2>Most popular</h2>
  <p>Looking for a pasta flavor we don’t have or have a new pasta flavor idea? <a href="mailto:{EMAIL}">Shoot us an email</a> and we’ll add it!</p>
  <p class="notice">📦 {NO_SHIP}</p>
  <div class="grid">{''.join(card(f, pre) for f in popular)}</div>
  <p><a class="btn" href="flavors/">View all our pastas</a></p>
</section>
{f'<section class="feature"><img src="images/{custom["imgs"][0]}" alt=""><div><p class="kicker">🔥 Fresh off the pasta roller: try our newest flavor! 🍝</p><h2>{esc(custom["name"])}</h2><p>{esc(custom["desc"])}</p><p><a class="btn" href="flavors/{custom["slug"]}.html">Learn more</a></p></div></section>' if custom and custom['imgs'] else ''}
<section class="callout">
  <h2>The Community Share</h2>
  <p>Fresh traditional pasta from our kitchen in Concord, prepaid and picked up each week. The more neighbors who join, the lower the price for everyone.</p>
  <p><a class="btn" href="{SHARE}">Join the Community Share</a></p>
</section>
<section class="feature-plain">
  <h2>More from Justin</h2>
  <p>Besides pasta, Justin writes books, makes music and hosts a podcast. Every read, listen and share helps support our family.</p>
  <p><a class="btn" href="books-music-podcast.html">See his books, music &amp; podcast</a></p>
</section>
<section>
  <h2>For amazing recipes to match our pastas</h2>
  <p><a class="btn" href="recipes.html">Get Your Yum On!!</a></p>
</section>
<section>
  <h2>Customer review photos</h2>
  <div class="photos"><img src="images/IMG_3767_1720398911.jpg" alt="" loading="lazy"><img src="images/IMG_0241_1697919747.jpg" alt="" loading="lazy"><img src="images/IMG_0505_1699401573.jpg" alt="" loading="lazy"></div>
  <div class="reviews">{rv}</div>
</section>
<section class="two">
  <div><h2>Location &amp; Hours</h2><p>{ADDRESS}<br><a href="tel:{PHONE_TEL}">{PHONE}</a><br><a href="mailto:{EMAIL}">{EMAIL}</a></p><p>{hours}</p></div>
  <div><h2>Any questions for us?</h2><p>Reach out to us and let us know: call <a href="tel:{PHONE_TEL}">{PHONE}</a> or email <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
  <h2>Interested in becoming a Kilted Farmers pasta retailer?</h2><p><a class="btn" href="mailto:{EMAIL}?subject=Becoming%20a%20Kilted%20Farmers%20pasta%20retailer">Email us about carrying our pasta</a></p>
  <h2>Stay in the loop</h2><p>Follow us on <a href="{FACEBOOK}">Facebook</a> for our latest news, the pasta of the week and special recipes.</p></div>
</section>
</div>'''
    write('index.html', shell(SITE, body, pre, active='./', wide=True))

# ── flavors ──────────────────────────────────────────────────────────────
def flavor_pages():
    body = '<h1>Our Pastas</h1><p class="lead">Every pasta is made by hand from fresh, locally sourced ingredients and air dried the old-fashioned way. </p><p class="notice">📦 %s</p><div class="grid">%s</div>' % (esc(NO_SHIP), ''.join(card(f, '../') for f in FLAVORS))
    write('flavors/index.html', shell('Our Pastas', body, '../', active='flavors/'))
    for f in FLAVORS:
        pre = '../'
        imgs = ''.join('<img src="%simages/%s" alt="%s">' % (pre, i, esc(f['name'])) for i in f['imgs']) or '<img src="%simages/logo.jpg" alt="">' % pre
        r = recipe_for(f['name'])
        rec = '<p><a class="btn" href="%s%s.html">Recipes for %s</a></p>' % (pre, r, esc(f['name'])) if r else '<p><a class="btn" href="%srecipes.html">Find recipes</a></p>' % pre
        body = f'''<p class="crumb"><a href="./">← All our pastas</a></p>
<div class="flavor"><div class="fimgs">{imgs}</div>
<div><h1>{esc(f["name"])}</h1><p>{esc(f["desc"])}</p>{rec}
<p class="notice">📦 {NO_SHIP}</p>
<p class="muted">Questions? Call <a href="tel:{PHONE_TEL}">{PHONE}</a> or <a href="mailto:{EMAIL}">email us</a>.</p></div></div>'''
        write('flavors/%s.html' % f['slug'], shell(f['name'], body, pre, active='flavors/', desc=f['desc']))

# ── recipes ──────────────────────────────────────────────────────────────
def with_photos(slug, h):
    imgs = [i for i in RECIPE_IMGS.get(slug, []) if os.path.exists(os.path.join(ROOT, 'images', i))]
    if not imgs: return h
    h = re.sub(r'<img [^>]*>', '', h)  # the partial copy's photos; the full set goes back in below
    heads = list(re.finditer(r'</h3>', h))
    tag = lambda i: '<img src="images/%s" alt="" loading="lazy">' % i
    if len(heads) >= len(imgs):
        for m, i in reversed(list(zip(heads, imgs))):
            h = h[:m.end()] + tag(i) + h[m.end():]
        return h
    # more photos than recipes: one per recipe, the rest shown together at the end
    for m, i in reversed(list(zip(heads, imgs))):
        h = h[:m.end()] + tag(i) + h[m.end():]
    return h + '<div class="gallery">' + ''.join(tag(i) for i in imgs[len(heads):]) + '</div>'

def recipe_pages():
    lst = ''.join('<a class="rlink" href="%s.html">%s</a>' % (s, esc(n)) for s, n in recipe_index if s != 'sauce-recipes')
    body = f'''<h1>The Kilted Farmers Pasta Recipes</h1>
<div class="feature"><img src="images/IMG_0414_1698868230.jpg" alt=""><div><h2>Sauces</h2><p>Marinara, Alfredo, pesto and more to go with any of our pastas.</p><p><a class="btn" href="sauce-recipes.html">View sauce recipes</a></p></div></div>
<p class="lead">Select the pasta you’re interested in to see a list of matching recipes!</p>
<div class="rlist">{lst}</div>'''
    write('recipes.html', shell('Recipes', body, '', active='recipes.html'))
    for s in RECIPE_SLUGS:
        t = page_title(s)
        h = with_photos(s, clean(PAGES[s]['html'], ''))
        # Square's "Click to Buy" buttons went to the old shop; point them at the pasta's own page instead
        fl = next((f for f in FLAVORS if recipe_for(f['name']) == s), None)
        to = ('flavors/%s.html' % fl['slug'], 'See our %s' % esc(fl['name'])) if fl else ('flavors/', 'See all our pastas')
        h = re.sub(r'<a class="btn" href="[^"]*">\s*Click to Buy\s*</a>', '<a class="btn" href="%s">%s</a>' % to, h)
        body = '<p class="crumb"><a href="recipes.html">← All recipes</a></p><h1>%s</h1><div class="prose">%s</div>' % (esc(t), h)
        write(s + '.html', shell(t, body, '', active='recipes.html'))

SANTA_NOW = f'''<h2>The Kilted Santa Project 2026</h2>
<p>Welcome to the 7th annual Kilted Santa Project! This year, families, adopters and ELVES all sign up in one place.</p>
<div class="santa-links">
<a class="santa-card" href="{SANTA}#family"><b>🎄 Need a little help this Christmas?</b><span>Sign up your family. Share your kids’ first names, ages and wishes. Photos stay private and are never posted.</span></a>
<a class="santa-card" href="{SANTA}#adopt"><b>🎁 Adopt a family</b><span>Pick a family and shop their wish list to make their Christmas.</span></a>
<a class="santa-card" href="{SANTA}#volunteer"><b>🧝 Be one of Santa’s ELVES</b><span>Enthusiastic Loving Volunteers Empowering Santa: Kilted Santas, wrappers, shoppers, drivers and more.</span></a>
<a class="santa-card" href="{SANTA_GOFUNDME}"><b>💝 Chip in</b><span>Give to the Kilted Santa GoFundMe. It all goes to gifts, clothes and essentials for families.</span></a>
<a class="santa-card" href="{SANTA_GIVE}"><b>🙌 Give it forward</b><span>Ways your family can help others this season, from bell ringing to warm-up bags.</span></a>
</div>
<p>Deliveries happen on or just before Christmas Eve. We work hard to match every family, but we can’t promise every family gets adopted, so the more adopters and ELVES who join, the more families we can reach.</p>
<p><a class="btn" href="{SANTA}">Go to the Kilted Santa sign-up page</a></p>'''

def info_pages():
    for s, label in INFO_PAGES:
        h = clean(PAGES[s]['html'], '')
        if s == 'the-kilted-santa-project':
            h = h.split('<h2>The Kilted Santa Project 2024</h2>')[0].rstrip() + '\n' + SANTA_NOW
        body = ('<h1>%s</h1>' % esc(page_title(s)) if not re.match(r'\s*(<img[^>]*>\s*)?<h2>', h) else '') + '<div class="prose">%s</div>' % h
        write(s + '.html', shell(page_title(s), body, '', active=s + '.html'))

def more_page():
    books = ''.join(f'<a class="santa-card book" href="{u}"><b>📖 {esc(t)}</b><span>{esc(d)}</span></a>' for t, d, u in BOOKS)
    pod = ' '.join(f'<a class="btn" href="{u}">Listen on {esc(l)}</a>' for l, u in PODCAST)
    music = (' '.join(f'<a class="btn" href="{u}">{esc(l)}</a>' for l, u in MUSIC)) if MUSIC else ''
    body = f'''<h1>More from Justin</h1>
<p class="lead">Besides pasta, Justin writes books, makes music and hosts a podcast. Every read, listen and share helps support our family.</p>
<h2>📚 Books</h2>
<div class="santa-links">{books}</div>
<p><a class="btn" href="{AUTHOR_PAGE}">See all of Justin’s books on Amazon</a></p>
<h2>🎙️ Living Unchained, the podcast</h2>
<p>Justin’s podcast about life beyond money: community, giving, and building a world where survival isn’t for sale.</p>
<p>{pod}</p>
{('<h2>🎵 Everyday Citizens, the music</h2><p>Songs made from Justin’s own poetry, across all kinds of styles. Start with <i>Millennial Feels</i>.</p><p>' + music + '</p>') if music else ''}
<div class="prose"><p class="notice">Following, sharing or leaving an honest review helps a lot too. It’s how other people find them.</p></div>'''
    write('books-music-podcast.html', shell('Books, Music & Podcast', body, '', active='books-music-podcast.html', desc='Books, the Living Unchained podcast and music from Justin Fairchild of The Kilted Farmers.'))

def extras():
    # old Square addresses (/s/shop, /product/...) land on the matching new page
    old = json.dumps(FLAVOR_BY_OLD)
    body = f'''<h1>Page not found</h1><p>That page has moved. <a href="/">Head home</a> or see <a href="/flavors/">all our pastas</a>.</p>
<script>(function(){{var p=location.pathname,m=p.match(/\\/product\\/([^\\/]+)/),old={old};
if(m)location.replace('/flavors/'+(old[m[1]]?old[m[1]]+'.html':''));else if(/^\\/s\\/shop/.test(p))location.replace('/flavors/');}})();</script>'''
    write('404.html', shell('Page not found', body, '/'))
    shutil.copy(os.path.join(ROOT, 'build', 'site.css'), os.path.join(OUT, 'site.css'))
    if OUT != ROOT:
        if os.path.exists(os.path.join(OUT, 'images')): shutil.rmtree(os.path.join(OUT, 'images'))
        shutil.copytree(os.path.join(ROOT, 'images'), os.path.join(OUT, 'images'))
    write('.nojekyll', '')

home(); flavor_pages(); recipe_pages(); info_pages(); more_page(); extras()
print('flavors', len(FLAVORS), 'recipe pages', len(RECIPE_SLUGS), 'matched recipes', sum(1 for f in FLAVORS if recipe_for(f['name'])))
print('no recipe match:', [f['name'] for f in FLAVORS if not recipe_for(f['name'])])
