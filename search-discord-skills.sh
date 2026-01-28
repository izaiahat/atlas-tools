#!/bin/bash
# Search Clawdbot Discord for skill-related discussions
# Usage: ./search-discord-skills.sh

echo "=== Skill Discussions ==="
/home/ubuntu/clawd/scripts/search-clawdbot-discord.sh "skill" 10

echo ""
echo "=== New Skills ==="
/home/ubuntu/clawd/scripts/search-clawdbot-discord.sh "new skill" 5

echo ""
echo "=== Recommended Skills ==="
/home/ubuntu/clawd/scripts/search-clawdbot-discord.sh "recommend skill" 5

echo ""
echo "=== Popular Skills ==="
/home/ubuntu/clawd/scripts/search-clawdbot-discord.sh "love skill OR best skill OR useful skill" 5
