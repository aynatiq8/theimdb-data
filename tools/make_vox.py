"""Builds vox.json from two plain-text lists copied off VOX Kuwait's pages.

now.txt  — one film per line:  Title | /movies/slug
soon.txt — one film per line:  Title | /movies/slug | 16 December 2026   (or "none")
days.txt (optional) — one film per line:  slug | 20261215 [| 20261210]   or   slug | none   (the last day its VOX page has showtimes
          for, and optionally the first; a first day after tomorrow means advance booking)
Usage:  python3 tools/make_vox.py now.txt soon.txt [days.txt]   → writes vox.json (refuses if the lists look broken)
"horizon" = the furthest day any film has showtimes for. A film whose last day is 2+ days before that is
probably ending; the site tags it "Ends <day>".
"""
import json, re, sys, datetime
MONTHS = {m: i + 1 for i, m in enumerate(['january','february','march','april','may','june','july','august','september','october','november','december'])}

def rows(path, with_date):
    out = []
    for line in open(path, encoding='utf-8'):
        parts = [p.strip() for p in line.strip().split('|')]
        if len(parts) < 2 or not parts[1].startswith('/movies/'):
            continue
        slug = parts[1].split('/movies/')[1].strip('/').lower()
        if not re.fullmatch(r'[a-z0-9-]+', slug):
            continue
        item = {'slug': slug, 'title': parts[0]}
        if with_date and len(parts) > 2:
            m = re.search(r'(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})', parts[2])
            if m and m.group(2).lower() in MONTHS:
                item['date'] = '%s-%02d-%02d' % (m.group(3), MONTHS[m.group(2).lower()], int(m.group(1)))
        if slug not in {x['slug'] for x in out}:
            out.append(item)
    return out

now, soon = rows(sys.argv[1], False), rows(sys.argv[2], True)
if len(sys.argv) > 3:
    last, first, none = {}, {}, set()
    iso = lambda d: d[:4] + '-' + d[4:6] + '-' + d[6:]
    for line in open(sys.argv[3], encoding='utf-8'):
        parts = [p.strip() for p in line.split('|')]
        if len(parts) == 2 and parts[1] == 'none':
            none.add(parts[0].lower())
            continue
        if len(parts) in (2, 3) and re.fullmatch(r'\d{8}', parts[1]):
            slug = parts[0].lower().strip('/').split('/movies/')[-1]
            last[slug] = iso(parts[1])
            if len(parts) == 3 and re.fullmatch(r'\d{8}', parts[2]):
                first[slug] = iso(parts[2])
    # later than tomorrow: late in the evening VOX's pages start at "Tomorrow" for films already showing
    soonest = (datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).date() + datetime.timedelta(days=1)).isoformat()
    # films on What's On whose page has no showtimes: kept on the list but marked, so the site doesn't count them
    # as showing (ignored if it's most of the list: then the pages were probably misread)
    if none and len(none) * 2 < len(now):
        for item in now:
            if item['slug'] in none:
                item['none'] = True
    for item in now:
        if item['slug'] in last:
            item['last'] = last[item['slug']]
        # on What's On but its first showtime is after tomorrow (advance booking): make sure Coming Soon has its
        # opening day, so the site says "Opens <day>" and not "Now showing"
        f = first.get(item['slug'])
        if f and f > soonest:
            s = next((x for x in soon if x['slug'] == item['slug']), None)
            if s is None:
                soon.append({'slug': item['slug'], 'title': item['title'], 'date': f})
            elif not s.get('date') or s['date'] < f:
                s['date'] = f
if len(now) < 5:
    sys.exit('refusing: only %d films on What\'s On — VOX page probably not read properly' % len(now))
kw = datetime.timezone(datetime.timedelta(hours=3))
data = {'at': datetime.datetime.now(kw).isoformat(timespec='seconds'), 'source': 'VOX Kuwait pages, read daily',
        'now': now, 'soon': soon}
lasts = [x['last'] for x in now if 'last' in x]
if len(lasts) >= 5:   # too few pages read → no horizon, so nothing gets an "Ends" tag
    data['horizon'] = max(lasts)
json.dump(data, open('vox.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('vox.json: %d showing, %d coming soon' % (len(now), len(soon)))
