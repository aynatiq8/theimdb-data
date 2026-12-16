"""Reads VOX Kuwait pages saved by tools/vox_mac.sh and prints the lines tools/make_vox.py takes.

  python3 tools/vox_parse.py now  whatson.html            -> "Title | /movies/slug" per film
  python3 tools/vox_parse.py soon comingsoon.html         -> "Title | /movies/slug | 17 December 2026" (or "none")
  python3 tools/vox_parse.py days film.html slug          -> "slug | last | first" (YYYYMMDD showtime days), "slug | none" (no showtimes), or nothing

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
        # "slug | last day | first day" (YYYYMMDD); the first day is later than today for a film on advance booking
        slug = sys.argv[3]
        nav = re.search(r'<nav class="date-filter">(.*?)</nav>', s, re.S)
        if not nav:
            # the film's own page (canonical address checked), but no showtime days at all
            if re.search(r'rel="canonical" href="[^"]*/movies/%s"' % re.escape(slug), s):
                print('%s | none' % slug)
            return
        today = datetime.datetime.now(KW).date()
        days = set(re.findall(r'\?d=(\d{8})', nav.group(1)))
        span = re.search(r'<span>\s*([^<]+?)\s*</span>', nav.group(1))   # the day on screen (no link)
        if span:
            label = span.group(1).strip().lower()
            if label == 'today':
                days.add(today.strftime('%Y%m%d'))
            elif label == 'tomorrow':
                days.add((today + datetime.timedelta(days=1)).strftime('%Y%m%d'))
            else:   # e.g. "Thu 24 Dec"
                m = re.search(r'(\d{1,2})\s+([A-Za-z]{3})', label)
                if m:
                    for y in (today.year, today.year + 1):
                        try:
                            d = datetime.datetime.strptime('%s %s %d' % (m.group(1), m.group(2).title(), y), '%d %b %Y').date()
                        except ValueError:
                            break
                        if d >= today - datetime.timedelta(days=1):
                            days.add(d.strftime('%Y%m%d'))
                            break
        if days:
            print('%s | %s | %s' % (slug, max(days), min(days)))

main()
