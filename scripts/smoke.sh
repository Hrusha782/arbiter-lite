#!/usr/bin/env bash
set -euo pipefail

base=${BASE_URL:-http://127.0.0.1:8080}
get() { curl --fail --silent --show-error --max-time 10 "$base$1"; }
post() {
  curl --fail --silent --show-error --max-time 10 -H 'Content-Type: application/json' \
    --data "$2" "$base$1"
}

get /health | python3 -c 'import json, sys; assert json.load(sys.stdin)["status"] == "ok"'
post /route '{"request":"Explain Python"}' | python3 -c \
  'import json, sys; r = json.load(sys.stdin); assert r["ok"] and r["choice"] == "study"'
chat=$(post /chats '{"title":"Smoke"}' | python3 -c 'import json, sys; print(json.load(sys.stdin)["id"])')
messages="/chats/$chat/messages"
first=$(post "$messages" '{"content":"remember this"}' | python3 -c \
  'import json, sys; print(json.load(sys.stdin)["user"]["id"])')
post "$messages" '{"content":"next message"}' >/dev/null
post "$messages" '{"content":"/clear"}' | python3 -c \
  'import json, sys; assert json.load(sys.stdin) == {"superseded": 4}'
get "$messages" | python3 -c 'import json, sys; assert json.load(sys.stdin) == []'
get "$messages?include_superseded=true" | python3 -c \
  'import json, sys; rows = json.load(sys.stdin); assert len(rows) == 4 and all(m["superseded"] for m in rows)'
post "$messages" "{\"content\":\"/reply $first continue\"}" | python3 -c \
  'import json, sys; m = json.load(sys.stdin)["assistant"]; i = int(sys.argv[1]); assert m["reply_to_id"] == i and f"reply_to=#{i}" in m["content"] and "remember this" in m["content"]' "$first"
get /metrics | grep 'http_requests_total' >/dev/null
printf 'Smoke OK: health, route, chat, clear, reply, metrics\n'
