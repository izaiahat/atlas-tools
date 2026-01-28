#!/bin/bash
# Bird (Twitter/X) wrapper with credentials from environment
# Set BIRD_AUTH_TOKEN and BIRD_CT0 environment variables, or 
# store credentials in ~/.secrets/bird-auth and ~/.secrets/bird-ct0

AUTH="${BIRD_AUTH_TOKEN:-$(cat ~/.secrets/bird-auth 2>/dev/null)}"
CT0="${BIRD_CT0:-$(cat ~/.secrets/bird-ct0 2>/dev/null)}"

if [ -z "$AUTH" ] || [ -z "$CT0" ]; then
    echo "Error: Bird credentials not found."
    echo "Set BIRD_AUTH_TOKEN and BIRD_CT0, or create ~/.secrets/bird-auth and ~/.secrets/bird-ct0"
    exit 1
fi

bird "$@" --auth-token "$AUTH" --ct0 "$CT0"
