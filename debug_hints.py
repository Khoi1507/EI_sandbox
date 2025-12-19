"""
Debug script to see what hints are being extracted and how they're matching
"""

from ei_pipeline import EIPipeline
from collections import Counter

# Load and process data
pipeline = EIPipeline('dataset_by_system')
pipeline.load_dataset()

# Strip labels
for event in pipeline.raw_events:
    if 'labels' in event:
        del event['labels']

pipeline.normalize_events()
pipeline.segment_into_workblocks()

# Analyze hints before inference
print("="*70)
print("🔍 ANALYZING EXTRACTED HINTS")
print("="*70)

all_hints = []
for wb in pipeline.workblocks[:50]:  # Sample first 50
    for event in wb.events:
        if 'extracted_hints' in event.metadata:
            hints = event.metadata['extracted_hints']
            if isinstance(hints, list):
                all_hints.extend(hints)
            else:
                all_hints.append(hints)

hint_counts = Counter(all_hints)

print(f"\nTotal hints extracted: {len(all_hints)}")
print(f"Unique hints: {len(hint_counts)}")

print("\nTop 30 Most Common Hints:")
for hint, count in hint_counts.most_common(30):
    print(f"  {hint:40} {count:4} occurrences")

# Check which hints match which projects
print("\n" + "="*70)
print("🎯 PATTERN MATCHING ANALYSIS")
print("="*70)

from inference_engine import InferenceEngine
engine = InferenceEngine()

print(f"\nTotal projects loaded: {len(engine.projects)}")
print("\nProject Patterns:")
for proj_id, patterns in list(engine.project_patterns.items())[:5]:
    print(f"\n{proj_id}:")
    print(f"  Patterns: {patterns[:5]}")  # Show first 5 patterns

# Test matching
test_hints = [
    "client-a-ecommerce",
    "client-b-crm", 
    "client-c-mobile",
    "Client A Standup",
    "channel_CA2051BA8",
    "Dev Team Sync"
]

print("\n" + "="*70)
print("🧪 TEST PATTERN MATCHING")
print("="*70)

import re
for hint in test_hints:
    print(f"\nHint: '{hint}'")
    matches = []
    for proj_id, patterns in engine.project_patterns.items():
        for pattern in patterns:
            regex = re.compile(r'\b' + re.escape(pattern) + r'\b', re.IGNORECASE)
            if regex.search(hint):
                matches.append((proj_id, pattern))
    
    if matches:
        print(f"  Matches: {matches[:3]}")
    else:
        print(f"  No matches")
