#!/bin/bash
# Daily Metrics Tracker for GT Capital
# Usage: ./daily-metrics.sh [add|view|summary]

METRICS_FILE="${HOME}/clawd/data/daily-metrics.json"
mkdir -p "$(dirname "$METRICS_FILE")"

# Initialize file if doesn't exist
if [[ ! -f "$METRICS_FILE" ]]; then
  echo '{"entries":[]}' > "$METRICS_FILE"
fi

TODAY=$(TZ="America/Los_Angeles" date +%Y-%m-%d)

add_entry() {
  echo "📊 Daily Metrics Entry for $TODAY"
  echo "=================================="
  
  read -p "Leads generated today: " leads
  read -p "Calls made: " calls
  read -p "Appointments set: " appointments
  read -p "Applications submitted: " applications
  read -p "Ad spend today (\$): " ad_spend
  read -p "Notes (optional): " notes
  
  # Add entry using jq
  jq --arg date "$TODAY" \
     --argjson leads "${leads:-0}" \
     --argjson calls "${calls:-0}" \
     --argjson appts "${appointments:-0}" \
     --argjson apps "${applications:-0}" \
     --argjson spend "${ad_spend:-0}" \
     --arg notes "$notes" \
     '.entries += [{"date": $date, "leads": $leads, "calls": $calls, "appointments": $appts, "applications": $apps, "ad_spend": $spend, "notes": $notes}]' \
     "$METRICS_FILE" > "${METRICS_FILE}.tmp" && mv "${METRICS_FILE}.tmp" "$METRICS_FILE"
  
  echo ""
  echo "✅ Entry saved!"
}

view_recent() {
  echo "📈 Recent Metrics (Last 7 Days)"
  echo "================================"
  jq -r '.entries | sort_by(.date) | reverse | .[0:7] | reverse | .[] | "\(.date): \(.leads) leads, \(.calls) calls, \(.appointments) appts, \(.applications) apps, $\(.ad_spend) spent"' "$METRICS_FILE"
}

show_summary() {
  echo "📊 Weekly Summary"
  echo "================="
  
  # Get last 7 days stats
  STATS=$(jq '[.entries | sort_by(.date) | reverse | .[0:7] | .[] | {leads, calls, appointments, applications, ad_spend}] | {
    total_leads: (map(.leads) | add),
    total_calls: (map(.calls) | add),
    total_appointments: (map(.appointments) | add),
    total_applications: (map(.applications) | add),
    total_spend: (map(.ad_spend) | add),
    days: length
  }' "$METRICS_FILE")
  
  LEADS=$(echo "$STATS" | jq '.total_leads // 0')
  CALLS=$(echo "$STATS" | jq '.total_calls // 0')
  APPTS=$(echo "$STATS" | jq '.total_appointments // 0')
  APPS=$(echo "$STATS" | jq '.total_applications // 0')
  SPEND=$(echo "$STATS" | jq '.total_spend // 0')
  DAYS=$(echo "$STATS" | jq '.days // 0')
  
  echo "Last $DAYS days:"
  echo "  📞 Leads: $LEADS"
  echo "  📱 Calls: $CALLS"
  echo "  📅 Appointments: $APPTS"
  echo "  📝 Applications: $APPS"
  echo "  💰 Ad Spend: \$$SPEND"
  
  if [[ $LEADS -gt 0 && $SPEND -gt 0 ]]; then
    CPL=$(echo "scale=2; $SPEND / $LEADS" | bc)
    echo "  📊 Cost per Lead: \$$CPL"
  fi
  
  if [[ $APPTS -gt 0 && $LEADS -gt 0 ]]; then
    CONV=$(echo "scale=1; ($APPTS / $LEADS) * 100" | bc)
    echo "  📈 Lead→Appt Rate: ${CONV}%"
  fi
}

case "${1:-view}" in
  add)
    add_entry
    ;;
  view)
    view_recent
    ;;
  summary)
    show_summary
    ;;
  *)
    echo "Usage: $0 [add|view|summary]"
    echo "  add     - Add today's metrics"
    echo "  view    - View last 7 days"
    echo "  summary - Weekly summary with KPIs"
    ;;
esac
