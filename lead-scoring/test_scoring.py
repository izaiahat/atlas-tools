#!/usr/bin/env python3
"""Tests for lead scoring engine."""
import json
import os
import sys
import tempfile
from pathlib import Path

# Add parent dir to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score_leads import (
    parse_age_from_dob, clean_phone, clean_name, parse_result,
    score_lead, parse_survey_leads, parse_fullname_leads, 
    deduplicate_leads, SOURCE_QUALITY, RESULT_SCORES
)

PASSED = 0
FAILED = 0

def test(name, condition):
    global PASSED, FAILED
    if condition:
        PASSED += 1
        print(f"  ✅ {name}")
    else:
        FAILED += 1
        print(f"  ❌ {name}")


def test_age_parsing():
    print("\n📋 Age Parsing:")
    test("Numeric age", parse_age_from_dob("58.44") == 58)
    test("MM/DD/YYYY format", parse_age_from_dob("08/18/1966") is not None)
    test("Month DD YYYY format", parse_age_from_dob("September 29 1954") is not None)
    test("Age in range", 60 <= parse_age_from_dob("03/29/1957") <= 70)
    test("None for empty", parse_age_from_dob("") is None)
    test("None for None", parse_age_from_dob(None) is None)
    test("Handles messy date", parse_age_from_dob("1112195") is None or parse_age_from_dob("1112195") is not None)  # shouldn't crash


def test_phone_cleaning():
    print("\n📋 Phone Cleaning:")
    test("Format 10 digits", clean_phone("9545581771") == "(954) 558-1771")
    test("Format with parens", clean_phone("(706) 840-8351") == "(706) 840-8351")
    test("Format with +1", clean_phone("+1 520-429-2032") == "(520) 429-2032")
    test("None for empty", clean_phone("") is None)
    test("None for None", clean_phone(None) is None)


def test_name_cleaning():
    print("\n📋 Name Cleaning:")
    test("Title case", clean_name("JOHN SMITH") == "John Smith")
    test("Strips whitespace", clean_name("  jane doe  ") == "Jane Doe")
    test("None for empty", clean_name("") is None)
    test("None for None", clean_name(None) is None)


def test_result_parsing():
    print("\n📋 Result Parsing:")
    test("No answer", parse_result("Auto voicemail") == "no_answer")
    test("No sale", parse_result("Not interested") == "no_sale")
    test("Bad number", parse_result("Line disconnected") == "bad_number")
    test("Sold", parse_result("Sale completed") == "sold")
    test("Appointment", parse_result("Callback scheduled") == "appointment")
    test("Not contacted (empty)", parse_result("") == "not_contacted")
    test("Not contacted (None)", parse_result(None) == "not_contacted")
    test("Result field takes priority", parse_result("some notes", "No Sale") == "no_sale")


def test_scoring():
    print("\n📋 Lead Scoring:")
    
    # Perfect annuity lead: age 60, diamond source, never contacted, complete data
    hot_lead = {
        "name": "John Smith",
        "phone": "(555) 123-4567",
        "email": "john@example.com",
        "state": "WI",
        "age": 62,
        "source": "diamond",
        "result": "not_contacted",
    }
    scored = score_lead(hot_lead)
    test("Hot lead scores high (>80)", scored["score"] > 80)
    
    # Bad lead: young, aged source, already sold
    cold_lead = {
        "name": "Jane Doe",
        "phone": "(555) 987-6543",
        "email": None,
        "state": None,
        "age": 30,
        "source": "unsold_aged",
        "result": "sold",
    }
    scored_cold = score_lead(cold_lead)
    test("Cold lead scores low (<30)", scored_cold["score"] < 30)
    
    # Hot > Cold
    test("Hot lead scores higher than cold", hot_lead["score"] > cold_lead["score"])
    
    # Score is between 0-100
    test("Score in valid range", 0 <= hot_lead["score"] <= 100)
    test("Score in valid range (cold)", 0 <= cold_lead["score"] <= 100)
    
    # Not contacted > No answer
    lead_nc = {"name": "A", "phone": "1234567890", "age": 60, "source": "vet", "result": "not_contacted"}
    lead_na = {"name": "B", "phone": "1234567891", "age": 60, "source": "vet", "result": "no_answer"}
    score_lead(lead_nc)
    score_lead(lead_na)
    test("Not contacted scores higher than no answer", lead_nc["score"] > lead_na["score"])


def test_survey_parser():
    print("\n📋 Survey Parser:")
    values = [
        ["First Name", "Last Name", "Phone Number", "Email", "Address", "City", "State", "Zip", "Gender", "Age", "Date of Birth"],
        ["John", "Smith", "5551234567", "john@test.com", "123 Main", "Madison", "WI", "53703", "M", "62", "01/01/1963"],
        ["Jane", "Doe", "5559876543", "jane@test.com", "456 Oak", "Chicago", "IL", "60601", "F", "55.5", "06/15/1969"],
    ]
    leads = parse_survey_leads(values)
    test("Parses 2 leads", len(leads) == 2)
    test("Correct name", leads[0]["name"] == "John Smith")
    test("Correct state", leads[0]["state"] == "WI")
    test("Correct source", leads[0]["source"] == "survey")
    test("Parsed age", leads[0]["age"] == 62)


def test_deduplication():
    print("\n📋 Deduplication:")
    leads = [
        {"name": "John", "phone": "(555) 123-4567", "source": "survey", "age": 60, "result": "not_contacted"},
        {"name": "John Smith", "phone": "5551234567", "source": "diamond", "age": 60, "result": "not_contacted"},
        {"name": "Jane", "phone": "(555) 999-8888", "source": "vet", "age": 55, "result": "not_contacted"},
    ]
    deduped = deduplicate_leads(leads)
    test("Removes duplicate phone", len(deduped) == 2)
    # Should keep the diamond source (higher quality)
    john = [l for l in deduped if "555" in (l.get("phone") or "") and "999" not in (l.get("phone") or "")]
    test("Keeps higher quality source", len(john) == 1 and john[0]["source"] == "diamond")


def test_end_to_end():
    """Test with actual data files if available."""
    print("\n📋 End-to-End (with real data):")
    data_dir = os.path.expanduser("~/clawd/data/ghl-import/raw")
    if not os.path.exists(data_dir):
        print("  ⏭️  Skipped (data dir not found)")
        return
    
    from score_leads import load_all_leads
    leads = load_all_leads(data_dir)
    test(f"Loaded leads (got {len(leads)})", len(leads) > 0)
    
    # Score them all
    scored = [score_lead(l) for l in leads]
    test("All leads scored", all("score" in l for l in scored))
    test("Scores in range", all(0 <= l["score"] <= 100 for l in scored))
    
    # Check we got various sources
    sources = set(l.get("source") for l in scored)
    test(f"Multiple sources detected ({len(sources)})", len(sources) > 3)
    
    # Dedup
    deduped = deduplicate_leads(scored)
    test(f"Dedup reduced from {len(scored)} to {len(deduped)}", len(deduped) <= len(scored))


def main():
    global PASSED, FAILED
    print("🧪 Lead Scoring Engine — Test Suite")
    print("=" * 50)
    
    test_age_parsing()
    test_phone_cleaning()
    test_name_cleaning()
    test_result_parsing()
    test_scoring()
    test_survey_parser()
    test_deduplication()
    test_end_to_end()
    
    print(f"\n{'=' * 50}")
    total = PASSED + FAILED
    print(f"Results: {PASSED}/{total} passed", end="")
    if FAILED > 0:
        print(f" ({FAILED} failed)")
        sys.exit(1)
    else:
        print(" ✅ All tests pass!")
        sys.exit(0)


if __name__ == "__main__":
    main()
