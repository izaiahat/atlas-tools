#!/bin/bash
# Atlas Task Board - Text Display
# Usage: ./taskboard.sh [add|move|list|json]

TASKS_FILE="${HOME}/clawd/data/tasks.json"

list_tasks() {
    echo "🏛️ ATLAS TASK BOARD"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
    echo "📋 QUEUE"
    jq -r '.columns.queue[] | "  • [\(.priority)] \(.title) (\(.tag))"' "$TASKS_FILE" 2>/dev/null || echo "  (empty)"
    echo ""
    
    echo "⚡ IN PROGRESS"
    jq -r '.columns.progress[] | "  • [\(.priority)] \(.title) (\(.tag))"' "$TASKS_FILE" 2>/dev/null || echo "  (empty)"
    echo ""
    
    echo "👁️ NEEDS REVIEW"
    jq -r '.columns.review[] | "  • [\(.priority)] \(.title) (\(.tag))"' "$TASKS_FILE" 2>/dev/null || echo "  (empty)"
    echo ""
    
    echo "✅ DONE"
    jq -r '.columns.done[] | "  • \(.title) (\(.tag))"' "$TASKS_FILE" 2>/dev/null | head -5 || echo "  (empty)"
    echo ""
    
    # Stats
    QUEUE=$(jq '.columns.queue | length' "$TASKS_FILE")
    PROGRESS=$(jq '.columns.progress | length' "$TASKS_FILE")
    REVIEW=$(jq '.columns.review | length' "$TASKS_FILE")
    DONE=$(jq '.columns.done | length' "$TASKS_FILE")
    TOTAL=$((QUEUE + PROGRESS + REVIEW + DONE))
    
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "📊 Total: $TOTAL | Queue: $QUEUE | Progress: $PROGRESS | Review: $REVIEW | Done: $DONE"
}

case "${1:-list}" in
    list)
        list_tasks
        ;;
    json)
        cat "$TASKS_FILE" | jq .
        ;;
    *)
        echo "Usage: $0 [list|json]"
        ;;
esac
