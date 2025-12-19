"""
Test EI pipeline with REAL unlabeled data (no synthetic labels)
This simulates what would happen in production
"""

import json
from ei_pipeline import EIPipeline
from collections import Counter

print("="*70)
print("🧪 TESTING EI PRODUCTION READINESS")
print("="*70)

# Test 1: With synthetic labels (current demo mode)
print("\n" + "="*70)
print("TEST 1: WITH SYNTHETIC LABELS (Demo Mode)")
print("="*70)

pipeline_labeled = EIPipeline('dataset_by_system')
pipeline_labeled.load_dataset()
pipeline_labeled.normalize_events()
pipeline_labeled.segment_into_workblocks()
pipeline_labeled.infer_projects()

projects_labeled = Counter(w.project_id for w in pipeline_labeled.workblocks)
unknown_labeled = sum(1 for w in pipeline_labeled.workblocks if w.project_id is None or w.project_id == 'unknown')

print(f"\nTotal workblocks: {len(pipeline_labeled.workblocks)}")
print(f"Unknown projects: {unknown_labeled} ({unknown_labeled/len(pipeline_labeled.workblocks)*100:.1f}%)")
print(f"Unique projects: {len(projects_labeled)}")

# Test 2: Without synthetic labels (production mode)
print("\n" + "="*70)
print("TEST 2: WITHOUT SYNTHETIC LABELS (Production Mode)")
print("="*70)

pipeline_unlabeled = EIPipeline('dataset_by_system')
pipeline_unlabeled.load_dataset()

# STRIP ALL SYNTHETIC LABELS to simulate real production data
print("\n🔪 Stripping synthetic labels...")
unlabeled_count = 0
for event in pipeline_unlabeled.raw_events:
    if 'labels' in event:
        del event['labels']
        unlabeled_count += 1

print(f"   Removed labels from {unlabeled_count} events")

# Run pipeline
pipeline_unlabeled.normalize_events()
pipeline_unlabeled.segment_into_workblocks()
pipeline_unlabeled.infer_projects()

projects_unlabeled = Counter(w.project_id for w in pipeline_unlabeled.workblocks)
unknown_unlabeled = sum(1 for w in pipeline_unlabeled.workblocks if w.project_id is None or w.project_id == 'unknown')

print(f"\nTotal workblocks: {len(pipeline_unlabeled.workblocks)}")
print(f"Unknown projects: {unknown_unlabeled} ({unknown_unlabeled/len(pipeline_unlabeled.workblocks)*100:.1f}%)")
print(f"Unique projects: {len(projects_unlabeled)}")

print("\nTop 10 Projects Inferred:")
for proj, count in projects_unlabeled.most_common(10):
    proj_str = proj if proj else 'Unknown/None'
    pct = count/len(pipeline_unlabeled.workblocks)*100
    print(f"  {proj_str:35} {count:4} blocks ({pct:5.1f}%)")

# Confidence analysis
high = sum(1 for w in pipeline_unlabeled.workblocks if w.confidence >= 0.7)
med = sum(1 for w in pipeline_unlabeled.workblocks if 0.4 <= w.confidence < 0.7)
low = sum(1 for w in pipeline_unlabeled.workblocks if w.confidence < 0.4)

print("\n📊 Confidence Distribution:")
print(f"  High (≥70%):     {high:4} blocks ({high/len(pipeline_unlabeled.workblocks)*100:.1f}%)")
print(f"  Medium (40-70%): {med:4} blocks ({med/len(pipeline_unlabeled.workblocks)*100:.1f}%)")
print(f"  Low (<40%):      {low:4} blocks ({low/len(pipeline_unlabeled.workblocks)*100:.1f}%)")

# Sample workblocks
print("\n📊 Sample Inferred Workblocks (First 5):")
for i, wb in enumerate(pipeline_unlabeled.workblocks[:5], 1):
    print(f"\n{i}. Person: {wb.person_id}")
    print(f"   Project: {wb.project_id if wb.project_id else 'UNKNOWN'}")
    print(f"   Client: {wb.client_id if wb.client_id else 'UNKNOWN'}")
    print(f"   Work Type: {wb.work_type.value}")
    print(f"   Confidence: {wb.confidence:.2f}")
    print(f"   Events: {len(wb.events)}")
    
    # Show what hints were available
    hints = []
    for e in wb.events:
        if 'extracted_hints' in e.metadata:
            hints.extend(e.metadata['extracted_hints'])
    if hints:
        print(f"   Hints used: {hints[:3]}")

# Comparison
print("\n" + "="*70)
print("📊 COMPARISON: LABELED vs UNLABELED")
print("="*70)

print(f"\nWith Labels (Demo):")
print(f"  Unknown: {unknown_labeled} ({unknown_labeled/len(pipeline_labeled.workblocks)*100:.1f}%)")
print(f"  Projects identified: {len(projects_labeled)}")

print(f"\nWithout Labels (Production):")
print(f"  Unknown: {unknown_unlabeled} ({unknown_unlabeled/len(pipeline_unlabeled.workblocks)*100:.1f}%)")
print(f"  Projects identified: {len(projects_unlabeled)}")

# Verdict
print("\n" + "="*70)
print("🎯 PRODUCTION READINESS VERDICT")
print("="*70)

unknown_pct = unknown_unlabeled / len(pipeline_unlabeled.workblocks) * 100

if unknown_pct > 50:
    print("\n❌ FAIL: System is NOT production-ready")
    print(f"   {unknown_pct:.1f}% of workblocks have unknown projects")
    print("   The inference engine cannot work with real production data!")
    print("\n   REQUIRED ACTIONS:")
    print("   1. Improve pattern matching (repo names → projects)")
    print("   2. Add semantic similarity matching")
    print("   3. Integrate ML classifier")
    print("   4. Add LLM fallback for ambiguous cases")
elif unknown_pct > 20:
    print("\n⚠️  PARTIAL: System needs improvement")
    print(f"   {unknown_pct:.1f}% of workblocks have unknown projects")
    print("   The inference engine works but needs tuning")
    print("\n   RECOMMENDED ACTIONS:")
    print("   1. Fine-tune pattern matching")
    print("   2. Add more project patterns")
    print("   3. Consider semantic matching for edge cases")
else:
    print("\n✅ PASS: System is production-ready!")
    print(f"   Only {unknown_pct:.1f}% of workblocks have unknown projects")
    print("   The inference engine can work with real unlabeled data!")

print(f"\nInference Accuracy: {100 - unknown_pct:.1f}%")

# Show inference reasoning for a few blocks
print("\n" + "="*70)
print("🔍 INFERENCE REASONING SAMPLES")
print("="*70)

for i, wb in enumerate(pipeline_unlabeled.workblocks[:3], 1):
    print(f"\n--- Workblock {i} ---")
    print(f"Project: {wb.project_id if wb.project_id else 'UNKNOWN'}")
    print(f"Confidence: {wb.confidence:.2f}")
    print(f"Reasoning:")
    # Access reasoning from inference result if available
    if hasattr(wb, 'inference_reasoning'):
        for reason in wb.inference_reasoning:
            print(f"  • {reason}")
    else:
        print("  (Reasoning not stored in workblock)")

print("\n" + "="*70)
print("✅ TEST COMPLETE")
print("="*70)
