-- Opens one VOX page in Safari, waits for it to load, prints its HTML and closes that tab.
-- It finds the tab by its address, so other open Safari windows are never read.
-- Usage: osascript tools/vox_grab.applescript "https://kwt.voxcinemas.com/movies/whatson"
on run a
  set u to item 1 of a
  tell application "Safari"
    make new document with properties {URL:u}
    repeat 60 times
      delay 1
      repeat with w in windows
        repeat with t in tabs of w
          try
            if (URL of t) contains u then
              -- VOX first serves an empty check page that reloads itself, so wait for the real page,
              -- and check it really is the page asked for (its canonical address)
              if (do JavaScript "var c=document.querySelector('link[rel=canonical]'); (document.readyState=='complete' && c && c.href.replace(/\\/$/,'')=='" & u & "' && document.body.innerHTML.length>5000) ? 'ready' : 'wait'" in t) is "ready" then
                delay 2
                set h to do JavaScript "document.documentElement.outerHTML" in t
                close t
                return h
              end if
            end if
          end try
        end repeat
      end repeat
    end repeat
  end tell
  error "timed out: " & u
end run
