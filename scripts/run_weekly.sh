#!/bin/zsh
# 매주 자동 실행용: 기사 수집 → 플랫폼 데이터 갱신
cd "$(dirname "$0")/.." || exit 1
/opt/homebrew/bin/python3 src/collect.py >> logs/launchd.log 2>&1
