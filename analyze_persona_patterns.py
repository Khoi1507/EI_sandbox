"""
Analyze persona work patterns for realism
Inspects daily, weekly, and monthly patterns for each persona
"""

import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime

# Load dataset
BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset_by_system"

def load_all_events():
    """Load all events from dataset"""
    events = []
    for system_file in DATASET_DIR.glob("*.json"):
        if system_file.name in ["dataset_index.json", "metadata.json"]:
            continue
        with open(system_file, 'r') as f:
            data = json.load(f)
            # Data is already a list of events
            if isinstance(data, list):
                events.extend(data)
            elif isinstance(data, dict):
                events.extend(data.get("events", []))
    return events

def analyze_persona_patterns(events):
    """Analyze work patterns for each persona"""
    
    # Group events by persona
    persona_events = defaultdict(list)
    for event in events:
        person_id = event.get("person_id")
        if person_id:
            persona_events[person_id].append(event)
    
    print("=" * 80)
    print("PERSONA WORK PATTERN ANALYSIS")
    print("=" * 80)
    print()
    
    for person_id in sorted(persona_events.keys()):
        events_list = persona_events[person_id]
        
        # Work type distribution
        work_types = defaultdict(int)
        for event in events_list:
            wt = event.get("labels", {}).get("work_type", "UNKNOWN")
            work_types[wt] += 1
        
        total = len(events_list)
        
        # Daily event distribution
        daily_events = defaultdict(int)
        for event in events_list:
            ts = event.get("timestamp", "")
            if ts:
                date = ts.split("T")[0]
                daily_events[date] += 1
        
        # Weekly distribution
        weekly_events = defaultdict(int)
        for event in events_list:
            ts = event.get("timestamp", "")
            if ts:
                date_obj = datetime.fromisoformat(ts.split("+")[0])
                week = f"Week {(date_obj.day - 1) // 7 + 1}"
                weekly_events[week] += 1
        
        # System distribution
        system_dist = defaultdict(int)
        for event in events_list:
            system = event.get("system", "unknown")
            system_dist[system] += 1
        
        print(f"📊 {person_id.upper()}")
        print("-" * 80)
        print(f"Total Events: {total}")
        print()
        
        # Work type breakdown
        print("Work Type Distribution:")
        for wt in ["BILLABLE_CLIENT", "NON_BILLABLE_CLIENT", "BUSINESS_DEVELOPMENT", 
                   "REWORK", "INTERNAL_OPERATIONS", "COORDINATION_OVERHEAD", "LEARNING"]:
            count = work_types.get(wt, 0)
            pct = (count / total * 100) if total > 0 else 0
            bar = "█" * int(pct / 2)
            print(f"  {wt:25s}: {pct:5.1f}% {bar}")
        
        print()
        
        # Daily patterns
        avg_daily = sum(daily_events.values()) / len(daily_events) if daily_events else 0
        min_daily = min(daily_events.values()) if daily_events else 0
        max_daily = max(daily_events.values()) if daily_events else 0
        print(f"Daily Event Range: {min_daily}-{max_daily} (avg: {avg_daily:.1f})")
        
        # Weekly patterns
        print("Weekly Distribution:")
        for week in sorted(weekly_events.keys()):
            count = weekly_events[week]
            print(f"  {week}: {count} events")
        
        print()
        
        # Top systems
        print("Top 3 Systems:")
        top_systems = sorted(system_dist.items(), key=lambda x: x[1], reverse=True)[:3]
        for system, count in top_systems:
            pct = (count / total * 100) if total > 0 else 0
            print(f"  {system:15s}: {pct:5.1f}%")
        
        print()
        
        # Realism check
        print("🔍 Realism Check:")
        
        # Check 1: Billable ratio
        billable = work_types.get("BILLABLE_CLIENT", 0) + work_types.get("NON_BILLABLE_CLIENT", 0) + work_types.get("BUSINESS_DEVELOPMENT", 0)
        billable_pct = (billable / total * 100) if total > 0 else 0
        
        if billable_pct < 20:
            print(f"  ⚠️  Very low billable work ({billable_pct:.1f}%) - typical for ops/finance roles")
        elif billable_pct > 70:
            print(f"  ✅ High billable work ({billable_pct:.1f}%) - typical for makers (dev/design)")
        else:
            print(f"  ✅ Balanced billable work ({billable_pct:.1f}%) - typical for managers/strategists")
        
        # Check 2: Meeting load
        meetings = work_types.get("COORDINATION_OVERHEAD", 0)
        meeting_pct = (meetings / total * 100) if total > 0 else 0
        
        if meeting_pct < 15:
            print(f"  ✅ Low meeting load ({meeting_pct:.1f}%) - good for deep work roles")
        elif meeting_pct > 30:
            print(f"  ✅ High meeting load ({meeting_pct:.1f}%) - typical for executives/managers")
        else:
            print(f"  ✅ Moderate meeting load ({meeting_pct:.1f}%)")
        
        # Check 3: Daily consistency
        if max_daily > avg_daily * 2:
            print(f"  ⚠️  High daily variance - some days 2x busier than average")
        else:
            print(f"  ✅ Consistent daily workload")
        
        # Check 4: Rework
        rework = work_types.get("REWORK", 0)
        rework_pct = (rework / total * 100) if total > 0 else 0
        if rework_pct > 15:
            print(f"  ⚠️  High rework ({rework_pct:.1f}%) - may indicate quality issues")
        else:
            print(f"  ✅ Reasonable rework level ({rework_pct:.1f}%)")
        
        print()
        print("=" * 80)
        print()

def main():
    print("Loading events...")
    events = load_all_events()
    print(f"Loaded {len(events)} total events")
    print()
    
    analyze_persona_patterns(events)
    
    print()
    print("✅ Analysis complete!")

if __name__ == "__main__":
    main()
