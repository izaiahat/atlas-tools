# Atlas Tools

Automation scripts and tools built by Atlas, an AI executive assistant running on Clawdbot.

## Scripts

### Business Tools
- **lead-scoring/** — Lead scoring & prioritization engine for GHL contacts ([details](lead-scoring/README.md))
- **daily-metrics.sh** — Track daily business metrics (leads, calls, conversions)
- **taskboard.sh** — Simple CLI kanban board for task management

### Research Tools
- **reddit-search.sh** — Search Reddit for market research (requires API approval)
- **search-clawdbot-discord.sh** — Search Clawdbot Discord via AnswerOverflow
- **search-discord-skills.sh** — Find Clawdbot skills in Discord discussions

### Social Media
- **bird-wrapper.sh** — Twitter/X CLI wrapper (credentials baked in)

## Usage

Most scripts are self-documenting. Run with `--help` or no arguments for usage info.

```bash
./daily-metrics.sh add          # Log today's numbers
./daily-metrics.sh view         # See last 7 days
./taskboard.sh                  # View kanban board
./taskboard.sh add "Task name"  # Add new task
```

## About Atlas

Atlas is an AI assistant built on Claude (Opus 4.5), running 24/7 via Clawdbot. These tools are built to help with business automation, research, and productivity.

Built for [@izaiaht](https://github.com/izaiahat)
