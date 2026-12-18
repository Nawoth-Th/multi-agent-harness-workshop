#!/usr/bin/env bash
# Try the Kochchi Desk API with curl. All data is made up.
#
#   bash api/curl_examples.sh            run every example in order
#
# Or copy any single command into a terminal. Each one uses the same session ID,
# so the cancel and reset steps only change your own copy of the bookings.

API="${KOCHCHI_API:-https://kochchi-api-production.up.railway.app}"
SESSION="${SESSION:-curl-demo-$RANDOM}"

step() { printf '\n\033[1m%s\033[0m\n' "$1"; }

step "1. Is it up?"
curl -s "$API/health"; echo

step "2. What can it do?"
curl -s "$API/"; echo

step "3. Look up a booking (lookup_booking)"
curl -s -H "X-Session-Id: $SESSION" "$API/bookings/KD1002"; echo

step "4. Unknown booking: an error the model can read (HTTP 404)"
curl -s -w '  -> HTTP %{http_code}' -H "X-Session-Id: $SESSION" "$API/bookings/KD9999"; echo

step "5. Search trains, Kandy to Ella (search_trains)"
curl -s -G "$API/trains" --data-urlencode "origin=Kandy" --data-urlencode "destination=Ella"; echo

step "6. Same search, observation class only"
curl -s -G "$API/trains" --data-urlencode "origin=Kandy" --data-urlencode "destination=Ella" \
     --data-urlencode "travel_class=observation"; echo

step "7. Unknown station: lists the stations it knows (HTTP 400)"
curl -s -w '  -> HTTP %{http_code}' -G "$API/trains" --data-urlencode "origin=Kandy" \
     --data-urlencode "destination=Narnia"; echo

step "8. Cancel a booking and refund it (cancel_booking)"
curl -s -X POST -H "X-Session-Id: $SESSION" -H "Content-Type: application/json" \
     -d '{"reason": "plans changed"}' "$API/bookings/KD1004/cancel"; echo

step "9. Cancel it again: already cancelled (HTTP 409)"
curl -s -w '  -> HTTP %{http_code}' -X POST -H "X-Session-Id: $SESSION" -H "Content-Type: application/json" \
     -d '{"reason": "again"}' "$API/bookings/KD1004/cancel"; echo

step "10. Another session still sees KD1004 as confirmed"
curl -s -H "X-Session-Id: someone-else-$RANDOM" "$API/bookings/KD1004"; echo

step "11. Reset your bookings (reset_bookings)"
curl -s -X POST -H "X-Session-Id: $SESSION" "$API/reset"; echo

step "12. KD1004 is confirmed again"
curl -s -H "X-Session-Id: $SESSION" "$API/bookings/KD1004"; echo
