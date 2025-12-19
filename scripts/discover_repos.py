"""
Auto-Discovery Script for Repository Aliases
Scans dataset for unknown repos and suggests candidates for mapping
"""

import json
import yaml
from pathlib import Path
from collections import Counter, defaultdict
from fuzzywuzzy import fuzz
from typing import Dict, List, Tuple

def load_config() -> Dict:
    """Load project configuration"""
    config_path = Path(__file__).parent.parent / "config" / "project_repos.yaml"
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

def load_events() -> List[Dict]:
    """Load all events from dataset"""
    dataset_path = Path(__file__).parent.parent / "dataset_by_system"
    all_events = []
    
    for system_file in dataset_path.glob("*_events.json"):
        try:
            with open(system_file, 'r', encoding='utf-8') as f:
                events = json.load(f)
                if isinstance(events, list):
                    all_events.extend(events)
                elif isinstance(events, dict):
                    all_events.append(events)
        except json.JSONDecodeError as e:
            print(f"   ⚠️  Error loading {system_file.name}: {e}")
            continue
    
    return all_events

def extract_repo_names(events: List[Dict]) -> Counter:
    """Extract all repo names from GitHub events"""
    repos = []
    
    for event in events:
        if event.get('system') == 'github':
            repo = event.get('data', {}).get('repo')
            if repo:
                repos.append(repo)
    
    return Counter(repos)

def get_known_repos(config: Dict) -> set:
    """Get all known repo names from config"""
    known = set()
    
    for project_id, project_data in config['projects'].items():
        known.add(project_data['primary_repo'])
        known.update(project_data.get('aliases', []))
    
    return known

def find_similar_projects(repo: str, config: Dict, threshold: int = 60) -> List[Tuple[str, int]]:
    """Find projects with similar names using fuzzy matching"""
    candidates = []
    
    for project_id, project_data in config['projects'].items():
        # Check against project_id
        score = fuzz.ratio(repo, project_id.replace('_', '-'))
        if score >= threshold:
            candidates.append((project_id, score, 'project_id'))
        
        # Check against primary repo
        score = fuzz.ratio(repo, project_data['primary_repo'])
        if score >= threshold:
            candidates.append((project_id, score, 'primary_repo'))
        
        # Check against aliases
        for alias in project_data.get('aliases', []):
            score = fuzz.ratio(repo, alias)
            if score >= threshold:
                candidates.append((project_id, score, f'alias:{alias}'))
    
    # Sort by score descending
    candidates.sort(key=lambda x: x[1], reverse=True)
    
    # Deduplicate by project_id, keep highest score
    seen = set()
    unique_candidates = []
    for project_id, score, match_type in candidates:
        if project_id not in seen:
            seen.add(project_id)
            unique_candidates.append((project_id, score, match_type))
    
    return unique_candidates

def discover_unknown_repos():
    """Main discovery function"""
    print("🔍 REPOSITORY AUTO-DISCOVERY")
    print("=" * 80)
    
    # Load config and events
    print("\n📁 Loading configuration...")
    config = load_config()
    
    print("📁 Loading events from dataset...")
    events = load_events()
    print(f"   Loaded {len(events)} events")
    
    # Extract repo names
    print("\n🔎 Extracting repository names...")
    repo_counts = extract_repo_names(events)
    print(f"   Found {len(repo_counts)} unique repositories")
    
    # Get known repos
    known_repos = get_known_repos(config)
    print(f"   {len(known_repos)} repositories already mapped")
    
    # Find unknown repos
    unknown_repos = {repo: count for repo, count in repo_counts.items() 
                     if repo not in known_repos}
    
    if not unknown_repos:
        print("\n✅ All repositories are already mapped!")
        return
    
    print(f"\n⚠️  Found {len(unknown_repos)} unknown repositories")
    print("\n" + "=" * 80)
    print("UNKNOWN REPOSITORIES (sorted by frequency)")
    print("=" * 80)
    
    # Sort by frequency
    sorted_unknown = sorted(unknown_repos.items(), key=lambda x: x[1], reverse=True)
    
    suggestions = []
    
    for repo, count in sorted_unknown:
        print(f"\n📦 {repo} ({count} events)")
        
        # Find similar projects
        candidates = find_similar_projects(repo, config)
        
        if candidates:
            print("   Suggested mappings:")
            for project_id, score, match_type in candidates[:3]:  # Top 3
                project_name = config['projects'][project_id]['name']
                print(f"      • {project_id} ({project_name}) - {score}% match ({match_type})")
            
            suggestions.append({
                'repo': repo,
                'event_count': count,
                'top_candidate': candidates[0][0],
                'confidence': candidates[0][1],
                'all_candidates': candidates[:3]
            })
        else:
            print("   ❌ No similar projects found (may be new project)")
            suggestions.append({
                'repo': repo,
                'event_count': count,
                'top_candidate': None,
                'confidence': 0,
                'all_candidates': []
            })
    
    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Total unknown repos: {len(unknown_repos)}")
    print(f"Repos with suggestions: {len([s for s in suggestions if s['top_candidate']])}")
    print(f"Repos needing manual review: {len([s for s in suggestions if not s['top_candidate']])}")
    
    # High confidence suggestions
    high_confidence = [s for s in suggestions if s['confidence'] >= 85]
    if high_confidence:
        print(f"\n🎯 HIGH CONFIDENCE SUGGESTIONS (≥85% match):")
        for s in high_confidence:
            print(f"   • {s['repo']} → {s['top_candidate']} ({s['confidence']}%)")
    
    # Save suggestions to file
    output_path = Path(__file__).parent.parent / "data" / "repo_suggestions.json"
    output_path.parent.mkdir(exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(suggestions, f, indent=2)
    
    print(f"\n💾 Suggestions saved to: {output_path}")
    print("\n" + "=" * 80)
    print("NEXT STEPS:")
    print("=" * 80)
    print("1. Review suggestions in data/repo_suggestions.json")
    print("2. Add approved aliases to config/project_repos.yaml")
    print("3. Run scripts/review_unknowns.py to see impact on inference")
    print("4. Regenerate dataset and test improvements")

if __name__ == "__main__":
    discover_unknown_repos()
