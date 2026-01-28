#!/bin/bash
# memory-maintenance.sh - Archive old daily memory files
# Usage: ./memory-maintenance.sh [days]
# Default: archive files older than 30 days

MEMORY_DIR="/home/ubuntu/clawd/memory"
ARCHIVE_DIR="/home/ubuntu/clawd/memory/archive"
DAYS="${1:-30}"

mkdir -p "$ARCHIVE_DIR"

echo "🧹 Memory Maintenance"
echo "Looking for daily files older than $DAYS days..."
echo ""

# Find and list files to archive (YYYY-MM-DD.md pattern)
count=0
for file in "$MEMORY_DIR"/????-??-??.md; do
    [ -f "$file" ] || continue
    
    filename=$(basename "$file")
    # Extract date from filename
    filedate="${filename%.md}"
    
    # Check if file is older than threshold
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        file_epoch=$(date -j -f "%Y-%m-%d" "$filedate" "+%s" 2>/dev/null)
        threshold_epoch=$(date -j -v-${DAYS}d "+%s")
    else
        # Linux
        file_epoch=$(date -d "$filedate" "+%s" 2>/dev/null)
        threshold_epoch=$(date -d "$DAYS days ago" "+%s")
    fi
    
    if [ -n "$file_epoch" ] && [ "$file_epoch" -lt "$threshold_epoch" ]; then
        echo "  📦 Archiving: $filename"
        mv "$file" "$ARCHIVE_DIR/"
        ((count++))
    fi
done

echo ""
if [ $count -eq 0 ]; then
    echo "✅ No files to archive (all within $DAYS days)"
else
    echo "✅ Archived $count file(s) to memory/archive/"
fi

# Show what's in archive
archive_count=$(ls -1 "$ARCHIVE_DIR"/*.md 2>/dev/null | wc -l)
echo "📁 Archive now contains $archive_count file(s)"
