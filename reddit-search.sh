#!/bin/bash
# Simple Reddit search/browse via JSON API
# Usage: reddit-search.sh <command> [args]
#   search <query> [limit]     - Search all of Reddit
#   sub <subreddit> [sort] [limit] - Browse subreddit (hot/new/top)
#   comments <post_id>         - Get comments for a post

USER_AGENT="Mozilla/5.0 (compatible; AtlasBot/1.0)"

case "$1" in
  search)
    QUERY="${2:?Usage: reddit-search.sh search <query> [limit]}"
    LIMIT="${3:-10}"
    curl -sA "$USER_AGENT" "https://www.reddit.com/search.json?q=$(echo "$QUERY" | jq -sRr @uri)&limit=$LIMIT" | \
      jq -r '.data.children[] | "[\(.data.subreddit)] \(.data.title)\n  Score: \(.data.score) | Comments: \(.data.num_comments)\n  URL: https://reddit.com\(.data.permalink)\n"'
    ;;
  sub)
    SUBREDDIT="${2:?Usage: reddit-search.sh sub <subreddit> [sort] [limit]}"
    SORT="${3:-hot}"
    LIMIT="${4:-10}"
    curl -sA "$USER_AGENT" "https://www.reddit.com/r/$SUBREDDIT/$SORT.json?limit=$LIMIT" | \
      jq -r '.data.children[] | "[\(.data.score)] \(.data.title)\n  Comments: \(.data.num_comments) | \(.data.created_utc | strftime("%Y-%m-%d"))\n  URL: https://reddit.com\(.data.permalink)\n"'
    ;;
  comments)
    POST_ID="${2:?Usage: reddit-search.sh comments <post_id>}"
    curl -sA "$USER_AGENT" "https://www.reddit.com/comments/$POST_ID.json" | \
      jq -r '.[1].data.children[:10][] | select(.data.body) | "[\(.data.score)] \(.data.author):\n  \(.data.body | split("\n")[0][:200])\n"'
    ;;
  *)
    echo "Reddit CLI - Search and browse Reddit"
    echo ""
    echo "Usage: reddit-search.sh <command> [args]"
    echo "  search <query> [limit]          Search all of Reddit"
    echo "  sub <subreddit> [sort] [limit]  Browse subreddit (hot/new/top)"
    echo "  comments <post_id>              Get top comments for a post"
    echo ""
    echo "Examples:"
    echo "  reddit-search.sh search 'annuity advice' 5"
    echo "  reddit-search.sh sub entrepreneur hot 10"
    echo "  reddit-search.sh sub financialindependence top 5"
    ;;
esac
