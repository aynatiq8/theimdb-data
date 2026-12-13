"""Builds cinescape.json from Cinescape Kuwait's own feed (the one its website and app read).

Cinescape's website (www.cinescape.com.kw) is an app that reads https://api.cinescape.com.kw/api/content/ :
  movies        POST {"cinema":"all","experience":"all","genre":"all","language":"all","rating":"all","time":"all"}
                -> output.nowshowing[], output.advanceBooking[], output.comingsoon{n: {dated, comingSoon{n: film}}},
                   output.cinemas[] (id + name). Each film: id (HO000xxxxx), title, language, tag ("NEW",
                   "RE-RUN"...), openingDate ("17 Dec 2026") and movieCinemas (the cinema ids showing it).
  msessionsnew  POST {"dated":"","mid":"HO000xxxxx"} -> output.days[].dt: every day that film has showtimes,
                plus the first day's showtimes per cinema (output.daySessions[].cinema / .shows[].showTime).
                With "dated":"YYYY-MM-DD" it gives that day's showtimes per cinema instead.
  cinemas       GET -> the cinemas.
  Headers the website sends: Content-Type: application/json, Accept-Language: en, appversion: 3, platform: WEBSITE.
A film's page is /moviesessions/<title in lower case, spaces turned into hyphens>/<id>, the same rule the
website uses (so "Avengers: Doomsday" is /moviesessions/avengers:-doomsday/HO00004401).

Cinescape's firewall turns away servers (Claude's cloud, Netlify), so this can only be fed from a normal connection
in Kuwait. theIMDB reads the same feed itself, live, in the browser; this file is its backup copy.

NEVER read msessionsnew for many films in a row. Cloudflare bans the connection for a while ("Error 1015 · You are
being rate limited") and the ban also breaks the Cinescape app on the same Wi-Fi: on 13 Dec 2026, after every film's
days were read a few seconds apart, the app showed "Something went wrong" on any film. Fetch the sessions/<id>.json
answers one film at a time, at least 30 s apart, English films only if that's enough, and stop at the first refusal.
(theIMDB itself, from v4.40, reads them the same gentle way and keeps each film's days in the browser.)

Usage:  python3 tools/make_cinescape.py movies.json sessions/   -> writes cinescape.json (refuses if it looks broken)
  movies.json         the movies answer, saved as it came (trimmed copies with the same keys work too)
  sessions/<id>.json  the msessionsnew answer ("dated":"") for each film showing or on advance booking
                      (optional: a film without one gets no first/last day)
"horizon" = the furthest day that at least 40% of the films already showing have showtimes for. A film whose last
day is 2+ days before that is probably leaving Cinescape, and the site tags it.
"""
import datetime, json, math, os, re, sys

KW = datetime.timezone(datetime.timedelta(hours=3))


def day(s):
    """'17 Dec 2026' -> '2026-12-17' (None if it isn't a date)"""
    try:
        return datetime.datetime.strptime(str(s or '').strip(), '%d %b %Y').date().isoformat()
    except ValueError:
        return None


def film(f, names):
    title = str(f.get('title') or '')
    out = {'id': f['id'], 'title': title.strip(),
           'path': '/moviesessions/%s/%s' % (title.lower().replace(' ', '-'), f['id']),
           'lang': f.get('language') or ''}
    if f.get('tag'):
        out['tag'] = f['tag']
    where = [names[c] for c in (f.get('movieCinemas') or []) if c in names]
    if where:
        out['cinemas'] = where
    return out


def horizon(now, today):
    lasts = sorted((e['last'] for e in now if e.get('last') and not (e.get('first') and e['first'] > today)), reverse=True)
    if len(lasts) < 5:   # too few films read -> no horizon, so nothing gets an ending tag
        return None
    return lasts[math.ceil(len(lasts) * 0.4) - 1]


def build(movies, sessions_dir=None, today=None):
    today = today or datetime.datetime.now(KW).date().isoformat()
    o = (movies or {}).get('output') or {}
    names = {c['id']: c.get('name') for c in (o.get('cinemas') or []) if c.get('id') and c.get('name')}
    now, seen = [], set()
    for f in list(o.get('nowshowing') or []) + list(o.get('advanceBooking') or []):
        if not f or not f.get('id') or not re.fullmatch(r'[A-Z]{2}\d{8}', f['id']) or f['id'] in seen:
            continue
        seen.add(f['id'])
        e = film(f, names)
        path = sessions_dir and os.path.join(sessions_dir, f['id'] + '.json')
        if path and os.path.exists(path):
            days = sorted(d.get('dt') for d in ((json.load(open(path, encoding='utf-8')).get('output') or {}).get('days') or [])
                          if re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(d.get('dt') or '')))
            if days:
                e['first'], e['last'] = days[0], days[-1]
        if not e.get('first'):
            od = day(f.get('openingDate'))
            if od and od > today:   # advance booking with no days read: its opening day
                e['first'] = od
        now.append(e)
    soon = []
    for g in (o.get('comingsoon') or {}).values():
        for f in ((g or {}).get('comingSoon') or {}).values():
            if not f or not f.get('id') or f['id'] in seen:
                continue
            seen.add(f['id'])
            e = film(f, names)
            d = day(f.get('openingDate')) or day((g or {}).get('dated'))
            if d:
                e['date'] = d
            soon.append(e)
    if len(now) < 5:
        sys.exit('refusing: only %d films showing - Cinescape\'s list was probably not read properly' % len(now))
    data = {'at': datetime.datetime.now(KW).isoformat(timespec='seconds'), 'source': 'Cinescape Kuwait\'s own listings',
            'now': now, 'soon': soon}
    h = horizon(now, today)
    if h:
        data['horizon'] = h
    return data


if __name__ == '__main__':
    data = build(json.load(open(sys.argv[1], encoding='utf-8')), sys.argv[2] if len(sys.argv) > 2 else None)
    json.dump(data, open('cinescape.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('cinescape.json: %d showing or on advance booking, %d coming soon, horizon %s'
          % (len(data['now']), len(data['soon']), data.get('horizon')))
