"""
Final test of inference distribution with the fixed dataset
"""

from ei_pipeline import EIPipeline
from collections import Counter

print("="*70)
print("🧪 FINAL DISTRIBUTION TEST")
print("="*70)

# Load and process WITHOUT labels
pipeline = EIPipeline('dataset_by_system')
pipeline.load_dataset()

# Strip labels
for event in pipeline.raw_events:
    if 'labels' in event:
        del event['labels']

pipeline.normalize_events()
pipeline.segment_into_workblocks()
pipeline.infer_projects()

# Analyze results
projects = Counter(w.project_id for w in pipeline.workblocks)
unknown = sum(1 for w in pipeline.workblocks if w.project_id is None or w.project_id == 'unknown')

print(f"\nTotal workblocks: {len(pipeline.workblocks)}")
print(f"Unknown: {unknown} ({unknown/len(pipeline.workblocks)*100:.1f}%)")
print(f"Unique projects: {len(projects)}")

print("\n📊 INFERRED PROJECT DISTRIBUTION:")
for proj, count in projects.most_common():
    proj_str = proj if proj else 'Unknown/None'
    pct = count/len(pipeline.workblocks)*100
    print(f"  {proj_str:35} {count:4} blocks ({pct:5.1f}%)")

# Expected distribution from dataset
expected = {
    'client_d_analytics': 16.0,
    'client_b_crm': 13.1,
    'client_a_ecommerce': 12.0,
    'client_e_portal': 11.1,
    'client_c_mobile': 10.6,
    'client_g_dashboard': 9.5,
    'client_f_api': 9.0,
    'infrastructure': 6.2,
    'internal_ops': 5.1,
    'internal_tools': 2.5,
    'learning': 1.7,
    'all_clients_billing': 1.6,
    'consulting': 1.6,
}

print("\n📊 COMPARISON TO EXPECTED:")
print(f"{'Project':<35} {'Expected %':<12} {'Actual %':<12} {'Diff':<10} {'Status'}")
print("-" * 85)

for proj in sorted(expected.keys()):
    expected_pct = expected[proj]
    actual_pct = (projects.get(proj, 0) / len(pipeline.workblocks) * 100)
    diff = actual_pct - expected_pct
    
    if abs(diff) < 3:
        status = "✅ Good"
    elif abs(diff) < 7:
        status = "⚠️  OK"
    else:
        status = "❌ Bad"
    
    print(f"{proj:<35} {expected_pct:>10.1f}% {actual_pct:>10.1f}% {diff:>8.1f}% {status}")

# Calculate average error
total_error = sum(abs((projects.get(proj, 0) / len(pipeline.workblocks) * 100) - expected[proj]) 
                  for proj in expected.keys())
avg_error = total_error / len(expected)

print("\n" + "="*70)
print("🎯 FINAL VERDICT")
print("="*70)
print(f"\nAverage error: {avg_error:.1f}%")
print(f"Unknown rate: {unknown/len(pipeline.workblocks)*100:.1f}%")

if avg_error < 3:
    print("\n✅ EXCELLENT: Distribution matches dataset very closely")
elif avg_error < 5:
    print("\n✅ GOOD: Distribution is reasonably accurate")
elif avg_error < 8:
    print("\n⚠️  ACCEPTABLE: Distribution has some errors but usable")
else:
    print("\n❌ POOR: Distribution is significantly off")

print(f"\nOverall Accuracy: {100 - (unknown/len(pipeline.workblocks)*100):.1f}%")
