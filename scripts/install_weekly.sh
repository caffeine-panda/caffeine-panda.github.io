#!/bin/zsh
# 매주 월요일 09:30 에 기사 수집을 자동 실행하도록 등록합니다.
# 해제: launchctl bootout gui/$(id -u)/com.caffeinepanda.collect && rm ~/Library/LaunchAgents/com.caffeinepanda.collect.plist
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PLIST=~/Library/LaunchAgents/com.caffeinepanda.collect.plist
chmod +x "$ROOT/scripts/run_weekly.sh"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.caffeinepanda.collect</string>
  <key>ProgramArguments</key><array><string>$ROOT/scripts/run_weekly.sh</string></array>
  <key>StartCalendarInterval</key><dict><key>Weekday</key><integer>1</integer><key>Hour</key><integer>9</integer><key>Minute</key><integer>30</integer></dict>
  <key>StandardErrorPath</key><string>$ROOT/logs/launchd.err.log</string>
</dict></plist>
PL
launchctl bootout gui/$(id -u)/com.caffeinepanda.collect 2>/dev/null
launchctl bootstrap gui/$(id -u) "$PLIST" && echo "등록 완료: 매주 월요일 09:30 (맥이 잠자기 중이면 깨어난 뒤 실행)"
