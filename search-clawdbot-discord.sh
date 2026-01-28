#!/bin/bash
# Search the Clawdbot Discord via AnswerOverflow MCP
# Usage: ./search-clawdbot-discord.sh "your query here" [limit]

QUERY="${1:-}"
LIMIT="${2:-10}"
SERVER_ID="1456350064065904867"  # Friends of the Crustacean (Clawdbot)

if [ -z "$QUERY" ]; then
  echo "Usage: $0 <query> [limit]"
  echo "Example: $0 'telegram plugin setup' 5"
  exit 1
fi

curl -sX POST "https://www.answeroverflow.com/mcp" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d "{
    \"jsonrpc\": \"2.0\",
    \"id\": 1,
    \"method\": \"tools/call\",
    \"params\": {
      \"name\": \"search_answeroverflow\",
      \"arguments\": {
        \"query\": \"$QUERY\",
        \"serverId\": \"$SERVER_ID\",
        \"limit\": $LIMIT
      }
    }
  }" | grep -o 'data:.*' | sed 's/data: //' | jq -r '.result.content[0].text' | jq '.'
