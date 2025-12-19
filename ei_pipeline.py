"""
Main EI Pipeline - Orchestrates the complete Effort Intelligence flow
Signal Ingestion → Normalization → Segmentation → Inference → Output
"""

import json
from pathlib import Path
from typing import List, Dict
from datetime import datetime

from models import ActivityEvent, WorkBlock, Person
from parsers import ParserFactory
from workblock_engine import WorkBlockEngine, WorkBlockVisualizer
from inference_engine import InferenceEngine


class EIPipeline:
    """
    Complete Effort Intelligence Pipeline
    
    Flow:
    1. Load raw events from dataset
    2. Normalize to ActivityEvents
    3. Segment into WorkBlocks
    4. Infer projects/clients
    5. Generate insights
    """
    
    def __init__(self, dataset_dir: str = "dataset_by_system"):
        self.dataset_dir = Path(dataset_dir)
        self.parser_factory = ParserFactory()
        self.workblock_engine = WorkBlockEngine()
        self.inference_engine = InferenceEngine()
        
        # Storage
        self.raw_events: List[Dict] = []
        self.activity_events: List[ActivityEvent] = []
        self.workblocks: List[WorkBlock] = []
        self.personas: List[Person] = []
    
    def load_dataset(self, systems: List[str] = None):
        """
        Load raw events from dataset files
        
        Args:
            systems: List of systems to load (None = all systems)
        """
        print("\n🔧 LOADING DATASET...")
        print("="*60)
        
        # Try to load from expanded dataset metadata first, fall back to index
        metadata_dir = self.dataset_dir.parent / "dataset_expanded" / "metadata"
        index_file = self.dataset_dir / "dataset_index.json"
        
        if metadata_dir.exists():
            # Load from expanded dataset
            personas_file = metadata_dir / "personas.json"
            with open(personas_file) as f:
                personas_data = json.load(f)
            
            for pid, p in personas_data.items():
                self.personas.append(Person(
                    id=pid,
                    name=p['name'],
                    email=p['email'],
                    role=p['role']
                ))
        elif index_file.exists():
            # Fall back to old index format
            with open(index_file) as f:
                index = json.load(f)
            
            for p in index['personas']:
                self.personas.append(Person(
                    id=p['id'],
                    name=p['name'],
                    email=p['email'],
                    role=p['role']
                ))
        else:
            # Default personas if no metadata
            default_personas = [
                {"id": "marcus_dev_002", "name": "Marcus Rodriguez", "email": "marcus@alethi.io", "role": "Senior Full-Stack Developer"},
                {"id": "sarah_chen_001", "name": "Sarah Chen", "email": "sarah@alethi.io", "role": "Senior Project Manager"},
                {"id": "emma_ux_003", "name": "Emma Thompson", "email": "emma@alethi.io", "role": "Lead UX/UI Designer"},
                {"id": "james_strat_004", "name": "James Wilson", "email": "james@alethi.io", "role": "Strategy Director"},
                {"id": "lisa_fin_005", "name": "Lisa Park", "email": "lisa@alethi.io", "role": "Finance Manager"},
            ]
            for p in default_personas:
                self.personas.append(Person(
                    id=p['id'],
                    name=p['name'],
                    email=p['email'],
                    role=p['role']
                ))
        
        print(f"Loaded {len(self.personas)} personas")
        
        # Determine which systems to load
        all_systems = ['slack', 'github', 'clickup', 'figma', 'google_calendar', 
                       'google_docs', 'notion', 'hubspot', 'excel', 'xero', 'gitlab']
        systems_to_load = systems if systems else all_systems
        
        # Load events from each system file
        total_events = 0
        for system in systems_to_load:
            system_file = self.dataset_dir / f"{system}_events.json"
            if not system_file.exists():
                print(f"⚠️  System '{system}' file not found")
                continue
            
            with open(system_file) as f:
                system_data = json.load(f)
            
            # Handle both old format (dict with 'events' key) and new format (list)
            if isinstance(system_data, dict) and 'events' in system_data:
                events = system_data['events']
            elif isinstance(system_data, list):
                events = system_data
            else:
                print(f"⚠️  Unknown format for '{system}'")
                continue
            
            self.raw_events.extend(events)
            total_events += len(events)
            print(f"  ✅ {system:15} {len(events):4} events")
        
        print(f"\nTotal raw events loaded: {total_events}")
        print("="*60)
    
    def normalize_events(self):
        """
        Step 1: Normalize raw events to ActivityEvents
        """
        print("\n📊 NORMALIZING EVENTS...")
        print("="*60)
        
        normalized_count = 0
        failed_count = 0
        
        for raw_event in self.raw_events:
            activity_event = self.parser_factory.parse_event(raw_event)
            
            if activity_event:
                self.activity_events.append(activity_event)
                normalized_count += 1
            else:
                failed_count += 1
        
        print(f"✅ Normalized: {normalized_count} events")
        if failed_count > 0:
            print(f"⚠️  Failed: {failed_count} events")
        
        # Show breakdown by system
        from collections import Counter
        system_counts = Counter(e.system for e in self.activity_events)
        print("\nNormalized events by system:")
        for system, count in sorted(system_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"  {system.value:15} {count:4} events")
        
        print("="*60)
    
    def segment_into_workblocks(self):
        """
        Step 2: Temporal segmentation into WorkBlocks
        """
        print("\n⏰ SEGMENTING INTO WORKBLOCKS...")
        print("="*60)
        
        all_workblocks = []
        
        for persona in self.personas:
            person_blocks = self.workblock_engine.segment_into_workblocks(
                self.activity_events,
                persona.id
            )
            all_workblocks.extend(person_blocks)
            
            total_minutes = sum(wb.duration_minutes for wb in person_blocks)
            deep_work = sum(1 for wb in person_blocks if wb.is_deep_work)
            
            print(f"{persona.name:25} {len(person_blocks):3} blocks | "
                  f"{total_minutes:6.0f} min | {deep_work:2} deep work")
        
        self.workblocks = all_workblocks
        
        print(f"\nTotal WorkBlocks created: {len(self.workblocks)}")
        print("="*60)
    
    def infer_projects(self):
        """
        Step 3: Project/client inference
        """
        print("\n🎯 INFERRING PROJECTS & CLIENTS...")
        print("="*60)
        
        self.workblocks = self.inference_engine.apply_inference_to_workblocks(
            self.workblocks
        )
        
        # Calculate statistics
        high_conf = sum(1 for wb in self.workblocks if wb.confidence >= 0.7)
        medium_conf = sum(1 for wb in self.workblocks if 0.4 <= wb.confidence < 0.7)
        low_conf = sum(1 for wb in self.workblocks if wb.confidence < 0.4)
        
        print(f"High confidence (≥70%): {high_conf} blocks")
        print(f"Medium confidence (40-70%): {medium_conf} blocks")
        print(f"Low confidence (<40%): {low_conf} blocks")
        print(f"Requires human review: {sum(1 for wb in self.workblocks if wb.confidence < 0.5)} blocks")
        
        print("="*60)
    
    def generate_insights(self, person_id: str = None):
        """
        Step 4: Generate insights and visualizations
        """
        print("\n📈 GENERATING INSIGHTS...")
        print("="*60)
        
        if person_id:
            # Single person analysis
            self._analyze_person(person_id)
        else:
            # All personas
            for persona in self.personas:
                self._analyze_person(persona.id)
    
    def _analyze_person(self, person_id: str):
        """Analyze a single person's workday"""
        persona = next((p for p in self.personas if p.id == person_id), None)
        if not persona:
            print(f"Person {person_id} not found")
            return
        
        # Get person's workblocks
        person_blocks = [wb for wb in self.workblocks if wb.person_id == person_id]
        
        if not person_blocks:
            print(f"No WorkBlocks for {persona.name}")
            return
        
        # Calculate metrics
        total_minutes = sum(wb.duration_minutes for wb in person_blocks)
        billable_minutes = sum(wb.billable_minutes for wb in person_blocks)
        deep_work_blocks = sum(1 for wb in person_blocks if wb.is_deep_work)
        fragmented_blocks = sum(1 for wb in person_blocks if wb.is_fragmented)
        
        # Project breakdown
        project_time = {}
        for wb in person_blocks:
            if wb.project_id:
                project_time[wb.project_id] = project_time.get(wb.project_id, 0) + wb.duration_minutes
        
        print(f"\n{persona.name} ({persona.role})")
        print(f"  Total work time: {total_minutes/60:.1f} hours")
        print(f"  Billable time: {billable_minutes/60:.1f} hours ({billable_minutes/total_minutes*100:.0f}%)")
        print(f"  WorkBlocks: {len(person_blocks)} ({deep_work_blocks} deep work, {fragmented_blocks} fragmented)")
        
        if project_time:
            print(f"  Project allocation:")
            for proj_id, minutes in sorted(project_time.items(), key=lambda x: x[1], reverse=True):
                print(f"    {proj_id}: {minutes/60:.1f}h")
    
    def run_full_pipeline(self, systems: List[str] = None, demo_person: str = None):
        """
        Run the complete EI pipeline
        
        Args:
            systems: Systems to load (None = all)
            demo_person: Person ID to show detailed visualization
        """
        print("\n" + "="*60)
        print("🚀 EFFORT INTELLIGENCE SANDBOX - FULL PIPELINE")
        print("="*60)
        
        # Step 1: Load dataset
        self.load_dataset(systems)
        
        # Step 2: Normalize
        self.normalize_events()
        
        # Step 3: Segment
        self.segment_into_workblocks()
        
        # Step 4: Infer
        self.infer_projects()
        
        # Step 5: Insights
        self.generate_insights()
        
        # Step 6: Detailed visualization for one person
        if demo_person:
            print(WorkBlockVisualizer.visualize_day(self.workblocks, demo_person))
            print(self.inference_engine.generate_inference_report(
                [wb for wb in self.workblocks if wb.person_id == demo_person]
            ))
        
        print("\n" + "="*60)
        print("✅ PIPELINE COMPLETE")
        print("="*60)
        
        return {
            'raw_events': len(self.raw_events),
            'activity_events': len(self.activity_events),
            'workblocks': len(self.workblocks),
            'personas': len(self.personas)
        }
