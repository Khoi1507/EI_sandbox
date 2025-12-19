"""
Analyze the actual project distribution in the synthetic dataset
to determine if inference results match the ground truth
"""

import json
from collections import Counter

print("="*70)
print("📊 ANALYZING DATASET PROJECT DISTRIBUTION")
print("="*70)

# Load all events from dataset
all_events = []
systems = ['slack', 'github', 'clickup', 'figma', 'google_calendar', 
           'google_docs', 'notion', 'excel', 'xero', 'gitlab']

for system in systems:
    try:
        with open(f'dataset_by_system/{system}_events.json', 'r') as f:
            events = json.load(f)
            if isinstance(events, list):
                all_events.extend(events)
            elif isinstance(events, dict) and 'events' in events:
                all_events.extend(events['events'])
    except FileNotFoundError:
        pass

print(f"\nTotal events loaded: {len(all_events)}")

# Analyze project distribution in the dataset
project_counts = Counter()
events_with_labels = 0

for event in all_events:
    if 'labels' in event and 'project_id' in event['labels']:
        project_id = event['labels']['project_id']
        if project_id:
            project_counts[project_id] += 1
            events_with_labels += 1

print(f"Events with project labels: {events_with_labels}")
print(f"Unique projects in dataset: {len(project_counts)}")

print("\n" + "="*70)
print("📊 GROUND TRUTH PROJECT DISTRIBUTION (from dataset labels)")
print("="*70)

total_labeled = sum(project_counts.values())
print(f"\nTotal labeled events: {total_labeled}")

print("\nProject Distribution:")
for project, count in project_counts.most_common():
    pct = count / total_labeled * 100
    print(f"  {project:35} {count:5} events ({pct:5.1f}%)")

# Now compare with inference results
print("\n" + "="*70)
print("📊 INFERENCE RESULTS (from test)")
print("="*70)

inference_results = {
    'client_a_ecommerce': 454,
    'client_g_dashboard': 169,
    'client_d_analytics': 161,
    'infrastructure': 115,
    'all_clients_billing': 48,
    'internal_ops': 40,
    'client_c_mobile': 31,
    'client_b_crm': 17,
    'client_f_api': 9,
    'Unknown': 212
}

total_blocks = sum(inference_results.values())
print(f"\nTotal workblocks: {total_blocks}")

print("\nInferred Distribution:")
for project, count in sorted(inference_results.items(), key=lambda x: x[1], reverse=True):
    pct = count / total_blocks * 100
    print(f"  {project:35} {count:5} blocks ({pct:5.1f}%)")

# Compare expected vs actual
print("\n" + "="*70)
print("📊 COMPARISON: DATASET vs INFERENCE")
print("="*70)

print(f"\n{'Project':<35} {'Dataset %':<12} {'Inference %':<12} {'Diff':<10}")
print("-" * 70)

# Get all unique projects
all_projects = set(project_counts.keys()) | set(inference_results.keys())
all_projects.discard('Unknown')

for project in sorted(all_projects):
    dataset_pct = (project_counts.get(project, 0) / total_labeled * 100) if total_labeled > 0 else 0
    inference_pct = (inference_results.get(project, 0) / total_blocks * 100) if total_blocks > 0 else 0
    diff = inference_pct - dataset_pct
    
    status = "✓" if abs(diff) < 5 else "✗"
    print(f"{project:<35} {dataset_pct:>10.1f}% {inference_pct:>10.1f}% {diff:>8.1f}% {status}")

# Calculate overall accuracy
print("\n" + "="*70)
print("🎯 VERDICT")
print("="*70)

# Check if client_a is over-represented in dataset
client_a_dataset_pct = (project_counts.get('client_a_ecommerce', 0) / total_labeled * 100)
client_a_inference_pct = (inference_results.get('client_a_ecommerce', 0) / total_blocks * 100)

print(f"\nClient A Ecommerce:")
print(f"  Dataset:   {client_a_dataset_pct:.1f}%")
print(f"  Inference: {client_a_inference_pct:.1f}%")
print(f"  Difference: {client_a_inference_pct - client_a_dataset_pct:+.1f}%")

if client_a_dataset_pct > 30:
    print("\n❌ DATASET ISSUE: client_a_ecommerce is over-represented in the dataset")
    print(f"   The dataset has {client_a_dataset_pct:.1f}% client_a_ecommerce events")
    print(f"   Expected: ~14% (1/7 clients)")
    print("\n   SOLUTION: Rebalance the dataset generation to distribute events more evenly")
elif abs(client_a_inference_pct - client_a_dataset_pct) > 10:
    print("\n❌ INFERENCE ISSUE: Inference is not matching the dataset distribution")
    print(f"   Dataset has {client_a_dataset_pct:.1f}% but inference shows {client_a_inference_pct:.1f}%")
    print("\n   SOLUTION: Improve pattern matching or add more specific patterns")
else:
    print("\n✅ WORKING CORRECTLY: Inference matches dataset distribution")
    print("   The high client_a percentage reflects the actual dataset")
