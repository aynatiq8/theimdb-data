-- Opens one VOX page in Safari, waits for it to load, prints its HTML and closes that tab.
-- It finds the tab by its address, so other open Safari windows are never read.
-- Usage: osascript tools/vox_grab.applescript "https://kwt.voxcinemas.com/movies/whatson"
on run a
  set u to item 1 of a
  tell application "Safari"
    make new document with properties {URL:u}
    repeat 40 times
      delay 1
      repeat with w in windows
        repeat with t in tabs of w
          try
            if (URL of t) contains u then
              if (do JavaScript "document.readyState" in t) is "complete" then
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
