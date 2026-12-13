# theimdb-data

Kuwait cinema lists for theIMDB.

- `vox.json`: the films showing and coming soon at VOX Cinemas Kuwait. It's refreshed every morning from VOX's own What's On and Coming Soon pages. The site reads it from here, because VOX doesn't answer Netlify's servers. `tools/make_vox.py` turns the two lists copied off VOX's pages into `vox.json`.
- `cinescape.json`: the same for Cinescape: films showing or on advance booking (each with its Cinescape page, the cinemas showing it, and its first and last day with showtimes) and films coming soon. The site reads Cinescape's own feed live in the browser, so this file is its backup copy. `tools/make_cinescape.py` builds it from that feed, and the top of the script explains how the feed works. Cinescape's firewall turns away servers, so the file can only be refreshed from a normal connection in Kuwait. Never ask Cinescape for many films' showtimes in a row: its firewall then bans the connection for a while, and that also breaks the Cinescape app on the same Wi-Fi (see the top of the script).

Holds film names, cinema names, page addresses and dates only. No keys or personal data.
