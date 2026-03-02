#!/usr/bin/env bash

if [ $# -eq 0 ]; then
  echo "Usage: $0 \"text to humanize\""
  exit 1
fi

TEXT="$1"

SESSION_ID=$(openssl rand -base64 32 | tr -dc 'a-z0-9' | head -c 26)
# CLICK_COUNT=$((RANDOM % 1 + 1))
CLICK_COUNT=1


curl 'https://www.humanizeai.io/humanize_adv.php' \
  -X POST \
  -H 'Content-Type: application/x-www-form-urlencoded; charset=UTF-8' \
  -H "Cookie: clickCount=${CLICK_COUNT}; humanizeai_session=${SESSION_ID}" \
  --data-urlencode "aiText=${TEXT}" \
  --data-urlencode 'captchaInput=' \
  --data-urlencode 'mode=BASIC' \
  --data-urlencode 'readability=Standard' \
  --data-urlencode 'freeze_keywords='
