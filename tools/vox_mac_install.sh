#!/bin/bash
# Sets up the daily VOX refresh on this Mac (a LaunchAgent that runs tools/vox_mac.sh every day at 09:00;
# if the Mac is asleep then, it runs when the Mac wakes). Log: ~/Library/Logs/vox-refresh.log
# Remove with:  launchctl bootout gui/$(id -u)/com.aynatiq8.vox-refresh; rm ~/Library/LaunchAgents/com.aynatiq8.vox-refresh.plist
REPO="$(cd "$(dirname "$0")/.." && pwd)"
P=~/Library/LaunchAgents/com.aynatiq8.vox-refresh.plist
mkdir -p ~/Library/LaunchAgents ~/Library/Logs
cat > "$P" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.aynatiq8.vox-refresh</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$REPO/tools/vox_mac.sh</string></array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>9</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>$HOME/Library/Logs/vox-refresh.log</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Logs/vox-refresh.log</string>
</dict></plist>
PLIST
launchctl bootout gui/$(id -u)/com.aynatiq8.vox-refresh 2>/dev/null
launchctl bootstrap gui/$(id -u) "$P" && echo "Installed: VOX refresh runs daily at 09:00. Log: ~/Library/Logs/vox-refresh.log"
