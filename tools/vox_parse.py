"""Reads VOX Kuwait pages saved by tools/vox_mac.sh and prints the lines tools/make_vox.py takes.

  python3 tools/vox_parse.py now  whatson.html            -> "Title | /movies/slug" per film
  python3 tools/vox_parse.py soon comingsoon.html         -> "Title | /movies/slug | 17 December 2026" (or "none")
  python3 tools/vox_parse.py days film.html slug          -> "slug | YYYYMMDD" (the film's last showtime day), or nothing

The lists come from the <article class="movie-summary" data-slug=".." data-title=".."> cards; a film page's days
come from its <nav class="date-filter">: every other day is a ?d=YYYYMMDD link, the day on screen is a plain
<span> ("Today", "Tomorrow" or a date label).
"""
import datetime, html, re, sys

KW = datetime.timezone(datetime.timedelta(hours=3))
CARD = re.compile(r'<article class="movie-summary"[^>]*?data-slug="([a-z0-9-]+)"[^>]*?data-title="([^"]*)"')


def cards(s):
    found = list(CARD.finditer(s))
    for i, m in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(s)
        yield m.group(1), html.unescape(m.group(2)).strip(), s[m.end():end]


def main():
    mode, path = sys.argv[1], sys.argv[2]
    s = open(path, encoding='utf-8', errors='replace').read()
    if mode in ('now', 'soon'):
        seen = set()
        for slug, title, body in cards(s):
            if slug in seen:
                continue
            seen.add(slug)
            if mode == 'now':
                print('%s | /movies/%s' % (title, slug))
            else:
                m = re.search(r'Release Date:</strong>\s*([^<]+)', body)
                print('%s | /movies/%s | %s' % (title, slug, m.group(1).strip() if m else 'none'))
    elif mode == 'days':
        slug = sys.argv[3]
        nav = re.search(r'<nav class="date-filter">(.*?)</nav>', s, re.S)
        if not nav:
            return
        days = re.findall(r'\?d=(\d{8})', nav.group(1))
        if days:
            print('%s | %s' % (slug, max(days)))
            return
        span = re.search(r'<span>\s*([^<]+?)\s*</span>', nav.group(1))
        today = datetime.datetime.now(KW).date()
        if span and span.group(1).lower() == 'today':
            print('%s | %s' % (slug, today.strftime('%Y%m%d')))
        elif span and span.group(1).lower() == 'tomorrow':
            print('%s | %s' % (slug, (today + datetime.timedelta(days=1)).strftime('%Y%m%d')))


main()
