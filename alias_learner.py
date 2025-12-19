"""
Alias Learning Module
Learns repository aliases from user corrections and auto-adds after confirmation
"""

import json
import yaml
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from typing import Dict, List, Optional

class AliasLearner:
    """Learn and manage repository aliases from user corrections"""
    
    def __init__(self, config_path: str = "config/project_repos.yaml"):
        self.config_path = Path(config_path)
        self.corrections_path = Path("data/corrections_history.json")
        self.corrections_path.parent.mkdir(exist_ok=True)
        
        self.config = self._load_config()
        self.correction_history = self._load_corrections()
        
        # Threshold for auto-adding aliases
        self.auto_add_threshold = 3  # Add after 3 confirmations
    
    def _load_config(self) -> Dict:
        """Load project configuration"""
        if not self.config_path.exists():
            return {'projects': {}}
        
        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def _save_config(self):
        """Save project configuration"""
        with open(self.config_path, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False, sort_keys=False)
    
    def _load_corrections(self) -> List[Dict]:
        """Load correction history"""
        if not self.corrections_path.exists():
            return []
        
        with open(self.corrections_path, 'r') as f:
            return json.load(f)
    
    def _save_corrections(self):
        """Save correction history"""
        with open(self.corrections_path, 'w') as f:
            json.dump(self.correction_history, f, indent=2)
    
    def record_correction(self, repo: str, correct_project: str, 
                         corrected_by: str = "user", 
                         workblock_id: Optional[str] = None) -> Dict:
        """
        Record a user correction: repo X belongs to project Y
        
        Returns:
            Dict with status and whether alias was auto-added
        """
        correction = {
            'repo': repo,
            'project': correct_project,
            'corrected_by': corrected_by,
            'workblock_id': workblock_id,
            'timestamp': datetime.now().isoformat()
        }
        
        self.correction_history.append(correction)
        self._save_corrections()
        
        # Check if we should auto-add
        if self._should_auto_add(repo, correct_project):
            success = self.add_alias(repo, correct_project, auto_added=True)
            return {
                'status': 'recorded',
                'auto_added': success,
                'confirmation_count': self._count_confirmations(repo, correct_project)
            }
        
        return {
            'status': 'recorded',
            'auto_added': False,
            'confirmation_count': self._count_confirmations(repo, correct_project),
            'threshold': self.auto_add_threshold
        }
    
    def _count_confirmations(self, repo: str, project: str) -> int:
        """Count how many times this repo->project mapping was confirmed"""
        return len([c for c in self.correction_history 
                   if c['repo'] == repo and c['project'] == project])
    
    def _should_auto_add(self, repo: str, project: str) -> bool:
        """Check if we've seen this correction enough times to auto-add"""
        # Don't auto-add if already exists
        if self._alias_exists(repo, project):
            return False
        
        # Check confirmation count
        count = self._count_confirmations(repo, project)
        return count >= self.auto_add_threshold
    
    def _alias_exists(self, repo: str, project: str) -> bool:
        """Check if alias already exists for project"""
        if project not in self.config['projects']:
            return False
        
        project_data = self.config['projects'][project]
        
        # Check primary repo
        if project_data.get('primary_repo') == repo:
            return True
        
        # Check aliases
        if repo in project_data.get('aliases', []):
            return True
        
        return False
    
    def add_alias(self, repo: str, project: str, auto_added: bool = False) -> bool:
        """
        Manually add an alias to a project
        
        Returns:
            True if added successfully, False if already exists or project not found
        """
        if project not in self.config['projects']:
            print(f"❌ Project '{project}' not found in config")
            return False
        
        if self._alias_exists(repo, project):
            print(f"ℹ️  Alias '{repo}' already exists for {project}")
            return False
        
        # Add to aliases list
        if 'aliases' not in self.config['projects'][project]:
            self.config['projects'][project]['aliases'] = []
        
        self.config['projects'][project]['aliases'].append(repo)
        self.config['projects'][project]['last_updated'] = datetime.now().strftime('%Y-%m-%d')
        
        self._save_config()
        
        if auto_added:
            print(f"✅ Auto-added alias: {repo} → {project}")
            self._notify_admin(f"Auto-added alias: {repo} → {project}")
        else:
            print(f"✅ Added alias: {repo} → {project}")
        
        return True
    
    def remove_alias(self, repo: str, project: str) -> bool:
        """Remove an alias from a project"""
        if project not in self.config['projects']:
            return False
        
        aliases = self.config['projects'][project].get('aliases', [])
        
        if repo in aliases:
            aliases.remove(repo)
            self.config['projects'][project]['last_updated'] = datetime.now().strftime('%Y-%m-%d')
            self._save_config()
            print(f"✅ Removed alias: {repo} from {project}")
            return True
        
        return False
    
    def get_suggestions(self, min_confirmations: int = 2) -> List[Dict]:
        """Get repos that are close to auto-add threshold"""
        suggestions = defaultdict(lambda: defaultdict(int))
        
        for correction in self.correction_history:
            repo = correction['repo']
            project = correction['project']
            
            if not self._alias_exists(repo, project):
                suggestions[repo][project] += 1
        
        # Format suggestions
        result = []
        for repo, projects in suggestions.items():
            for project, count in projects.items():
                if count >= min_confirmations:
                    result.append({
                        'repo': repo,
                        'project': project,
                        'confirmations': count,
                        'threshold': self.auto_add_threshold,
                        'ready_to_add': count >= self.auto_add_threshold
                    })
        
        # Sort by confirmation count
        result.sort(key=lambda x: x['confirmations'], reverse=True)
        return result
    
    def get_correction_stats(self) -> Dict:
        """Get statistics about corrections"""
        total = len(self.correction_history)
        
        if total == 0:
            return {
                'total_corrections': 0,
                'unique_repos': 0,
                'unique_projects': 0,
                'auto_added_count': 0
            }
        
        repos = set(c['repo'] for c in self.correction_history)
        projects = set(c['project'] for c in self.correction_history)
        
        # Count auto-added
        auto_added = 0
        for repo in repos:
            for project in projects:
                if self._count_confirmations(repo, project) >= self.auto_add_threshold:
                    if self._alias_exists(repo, project):
                        auto_added += 1
        
        return {
            'total_corrections': total,
            'unique_repos': len(repos),
            'unique_projects': len(projects),
            'auto_added_count': auto_added,
            'suggestions': self.get_suggestions()
        }
    
    def _notify_admin(self, message: str):
        """Notify admin (placeholder for email/slack notification)"""
        # In production, this would send email/Slack notification
        notification_path = Path("data/admin_notifications.log")
        notification_path.parent.mkdir(exist_ok=True)
        
        with open(notification_path, 'a') as f:
            f.write(f"[{datetime.now().isoformat()}] {message}\n")

def main():
    """CLI interface for alias learner"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Manage repository aliases')
    parser.add_argument('action', choices=['add', 'remove', 'stats', 'suggestions'],
                       help='Action to perform')
    parser.add_argument('--repo', help='Repository name')
    parser.add_argument('--project', help='Project ID')
    
    args = parser.parse_args()
    
    learner = AliasLearner()
    
    if args.action == 'add':
        if not args.repo or not args.project:
            print("❌ --repo and --project required for add action")
            return
        learner.add_alias(args.repo, args.project)
    
    elif args.action == 'remove':
        if not args.repo or not args.project:
            print("❌ --repo and --project required for remove action")
            return
        learner.remove_alias(args.repo, args.project)
    
    elif args.action == 'stats':
        stats = learner.get_correction_stats()
        print("\n📊 CORRECTION STATISTICS")
        print("=" * 60)
        print(f"Total corrections: {stats['total_corrections']}")
        print(f"Unique repos: {stats['unique_repos']}")
        print(f"Unique projects: {stats['unique_projects']}")
        print(f"Auto-added aliases: {stats['auto_added_count']}")
    
    elif args.action == 'suggestions':
        suggestions = learner.get_suggestions()
        print("\n💡 ALIAS SUGGESTIONS")
        print("=" * 60)
        
        if not suggestions:
            print("No suggestions available")
            return
        
        for s in suggestions:
            status = "✅ READY" if s['ready_to_add'] else "⏳ PENDING"
            print(f"\n{status} {s['repo']} → {s['project']}")
            print(f"   Confirmations: {s['confirmations']}/{s['threshold']}")

if __name__ == "__main__":
    main()
