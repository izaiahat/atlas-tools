# Lead Scoring & Prioritization Engine 🎯

Scores and ranks all GT Capital GHL leads by annuity-sale potential. Reads 14+ source files, normalizes different formats, deduplicates by phone number, and outputs a prioritized call list.

## Quick Start

```bash
# Top 25 leads to call today
./score-leads.sh

# Only hot leads (score 75+)
./score-leads.sh hot

# Pipeline summary stats
./score-leads.sh summary

# Export today's call list to CSV
./score-leads.sh export

# Only untouched leads
./score-leads.sh fresh
```

## Scoring Model

Each lead gets a 0-100 score based on:

| Factor | Weight | What It Measures |
|--------|--------|------------------|
| **Age** | 35% | Proximity to annuity sweet spot (55-70) |
| **Contact Status** | 30% | Never contacted > No answer > No sale |
| **Source Quality** | 20% | Diamond > Vet > MP > Survey > Aged |
| **Data Completeness** | 15% | Phone, email, name, state, age present |

### Score Tiers
- 🔥 **Hot (75+)** — Call first
- ✅ **Good (60-74)** — Solid prospects
- ⚡ **Worth trying (45-59)** — May need extra effort
- ⬜ **Low priority (<45)** — Deprioritize

## Advanced Usage

```bash
# Filter by source
python3 score_leads.py --source vet --top 20

# Filter by state
python3 score_leads.py --state WI

# Age range filter
python3 score_leads.py --min-age 55 --max-age 70

# Only never-contacted leads, score 70+
python3 score_leads.py --no-contacted --min-score 70

# Export as JSON (for piping to other tools)
python3 score_leads.py --json | jq '.[0:5]'

# Custom data directory
python3 score_leads.py --data-dir /path/to/leads
```

## Supported Lead Sources

Automatically parses these GHL export formats:
- `survey_leads.json` — Survey-sourced leads
- `vet_leads.json` / `vet_leads_master.json` — Veteran leads
- `tiktok_leads.json` — TikTok ad leads
- `mp_leads.json` — Mortgage protection leads
- `diamond1.json` / `diamond2.json` — Diamond referrals
- `paid_truckers.json` / `jacks_truckers.json` — Trucker niche
- `zay_aged.json` / `unsold_aged_truckers.json` — Aged leads
- Plus any new JSON files with standard column headers

## Tests

```bash
python3 test_scoring.py
```

## Requirements

- Python 3.8+ (no external dependencies — stdlib only)
- GHL lead data at `~/clawd/data/ghl-import/raw/` (or specify with `--data-dir`)
