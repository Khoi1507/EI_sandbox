"""
Review Queue for Unknown Workblocks
Analyzes low-confidence workblocks and extracts repos for manual review
"""

import json
import sys
from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime

sys.path.append(str(Path(__file__).parent.parent))

from models import WorkBlock, ActivityEvent
from inference_engine import InferenceEngine
from data_loader import DataLoader

def load_workblocks() -> list:
    """Load and process workblocks"""
    print("📁 Loading dataset...")
    loader = DataLoader("dataset_by_system")
    personas = loader.load_personas()
    
    all_events = []
    for system in ["slack", "github", "clickup", "figma", "google_calendar", 
                   "google_docs", "notion", "excel", "xero", "gitlab"]:
        events = loader.load_events(system)
        all_events.extend(events)
    
    print(f"   Loaded {len(all_events)} events")
    
    print("\n⏰ Segmenting into workblocks...")
    from workblock_segmenter import WorkBlockSegmenter
    segmenter = WorkBlockSegmenter()
    workblocks = segmenter.segment_all_events(all_events, personas)
    print(f"   Created {len(workblocks)} workblocks")
    
    print("\n🎯 Running inference...")
    engine = InferenceEngine()
    engine.apply_inference_to_workblocks(workblocks)
    
    return workblocks

def extract_repos_from_workblock(wb: WorkBlock) -> list:
    """Extract all repo names from a workblock"""
    repos = []
    for event in wb.events:
        if event.system.value == "github":
            repo = event.metadata.get('repo')
            if repo:
                repos.append(repo)
    return repos

def analyze_unknown_workblocks(workblocks: list):
    """Analyze workblocks with low confidence"""
    print("\n" + "=" * 80)
    print("UNKNOWN WORKBLOCK ANALYSIS")
    print("=" * 80)
    
    # Filter low confidence workblocks
    low_confidence = [wb for wb in workblocks if wb.confidence < 0.5]
    unknown = [wb for wb in workblocks if wb.project_id == "unknown" or wb.project_id is None]
    
    print(f"\nTotal workblocks: {len(workblocks)}")
    print(f"Low confidence (<50%): {len(low_confidence)} ({len(low_confidence)/len(workblocks)*100:.1f}%)")
    print(f"Unknown project: {len(unknown)} ({len(unknown)/len(workblocks)*100:.1f}%)")
    
    # Extract repos from unknown workblocks
    print("\n" + "=" * 80)
    print("REPOSITORIES IN UNKNOWN WORKBLOCKS")
    print("=" * 80)
    
    repo_to_workblocks = defaultdict(list)
    
    for wb in unknown:
        repos = extract_repos_from_workblock(wb)
        for repo in repos:
            repo_to_workblocks[repo].append(wb)
    
    if not repo_to_workblocks:
        print("\n✅ No GitHub repos found in unknown workblocks")
        return
    
    # Sort by frequency
    sorted_repos = sorted(repo_to_workblocks.items(), 
                         key=lambda x: len(x[1]), 
                         reverse=True)
    
    review_queue = []
    
    for repo, workblocks_list in sorted_repos:
        print(f"\n📦 {repo}")
        print(f"   Appears in {len(workblocks_list)} unknown workblocks")
        
        # Get people who worked on this repo
        people = Counter([wb.person_id for wb in workblocks_list])
        print(f"   People: {', '.join([f'{p} ({c})' for p, c in people.most_common(3)])}")
        
        # Get time range
        times = [wb.start_time for wb in workblocks_list]
        print(f"   Time range: {min(times).date()} to {max(times).date()}")
        
        review_queue.append({
            'repo': repo,
            'workblock_count': len(workblocks_list),
            'people': dict(people),
            'date_range': {
                'start': min(times).isoformat(),
                'end': max(times).isoformat()
            },
            'sample_workblocks': [
                {
                    'id': wb.id,
                    'person': wb.person_id,
                    'start': wb.start_time.isoformat(),
                    'duration_min': wb.duration_minutes,
                    'confidence': wb.confidence
                }
                for wb in workblocks_list[:3]  # First 3 samples
            ]
        })
    
    # Analyze by person
    print("\n" + "=" * 80)
    print("UNKNOWN WORKBLOCKS BY PERSON")
    print("=" * 80)
    
    person_unknowns = defaultdict(list)
    for wb in unknown:
        person_unknowns[wb.person_id].append(wb)
    
    sorted_people = sorted(person_unknowns.items(), 
                          key=lambda x: len(x[1]), 
                          reverse=True)
    
    for person, workblocks_list in sorted_people[:10]:  # Top 10
        total_unknown_time = sum(wb.duration_minutes for wb in workblocks_list)
        print(f"\n👤 {person}")
        print(f"   Unknown workblocks: {len(workblocks_list)}")
        print(f"   Total time: {total_unknown_time} minutes ({total_unknown_time/60:.1f} hours)")
        
        # Most common repos
        repos = []
        for wb in workblocks_list:
            repos.extend(extract_repos_from_workblock(wb))
        
        if repos:
            repo_counts = Counter(repos)
            print(f"   Top repos: {', '.join([f'{r} ({c})' for r, c in repo_counts.most_common(3)])}")
    
    # Save review queue
    output_path = Path(__file__).parent.parent / "data" / "review_queue.json"
    output_path.parent.mkdir(exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump({
            'generated_at': datetime.now().isoformat(),
            'total_workblocks': len(workblocks),
            'unknown_workblocks': len(unknown),
            'unknown_rate': len(unknown) / len(workblocks),
            'repos_needing_review': review_queue,
            'people_with_unknowns': [
                {
                    'person': person,
                    'unknown_count': len(wbs),
                    'unknown_time_minutes': sum(wb.duration_minutes for wb in wbs)
                }
                for person, wbs in sorted_people
            ]
        }, f, indent=2)
    
    print(f"\n💾 Review queue saved to: {output_path}")
    
    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Unknown rate: {len(unknown)/len(workblocks)*100:.1f}%")
    print(f"Repos needing review: {len(repo_to_workblocks)}")
    print(f"People affected: {len(person_unknowns)}")
    print(f"Total unknown time: {sum(wb.duration_minutes for wb in unknown)/60:.1f} hours")
    
    print("\n" + "=" * 80)
    print("NEXT STEPS:")
    print("=" * 80)
    print("1. Review data/review_queue.json")
    print("2. Map unknown repos to projects in config/project_repos.yaml")
    print("3. Re-run inference to verify improvements")
    print("4. Use scripts/discover_repos.py for auto-suggestions")

if __name__ == "__main__":
    workblocks = load_workblocks()
    analyze_unknown_workblocks(workblocks)
