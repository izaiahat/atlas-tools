#!/usr/bin/env python3
"""
Lead Scoring & Prioritization Engine for GT Capital
====================================================
Reads all GHL lead source files, normalizes different formats,
scores each lead based on annuity-relevant factors, and outputs
a prioritized call list.

Scoring factors:
- Age (sweet spot 55-70 for annuities)
- Lead source quality (some sources convert better)
- Contact status (never contacted > no answer > no sale)
- Data completeness (more info = easier to close)
- State (some states have better annuity regulations)

Usage:
    python3 score_leads.py                      # Score all leads, show top 25
    python3 score_leads.py --top 50             # Show top 50
    python3 score_leads.py --source survey      # Filter by source
    python3 score_leads.py --state WI           # Filter by state
    python3 score_leads.py --min-score 70       # Only show score >= 70
    python3 score_leads.py --export calls.csv   # Export to CSV
    python3 score_leads.py --summary            # Show pipeline summary stats
    python3 score_leads.py --json               # Output as JSON
"""

import json
import os
import sys
import csv
import re
import argparse
from datetime import datetime, date
from pathlib import Path
from collections import Counter

# Default path to GHL lead data
DEFAULT_DATA_DIR = os.path.expanduser("~/clawd/data/ghl-import/raw")

# --- Lead Source Parsers ---
# Each parser takes raw JSON values and returns normalized lead dicts

def parse_age_from_dob(dob_str):
    """Try to parse age from various DOB formats."""
    if not dob_str or not isinstance(dob_str, str):
        return None
    
    dob_str = dob_str.strip()
    
    # Try numeric age first
    try:
        age = float(dob_str)
        if 18 <= age <= 120:
            return int(age)
    except (ValueError, TypeError):
        pass
    
    # Various date formats
    formats = [
        "%m/%d/%Y", "%m-%d-%Y", "%Y-%m-%d",
        "%m/%d/%y", "%m-%d-%y",
        "%B %d %Y", "%B %d, %Y",
        "%b %d %Y", "%b %d, %Y",
        "%m %d %Y",
    ]
    
    for fmt in formats:
        try:
            dob = datetime.strptime(dob_str, fmt)
            today = date.today()
            age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            if 18 <= age <= 120:
                return age
        except (ValueError, TypeError):
            continue
    
    # Try extracting year from messy formats like "1112195" or partial dates
    year_match = re.search(r'(19[2-9]\d|20[0-2]\d)', dob_str)
    if year_match:
        year = int(year_match.group(1))
        age = date.today().year - year
        if 18 <= age <= 120:
            return age
    
    return None


def clean_phone(phone_str):
    """Normalize phone number."""
    if not phone_str or not isinstance(phone_str, str):
        return None
    digits = re.sub(r'\D', '', phone_str)
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    return phone_str.strip() if phone_str.strip() else None


def clean_name(name_str):
    """Clean and title-case a name."""
    if not name_str or not isinstance(name_str, str):
        return None
    name = name_str.strip()
    if not name:
        return None
    return name.title()


def parse_result(notes_str, result_str=None):
    """Parse contact result from notes/result fields."""
    text = f"{result_str or ''} {notes_str or ''}".lower().strip()
    if not text:
        return "not_contacted"
    
    if any(kw in text for kw in ["no sale", "not interested", "declined", "refused", "dnd", "do not call"]):
        return "no_sale"
    if any(kw in text for kw in ["wrong number", "disconnected", "line disconnected", "invalid"]):
        return "bad_number"
    if any(kw in text for kw in ["sold", "sale", "closed", "client"]):
        return "sold"
    if any(kw in text for kw in ["appointment", "appt", "scheduled", "callback", "call back"]):
        return "appointment"
    if any(kw in text for kw in ["no answer", "voicemail", "vm", "auto voicemail", "left message"]):
        return "no_answer"
    if any(kw in text for kw in ["called", "spoke", "contacted"]):
        return "contacted"
    return "not_contacted"


def parse_survey_leads(values):
    """Parse survey_leads.json format."""
    # Headers: First Name, Last Name, Phone, Email, Address, City, State, Zip, Gender, Age, DOB, ...
    leads = []
    if len(values) < 2:
        return leads
    headers = values[0]
    for row in values[1:]:
        if len(row) < 7:
            continue
        lead = {
            "name": clean_name(f"{row[0]} {row[1]}"),
            "phone": clean_phone(row[2] if len(row) > 2 else None),
            "email": row[3].strip() if len(row) > 3 and row[3] else None,
            "state": row[6].strip().upper() if len(row) > 6 and row[6] else None,
            "age": None,
            "source": "survey",
            "result": "not_contacted",
            "notes": None,
        }
        # Try Age field first, then DOB
        if len(row) > 9 and row[9]:
            lead["age"] = parse_age_from_dob(row[9])
        if lead["age"] is None and len(row) > 10 and row[10]:
            lead["age"] = parse_age_from_dob(row[10])
        leads.append(lead)
    return leads


def parse_fullname_leads(values, source, has_result=False, result_idx=None, notes_idx=None, dob_idx=None, age_idx=None):
    """Generic parser for leads with Full Name, Phone, Email, ..., DOB, State format."""
    leads = []
    if len(values) < 2:
        return leads
    headers = [h.lower().strip() if isinstance(h, str) else "" for h in values[0]]
    
    # Auto-detect column indices
    name_i = next((i for i, h in enumerate(headers) if 'name' in h and 'ad' not in h and 'campaign' not in h), 0)
    phone_i = next((i for i, h in enumerate(headers) if 'phone' in h), 1)
    email_i = next((i for i, h in enumerate(headers) if 'email' in h), 2)
    state_i = next((i for i, h in enumerate(headers) if h == 'state'), None)
    dob_i = dob_idx or next((i for i, h in enumerate(headers) if 'dob' in h or 'birth' in h or 'date of birth' in h), None)
    age_i = age_idx or next((i for i, h in enumerate(headers) if h == 'age'), None)
    result_i = result_idx or next((i for i, h in enumerate(headers) if h == 'result'), None)
    notes_i = notes_idx or next((i for i, h in enumerate(headers) if 'notes' in h), None)
    
    for row in values[1:]:
        if len(row) < 3:
            continue
        
        def safe_get(idx):
            if idx is not None and idx < len(row):
                val = row[idx]
                return val.strip() if isinstance(val, str) else str(val) if val else None
            return None
        
        lead = {
            "name": clean_name(safe_get(name_i)),
            "phone": clean_phone(safe_get(phone_i)),
            "email": safe_get(email_i),
            "state": (safe_get(state_i) or "").upper()[:2] if safe_get(state_i) else None,
            "age": None,
            "source": source,
            "result": parse_result(safe_get(notes_i), safe_get(result_i)),
            "notes": safe_get(notes_i),
        }
        
        # Parse age
        if age_i is not None:
            lead["age"] = parse_age_from_dob(safe_get(age_i))
        if lead["age"] is None and dob_i is not None:
            lead["age"] = parse_age_from_dob(safe_get(dob_i))
        
        if lead["name"] or lead["phone"]:
            leads.append(lead)
    return leads


def parse_new_lead_type(values, source="new_lead_type"):
    """Parse new_lead_type.json - different structure (no header row)."""
    leads = []
    for row in values:
        if len(row) < 8:
            continue
        # Format: timestamp, coverage_type, amount, who_for, ?, age, state, name, email, country, phone, notes
        lead = {
            "name": clean_name(row[7] if len(row) > 7 else None),
            "phone": clean_phone(row[10] if len(row) > 10 else None),
            "email": row[8].strip() if len(row) > 8 and row[8] else None,
            "state": row[6].strip().upper() if len(row) > 6 and row[6] else None,
            "age": parse_age_from_dob(row[5] if len(row) > 5 else None),
            "source": source,
            "result": parse_result(row[11] if len(row) > 11 else None),
            "notes": row[11] if len(row) > 11 else None,
        }
        if lead["name"] or lead["phone"]:
            leads.append(lead)
    return leads


# --- Scoring Engine ---

# Source quality rankings (higher = better converting source)
SOURCE_QUALITY = {
    "survey": 40,        # Cold, mass-sourced
    "tiktok": 55,        # Social media, moderate intent
    "mp": 60,            # Mortgage protection - existing financial awareness
    "vet": 65,           # Veterans - often have benefits/pensions
    "vet_master": 65,
    "jacks_vets": 65,
    "paid_truckers": 50, # Niche, specific demographic
    "jacks_truckers": 50,
    "unsold_aged": 45,   # Previously unsold - harder
    "aged": 45,          # Aged leads
    "diamond": 70,       # High quality referrals
    "new_lead_type": 60,
    "unknown": 40,
}

# Contact status scores (higher = more worth calling)
RESULT_SCORES = {
    "not_contacted": 100,  # Never called - highest priority
    "no_answer": 70,       # Tried but didn't connect
    "contacted": 40,       # Spoke but no outcome logged
    "appointment": 80,     # Has appointment - follow up!
    "no_sale": 10,         # Declined - low priority
    "bad_number": 0,       # Can't reach
    "sold": 0,             # Already closed
}


def score_lead(lead):
    """Score a single lead (0-100). Higher = call first."""
    score = 0
    breakdown = {}
    
    # 1. Age score (35% weight) — Annuity sweet spot is 55-70
    age = lead.get("age")
    if age is not None:
        if 55 <= age <= 70:
            age_score = 100  # Perfect annuity age
        elif 50 <= age < 55:
            age_score = 75   # Getting close
        elif 70 < age <= 80:
            age_score = 70   # Still viable but trickier
        elif 45 <= age < 50:
            age_score = 50   # Younger but possible
        elif 80 < age <= 90:
            age_score = 40   # May have limited options
        elif 40 <= age < 45:
            age_score = 30   # Too young for most annuities
        else:
            age_score = 10   # Outside typical range
        breakdown["age"] = age_score
    else:
        age_score = 50  # Unknown age - middle ground
        breakdown["age"] = "50 (unknown)"
    
    score += age_score * 0.35
    
    # 2. Source quality (20% weight)
    source = lead.get("source", "unknown")
    source_score = SOURCE_QUALITY.get(source, 40)
    breakdown["source"] = source_score
    score += source_score * 0.20
    
    # 3. Contact status (30% weight) — Prioritize untouched leads
    result = lead.get("result", "not_contacted")
    result_score = RESULT_SCORES.get(result, 50)
    breakdown["contact_status"] = result_score
    score += result_score * 0.30
    
    # 4. Data completeness (15% weight)
    completeness = 0
    if lead.get("phone"):
        completeness += 40
    if lead.get("email"):
        completeness += 20
    if lead.get("name"):
        completeness += 20
    if lead.get("state"):
        completeness += 10
    if lead.get("age") is not None:
        completeness += 10
    breakdown["completeness"] = completeness
    score += completeness * 0.15
    
    lead["score"] = round(score, 1)
    lead["score_breakdown"] = breakdown
    return lead


# --- File Loading ---

def load_all_leads(data_dir):
    """Load and normalize all lead files."""
    all_leads = []
    data_path = Path(data_dir)
    
    if not data_path.exists():
        print(f"Error: Data directory not found: {data_dir}", file=sys.stderr)
        sys.exit(1)
    
    # Skip commission files - those are sales records, not leads
    skip_files = {"commission24.json", "commission25.json", "commission26.json"}
    
    file_parsers = {
        "survey_leads.json": ("survey", "survey"),
        "tiktok_leads.json": ("tiktok", "fullname"),
        "vet_leads.json": ("vet", "fullname"),
        "vet_leads_master.json": ("vet_master", "fullname"),
        "mp_leads.json": ("mp", "fullname"),
        "paid_truckers.json": ("paid_truckers", "fullname"),
        "jacks_truckers.json": ("jacks_truckers", "fullname"),
        "jacks_vets.json": ("jacks_vets", "fullname"),
        "unsold_aged_truckers.json": ("unsold_aged", "fullname"),
        "zay_aged.json": ("aged", "fullname"),
        "diamond1.json": ("diamond", "fullname"),
        "diamond2.json": ("diamond", "fullname"),
        "untitled.json": ("unknown", "fullname"),
        "new_lead_type.json": ("new_lead_type", "new_lead_type"),
    }
    
    for filename in sorted(data_path.glob("*.json")):
        if filename.name in skip_files:
            continue
        
        try:
            with open(filename) as f:
                data = json.load(f)
            
            values = data.get("values", data) if isinstance(data, dict) else data
            if not isinstance(values, list) or len(values) < 2:
                continue
            
            source_info = file_parsers.get(filename.name)
            if source_info is None:
                source_name = filename.stem.replace("_", " ").replace("-", " ")
                source_info = (filename.stem, "fullname")
            
            source_name, parser_type = source_info
            
            if parser_type == "survey":
                leads = parse_survey_leads(values)
            elif parser_type == "new_lead_type":
                leads = parse_new_lead_type(values, source_name)
            else:
                leads = parse_fullname_leads(values, source_name)
            
            all_leads.extend(leads)
        except (json.JSONDecodeError, Exception) as e:
            print(f"Warning: Could not parse {filename.name}: {e}", file=sys.stderr)
    
    return all_leads


def deduplicate_leads(leads):
    """Remove duplicates based on phone number."""
    seen_phones = {}
    unique = []
    no_phone = []
    
    for lead in leads:
        phone = lead.get("phone")
        if not phone:
            no_phone.append(lead)
            continue
        
        # Normalize for comparison
        digits = re.sub(r'\D', '', phone)
        if digits in seen_phones:
            # Keep the one with better data/higher source quality
            existing = seen_phones[digits]
            existing_sq = SOURCE_QUALITY.get(existing.get("source", "unknown"), 40)
            new_sq = SOURCE_QUALITY.get(lead.get("source", "unknown"), 40)
            if new_sq > existing_sq:
                seen_phones[digits] = lead
        else:
            seen_phones[digits] = lead
    
    unique = list(seen_phones.values()) + no_phone
    return unique


# --- Output Formatters ---

def print_call_list(leads, top_n=25):
    """Print a formatted call list."""
    print(f"\n{'='*80}")
    print(f"  🎯 GT CAPITAL — PRIORITIZED CALL LIST")
    print(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"  Showing top {min(top_n, len(leads))} of {len(leads)} scored leads")
    print(f"{'='*80}\n")
    
    for i, lead in enumerate(leads[:top_n], 1):
        score = lead.get("score", 0)
        
        # Score indicator
        if score >= 75:
            indicator = "🔥"
        elif score >= 60:
            indicator = "✅"
        elif score >= 45:
            indicator = "⚡"
        else:
            indicator = "⬜"
        
        name = lead.get("name") or "Unknown"
        phone = lead.get("phone") or "No phone"
        age = lead.get("age")
        age_str = f"Age {age}" if age else "Age ?"
        state = lead.get("state") or "??"
        source = lead.get("source", "unknown")
        result = lead.get("result", "not_contacted")
        
        print(f"  {indicator} #{i:>3} | Score: {score:>5.1f} | {name:<25} | {phone:<16} | {age_str:<7} | {state:<2} | {source:<15} | {result}")
    
    print(f"\n{'─'*80}")
    print(f"  Legend: 🔥 Hot (75+) | ✅ Good (60+) | ⚡ Worth trying (45+) | ⬜ Low priority")
    print(f"{'─'*80}\n")


def print_summary(leads):
    """Print pipeline summary statistics."""
    print(f"\n{'='*80}")
    print(f"  📊 GT CAPITAL — LEAD PIPELINE SUMMARY")
    print(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*80}\n")
    
    total = len(leads)
    print(f"  Total leads: {total}")
    print()
    
    # Score distribution
    hot = sum(1 for l in leads if l.get("score", 0) >= 75)
    good = sum(1 for l in leads if 60 <= l.get("score", 0) < 75)
    ok = sum(1 for l in leads if 45 <= l.get("score", 0) < 60)
    low = sum(1 for l in leads if l.get("score", 0) < 45)
    
    print(f"  Score Distribution:")
    print(f"    🔥 Hot (75+):          {hot:>5} ({hot/total*100:.1f}%)")
    print(f"    ✅ Good (60-74):        {good:>5} ({good/total*100:.1f}%)")
    print(f"    ⚡ Worth trying (45-59): {ok:>5} ({ok/total*100:.1f}%)")
    print(f"    ⬜ Low priority (<45):   {low:>5} ({low/total*100:.1f}%)")
    print()
    
    # By source
    source_counts = Counter(l.get("source", "unknown") for l in leads)
    source_avg_scores = {}
    for source in source_counts:
        scores = [l["score"] for l in leads if l.get("source") == source]
        source_avg_scores[source] = sum(scores) / len(scores) if scores else 0
    
    print(f"  By Source (sorted by avg score):")
    for source, avg in sorted(source_avg_scores.items(), key=lambda x: -x[1]):
        count = source_counts[source]
        hot_count = sum(1 for l in leads if l.get("source") == source and l.get("score", 0) >= 75)
        print(f"    {source:<20} {count:>5} leads | avg score: {avg:>5.1f} | hot: {hot_count}")
    print()
    
    # By contact status
    status_counts = Counter(l.get("result", "not_contacted") for l in leads)
    print(f"  By Contact Status:")
    for status, count in sorted(status_counts.items(), key=lambda x: -x[1]):
        pct = count / total * 100
        print(f"    {status:<20} {count:>5} ({pct:.1f}%)")
    print()
    
    # Age distribution
    ages = [l["age"] for l in leads if l.get("age") is not None]
    if ages:
        sweet_spot = sum(1 for a in ages if 55 <= a <= 70)
        print(f"  Age Distribution (of {len(ages)} with known age):")
        print(f"    Under 45:    {sum(1 for a in ages if a < 45):>5}")
        print(f"    45-54:       {sum(1 for a in ages if 45 <= a < 55):>5}")
        print(f"    55-70 (🎯):  {sweet_spot:>5} — ANNUITY SWEET SPOT")
        print(f"    71-80:       {sum(1 for a in ages if 71 <= a <= 80):>5}")
        print(f"    80+:         {sum(1 for a in ages if a > 80):>5}")
        print(f"    Unknown age: {total - len(ages):>5}")
    print()
    
    # By state (top 10)
    state_counts = Counter(l.get("state") for l in leads if l.get("state"))
    print(f"  Top 10 States:")
    for state, count in state_counts.most_common(10):
        print(f"    {state:<5} {count:>5} leads")
    
    print(f"\n{'='*80}\n")


def export_csv(leads, filepath):
    """Export scored leads to CSV."""
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Rank", "Score", "Name", "Phone", "Email", "Age", "State", "Source", "Status", "Notes"])
        for i, lead in enumerate(leads, 1):
            writer.writerow([
                i,
                lead.get("score", 0),
                lead.get("name", ""),
                lead.get("phone", ""),
                lead.get("email", ""),
                lead.get("age", ""),
                lead.get("state", ""),
                lead.get("source", ""),
                lead.get("result", ""),
                lead.get("notes", ""),
            ])
    print(f"Exported {len(leads)} leads to {filepath}")


def export_json(leads):
    """Export as JSON to stdout."""
    output = []
    for i, lead in enumerate(leads, 1):
        output.append({
            "rank": i,
            "score": lead.get("score", 0),
            "name": lead.get("name"),
            "phone": lead.get("phone"),
            "email": lead.get("email"),
            "age": lead.get("age"),
            "state": lead.get("state"),
            "source": lead.get("source"),
            "result": lead.get("result"),
            "notes": lead.get("notes"),
            "score_breakdown": lead.get("score_breakdown", {}),
        })
    print(json.dumps(output, indent=2))


# --- Main ---

def main():
    parser = argparse.ArgumentParser(
        description="GT Capital Lead Scoring & Prioritization Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 score_leads.py                     # Top 25 leads to call
  python3 score_leads.py --top 50            # Top 50
  python3 score_leads.py --source vet        # Only veteran leads
  python3 score_leads.py --state WI --top 10 # Wisconsin leads
  python3 score_leads.py --min-score 70      # Only hot leads
  python3 score_leads.py --summary           # Pipeline stats
  python3 score_leads.py --export today.csv  # Export to CSV
  python3 score_leads.py --no-contacted      # Exclude already contacted
        """
    )
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR, help="Path to GHL lead data directory")
    parser.add_argument("--top", type=int, default=25, help="Number of top leads to show (default: 25)")
    parser.add_argument("--source", help="Filter by lead source (e.g., survey, vet, tiktok, mp)")
    parser.add_argument("--state", help="Filter by state (e.g., WI, GA, IN)")
    parser.add_argument("--min-score", type=float, default=0, help="Minimum score threshold")
    parser.add_argument("--min-age", type=int, help="Minimum age filter")
    parser.add_argument("--max-age", type=int, help="Maximum age filter")
    parser.add_argument("--no-contacted", action="store_true", help="Exclude already contacted leads")
    parser.add_argument("--no-sold", action="store_true", default=True, help="Exclude sold leads (default: true)")
    parser.add_argument("--include-sold", action="store_true", help="Include sold leads")
    parser.add_argument("--no-bad", action="store_true", default=True, help="Exclude bad numbers (default: true)")
    parser.add_argument("--summary", action="store_true", help="Show pipeline summary statistics")
    parser.add_argument("--export", help="Export to CSV file")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--no-dedup", action="store_true", help="Skip deduplication")
    
    args = parser.parse_args()
    
    # Load all leads
    all_leads = load_all_leads(args.data_dir)
    
    if not all_leads:
        print("No leads found.", file=sys.stderr)
        sys.exit(1)
    
    # Deduplicate
    if not args.no_dedup:
        before = len(all_leads)
        all_leads = deduplicate_leads(all_leads)
        dupes = before - len(all_leads)
        if dupes > 0:
            print(f"  Removed {dupes} duplicate leads (by phone number)", file=sys.stderr)
    
    # Score all leads
    scored = [score_lead(lead) for lead in all_leads]
    
    # Apply filters
    filtered = scored
    
    if args.source:
        filtered = [l for l in filtered if args.source.lower() in l.get("source", "").lower()]
    
    if args.state:
        filtered = [l for l in filtered if l.get("state", "").upper() == args.state.upper()]
    
    if args.min_age:
        filtered = [l for l in filtered if l.get("age") is not None and l["age"] >= args.min_age]
    
    if args.max_age:
        filtered = [l for l in filtered if l.get("age") is not None and l["age"] <= args.max_age]
    
    if args.no_contacted:
        filtered = [l for l in filtered if l.get("result") == "not_contacted"]
    
    if args.no_sold and not args.include_sold:
        filtered = [l for l in filtered if l.get("result") != "sold"]
    
    if args.no_bad:
        filtered = [l for l in filtered if l.get("result") != "bad_number"]
    
    if args.min_score > 0:
        filtered = [l for l in filtered if l.get("score", 0) >= args.min_score]
    
    # Sort by score (descending)
    filtered.sort(key=lambda x: x.get("score", 0), reverse=True)
    
    # Output
    if args.summary:
        print_summary(filtered)
    elif args.export:
        export_csv(filtered, args.export)
    elif args.json:
        export_json(filtered)
    else:
        print_call_list(filtered, args.top)


if __name__ == "__main__":
    main()
