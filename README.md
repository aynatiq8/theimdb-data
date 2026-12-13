# theimdb-data

The list of films showing and coming soon at VOX Cinemas Kuwait, for theIMDB. It's refreshed every morning from VOX's own What's On and Coming Soon pages and saved as `vox.json`. The site reads it from here, because VOX doesn't answer Netlify's servers.

`tools/make_vox.py` turns the two lists copied off VOX's pages into `vox.json`.

Holds film names, VOX page names and dates only. No keys or personal data.
