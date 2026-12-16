#!/bin/bash
# Refreshes vox.json from the Mac: VOX turns away servers and command-line downloads, but not Safari,
# so Safari opens each VOX page (tools/vox_grab.applescript), tools/vox_parse.py reads it, and
# tools/make_vox.py builds vox.json, which is then pushed. Run by the LaunchAgent that
# tools/vox_mac_install.sh sets up; safe to run by hand too:  bash tools/vox_mac.sh
set -u
# Everything runs inside main(), so bash has read the whole file before "git pull" can change it.
main() {
export GIT_TERMINAL_PROMPT=0 PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
cd "$(dirname "$0")/.." || return 1
echo "== $(date '+%F %T') VOX refresh"
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
VOX=https://kwt.voxcinemas.com/movies
pgrep -xq Safari && SAFARI_WAS_OPEN=1 || SAFARI_WAS_OPEN=0

git pull -q --rebase origin main || { echo "git pull failed"; return 1; }

grab() { osascript tools/vox_grab.applescript "$1" > "$2" 2>> "$W/errors"; }
grab "$VOX/whatson" "$W/whatson.html"; sleep 3
grab "$VOX/comingsoon" "$W/comingsoon.html"
python3 tools/vox_parse.py now "$W/whatson.html" > "$W/now.txt"
if [ ! -s "$W/now.txt" ]; then   # one more try if What's On came back empty
  sleep 5; grab "$VOX/whatson" "$W/whatson.html"
  python3 tools/vox_parse.py now "$W/whatson.html" > "$W/now.txt"
fi
python3 tools/vox_parse.py soon "$W/comingsoon.html" > "$W/soon.txt"
if [ "$(grep -o '/movies/[a-z0-9-]*' "$W/now.txt")" = "$(grep -o '/movies/[a-z0-9-]*' "$W/soon.txt")" ]; then echo "Coming Soon read wrong (same as What's On), nothing pushed"; return 1; fi
: > "$W/days.txt"
for slug in $(sed 's#.*/movies/##' "$W/now.txt"); do
  sleep 4   # one film at a time, a few seconds apart
  grab "$VOX/$slug" "$W/film.html" && python3 tools/vox_parse.py days "$W/film.html" "$slug" >> "$W/days.txt"
done
[ "$SAFARI_WAS_OPEN" = 0 ] && osascript -e 'tell application "Safari" to quit'
[ -s "$W/errors" ] && { echo "Safari problems:"; cat "$W/errors"; }

echo "$(wc -l < "$W/now.txt" | tr -d ' ') showing, $(wc -l < "$W/soon.txt" | tr -d ' ') coming soon, $(wc -l < "$W/days.txt" | tr -d ' ') last days read"
python3 tools/make_vox.py "$W/now.txt" "$W/soon.txt" "$W/days.txt" || { echo "make_vox refused, nothing pushed"; return 1; }

git add vox.json
if git diff --cached --quiet; then echo "no change"; return 0; fi
git -c user.name=aynatiq8 -c user.email=aynatiq8@users.noreply.github.com commit -q -m "VOX Kuwait list for $(TZ=Asia/Kuwait date +%F) (Mac)"
git push -q origin main && echo "pushed" || { echo "push failed"; return 1; }
}
main "$@"
