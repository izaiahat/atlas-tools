#!/bin/bash
# Lead Scoring CLI wrapper
# Usage: ./score-leads.sh [args]
# Quick commands:
#   ./score-leads.sh              # Top 25 leads to call today
#   ./score-leads.sh hot          # Only hot leads (75+)
#   ./score-leads.sh summary      # Pipeline stats
#   ./score-leads.sh vet          # Veteran leads only
#   ./score-leads.sh export       # Export to CSV

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DATA_DIR="${GHL_DATA_DIR:-$HOME/clawd/data/ghl-import/raw}"

case "${1:-}" in
  hot)
    shift
    python3 "$SCRIPT_DIR/score_leads.py" --data-dir "$DATA_DIR" --min-score 75 "$@"
    ;;
  summary|stats)
    shift 2>/dev/null || true
    python3 "$SCRIPT_DIR/score_leads.py" --data-dir "$DATA_DIR" --summary "$@"
    ;;
  export)
    OUTFILE="${2:-$HOME/clawd/data/call-list-$(date +%Y-%m-%d).csv}"
    python3 "$SCRIPT_DIR/score_leads.py" --data-dir "$DATA_DIR" --export "$OUTFILE"
    echo "Exported to: $OUTFILE"
    ;;
  vet|vets)
    shift
    python3 "$SCRIPT_DIR/score_leads.py" --data-dir "$DATA_DIR" --source vet "$@"
    ;;
  survey)
    shift
    python3 "$SCRIPT_DIR/score_leads.py" --data-dir "$DATA_DIR" --source survey "$@"
    ;;
  tiktok)
    shift
    python3 "$SCRIPT_DIR/score_leads.py" --data-dir "$DATA_DIR" --source tiktok "$@"
    ;;
  fresh|untouched)
    shift 2>/dev/null || true
    python3 "$SCRIPT_DIR/score_leads.py" --data-dir "$DATA_DIR" --no-contacted "$@"
    ;;
  help|--help|-h)
    python3 "$SCRIPT_DIR/score_leads.py" --help
    ;;
  *)
    python3 "$SCRIPT_DIR/score_leads.py" --data-dir "$DATA_DIR" "$@"
    ;;
esac
