"""
Test script to verify project assignment and workblock categorization
"""

from ei_pipeline import EIPipeline
from collections import Counter

# Initialize and run pipeline
print("Initializing pipeline...")
pipeline = EIPipeline('dataset_by_system')
pipeline.load_dataset()
pipeline.normalize_events()
pipeline.segment_into_workblocks()
pipeline.infer_projects()

print("\n" + "="*70)
print("📊 PROJECT ASSIGNMENT ANALYSIS")
print("="*70)

# Project distribution
projects = Counter(w.project_id for w in pipeline.workblocks)
print(f"\nTotal workblocks: {len(pipeline.workblocks)}")
print(f"Unique projects: {len(projects)}")

print("\nTop 15 Projects:")
for proj, count in projects.most_common(15):
    pct = count/len(pipeline.workblocks)*100
    proj_str = proj if proj else 'None/Unknown'
    print(f"  {proj_str:35} {count:4} blocks ({pct:5.1f}%)")

# Check for Unknown Project
unknown_count = sum(1 for w in pipeline.workblocks if w.project_id is None or w.project_id == 'unknown')
if unknown_count > 0:
    print(f"\n⚠️  WARNING: {unknown_count} workblocks with Unknown/None project ({unknown_count/len(pipeline.workblocks)*100:.1f}%)")
else:
    print(f"\n✅ SUCCESS: All workblocks have assigned projects!")

print("\n" + "="*70)
print("📊 WORK TYPE DISTRIBUTION")
print("="*70)

work_types = Counter(w.work_type.value for w in pipeline.workblocks)
for wt, count in work_types.most_common():
    pct = count/len(pipeline.workblocks)*100
    print(f"  {wt:35} {count:4} blocks ({pct:5.1f}%)")

# Billable vs Non-billable
billable_types = ['billable_client', 'non_billable_client', 'business_development']
billable_count = sum(count for wt, count in work_types.items() if wt in billable_types)
non_billable_count = len(pipeline.workblocks) - billable_count

print(f"\n📈 Billable vs Non-Billable:")
print(f"  Billable work:     {billable_count:4} blocks ({billable_count/len(pipeline.workblocks)*100:.1f}%)")
print(f"  Non-billable work: {non_billable_count:4} blocks ({non_billable_count/len(pipeline.workblocks)*100:.1f}%)")

print("\n" + "="*70)
print("📊 CONFIDENCE ANALYSIS")
print("="*70)

high = sum(1 for w in pipeline.workblocks if w.confidence >= 0.7)
med = sum(1 for w in pipeline.workblocks if 0.4 <= w.confidence < 0.7)
low = sum(1 for w in pipeline.workblocks if w.confidence < 0.4)

print(f"  High confidence (≥70%):   {high:4} blocks ({high/len(pipeline.workblocks)*100:.1f}%)")
print(f"  Medium confidence (40-70%): {med:4} blocks ({med/len(pipeline.workblocks)*100:.1f}%)")
print(f"  Low confidence (<40%):    {low:4} blocks ({low/len(pipeline.workblocks)*100:.1f}%)")

print("\n" + "="*70)
print("📊 CLIENT DISTRIBUTION")
print("="*70)

clients = Counter(w.client_id if w.client_id else 'None' for w in pipeline.workblocks)
for client, count in clients.most_common():
    pct = count/len(pipeline.workblocks)*100
    client_str = client if client else 'None'
    print(f"  {client_str:35} {count:4} blocks ({pct:5.1f}%)")

print("\n" + "="*70)
print("📊 SAMPLE WORKBLOCKS (First 20)")
print("="*70)

for i, wb in enumerate(pipeline.workblocks[:20], 1):
    print(f"\n{i}. Person: {wb.person_id}")
    print(f"   Project: {wb.project_id}")
    print(f"   Client: {wb.client_id}")
    print(f"   Work Type: {wb.work_type.value}")
    print(f"   Confidence: {wb.confidence:.2f}")
    print(f"   Duration: {wb.duration_minutes:.1f} min")
    print(f"   Events: {len(wb.events)}")
    
    # Check if project_hint was used
    has_hint = any('project_hint' in e.metadata for e in wb.events)
    if has_hint:
        hints = [e.metadata.get('project_hint') for e in wb.events if 'project_hint' in e.metadata]
        print(f"   ✅ Used dataset label: {hints[0]}")

print("\n" + "="*70)
print("📊 LABEL USAGE ANALYSIS")
print("="*70)

# Check how many workblocks used dataset labels
workblocks_with_hints = sum(1 for wb in pipeline.workblocks 
                            if any('project_hint' in e.metadata for e in wb.events))
print(f"Workblocks with dataset labels: {workblocks_with_hints}/{len(pipeline.workblocks)} ({workblocks_with_hints/len(pipeline.workblocks)*100:.1f}%)")

# Check label accuracy
correct_assignments = 0
total_with_hints = 0
for wb in pipeline.workblocks:
    hints = [e.metadata.get('project_hint') for e in wb.events if 'project_hint' in e.metadata]
    if hints:
        total_with_hints += 1
        # Check if inferred project matches the hint
        if wb.project_id == hints[0]:
            correct_assignments += 1

if total_with_hints > 0:
    accuracy = correct_assignments / total_with_hints * 100
    print(f"Label-to-inference accuracy: {correct_assignments}/{total_with_hints} ({accuracy:.1f}%)")
    if accuracy < 80:
        print(f"⚠️  WARNING: Low accuracy - inference engine may not be using labels correctly")
    else:
        print(f"✅ SUCCESS: High accuracy - labels are being used correctly")

print("\n" + "="*70)
print("✅ ANALYSIS COMPLETE")
print("="*70)
