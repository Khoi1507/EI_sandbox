"""
Enhanced Dataset Generator for EI Sandbox
Implements realistic work patterns, deep work sessions, and behavioral nuances
"""

import json
import random
import uuid
from datetime import datetime, timedelta, time
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field, asdict
from pathlib import Path
import math
import numpy as np
from enum import Enum, auto
import copy

# ============================================================================
# ENHANCED CONFIGURATION
# ============================================================================

class WorkStyle(Enum):
    DEEP_FOCUS = auto()
    COLLABORATIVE = auto()
    REACTIVE = auto()
    MIXED = auto()

class EnergyPattern(Enum):
    MORNING = auto()
    AFTERNOON = auto()
    EVENING = auto()
    CONSISTENT = auto()

@dataclass
class WorkPatternConfig:
    # Work session parameters
    min_work_block: int = 20  # minutes
    max_work_block: int = 120
    focus_work_ratio: float = 0.6  # 60% focus work, 40% collaboration
    
    # Deep work parameters
    deep_work_probability: float = 0.4
    min_deep_work_duration: int = 45
    max_deep_work_duration: int = 120
    
    # Break parameters
    break_frequency: float = 0.8  # Probability of taking a break after a work block
    short_break_duration: Tuple[int, int] = (5, 10)  # min, max in minutes
    long_break_duration: Tuple[int, int] = (15, 30)
    
    # Context switching
    context_switch_cost: Tuple[int, int] = (5, 15)  # min, max in minutes
    
    # Meeting patterns
    meeting_prep_time: Tuple[int, int] = (5, 15)
    meeting_followup_time: Tuple[int, int] = (5, 30)
    
    # Communication patterns
    response_time_urgent: Tuple[int, int] = (1, 5)  # min, max in minutes
    response_time_normal: Tuple[int, int] = (15, 120)
    response_time_low: Tuple[int, int] = (60, 480)

# ============================================================================
# ENHANCED PERSONA MODEL
# ============================================================================

@dataclass
class PersonaProfile:
    id: str
    name: str
    role: str
    email: str
    team: str
    tier: int
    
    # Work style configuration
    work_style: WorkStyle
    energy_pattern: EnergyPattern
    
    # Work hours and preferences
    core_hours: Tuple[time, time]
    preferred_work_blocks: List[Tuple[time, time]]
    
    # System preferences
    system_weights: Dict[str, float]
    
    # Project distribution
    project_weights: Dict[str, float]
    
    # Communication style
    response_style: Dict[str, float]  # urgent, normal, low priority
    
    # Deep work capacity
    deep_work_capacity: float  # 0.0 to 1.0
    meeting_tolerance: float   # 0.0 to 1.0
    
    # Energy levels throughout day (0.0 to 1.0)
    energy_levels: Dict[int, float]  # hour -> energy level

# ============================================================================
# ENHANCED EVENT GENERATOR
# ============================================================================

class EnhancedEventGenerator:
    def __init__(self, config: WorkPatternConfig):
        self.config = config
        self.current_time = None
        self.current_persona = None
        self.current_project = None
        self.current_energy = 1.0
        
    def generate_workday(self, persona: PersonaProfile, work_date: datetime) -> List[Dict]:
        """Generate a realistic workday with enhanced patterns"""
        events = []
        self.current_persona = persona
        self.current_time = self._get_start_of_day(work_date, persona.core_hours[0])
        
        # Generate work blocks
        while self.current_time.time() < persona.core_hours[1]:
            # Update energy level based on time of day
            self._update_energy_level()
            
            # Decide on work block type
            if self._should_start_deep_work():
                events.extend(self._generate_deep_work_block())
            else:
                events.extend(self._generate_standard_work_block())
            
            # Take a break
            if random.random() < self.config.break_frequency:
                events.extend(self._generate_break())
        
        return events
    
    def _generate_deep_work_block(self) -> List[Dict]:
        """Generate a deep work session with preparation and review"""
        events = []
        
        # 1. Preparation phase
        prep_time = random.randint(5, 15)
        events.extend(self._generate_focus_period("preparation", prep_time))
        
        # 2. Deep work phase
        duration = random.randint(
            self.config.min_deep_work_duration,
            self.config.max_deep_work_duration
        )
        events.extend(self._generate_focus_period("deep_work", duration))
        
        # 3. Review and note-taking
        review_time = random.randint(5, 10)
        events.extend(self._generate_focus_period("review", review_time))
        
        return events
    
    def _generate_standard_work_block(self) -> List[Dict]:
        """Generate a standard work block with mixed activities"""
        events = []
        duration = random.randint(
            self.config.min_work_block,
            self.config.max_work_block
        )
        
        # Simulate task switching within the block
        remaining_time = duration
        while remaining_time > 0:
            task_duration = min(random.randint(5, 30), remaining_time)
            task_type = self._select_task_type()
            events.extend(self._generate_activity(task_type, task_duration))
            remaining_time -= task_duration
            
            # Add context switch time if switching tasks
            if remaining_time > 0:
                switch_time = random.randint(*self.config.context_switch_cost)
                events.extend(self._generate_context_switch(switch_time))
                remaining_time -= switch_time
        
        return events
    
    def _generate_meeting(self, duration: int) -> List[Dict]:
        """Generate a meeting with preparation and follow-up"""
        events = []
        
        # 1. Preparation
        prep_time = random.randint(*self.config.meeting_prep_time)
        events.extend(self._generate_activity("meeting_prep", prep_time))
        
        # 2. Meeting
        events.extend(self._generate_activity("meeting", duration))
        
        # 3. Follow-up
        followup_time = random.randint(*self.config.meeting_followup_time)
        events.extend(self._generate_activity("meeting_followup", followup_time))
        
        return events
    
    # Helper methods for event generation
    def _generate_activity(self, activity_type: str, duration: int) -> List[Dict]:
        """Generate a generic activity event"""
        start_time = self.current_time
        end_time = start_time + timedelta(minutes=duration)
        self.current_time = end_time
        
        return [{
            "timestamp": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration_minutes": duration,
            "activity_type": activity_type,
            "persona_id": self.current_persona.id,
            "project_id": self.current_project,
            "energy_level": self.current_energy,
            "metadata": {
                "focus_level": self._calculate_focus_level(activity_type)
            }
        }]
    
    def _calculate_focus_level(self, activity_type: str) -> float:
        """Calculate focus level based on activity type and current energy"""
        focus_weights = {
            "deep_work": 0.9,
            "focused_work": 0.8,
            "meeting": 0.5,
            "communication": 0.4,
            "break": 0.1,
            "context_switch": 0.2
        }
        base_focus = focus_weights.get(activity_type, 0.5)
        return min(1.0, base_focus * self.current_energy)
    
    def _update_energy_level(self):
        """Update energy level based on time of day and work patterns"""
        hour = self.current_time.hour
        self.current_energy = self.current_persona.energy_levels.get(hour, 0.7)
        
        # Add some random variation
        self.current_energy *= random.uniform(0.9, 1.1)
        self.current_energy = max(0.1, min(1.0, self.current_energy))
    
    def _should_start_deep_work(self) -> bool:
        """Determine if we should start a deep work session"""
        if random.random() > self.config.deep_work_probability:
            return False
            
        # Check if we have enough time left in the workday
        time_remaining = self._get_remaining_work_time()
        return time_remaining >= self.config.min_deep_work_duration
    
    # ... (additional helper methods for time calculations and event generation)
    
    def _get_start_of_day(self, date: datetime, start_time: time) -> datetime:
        """Get datetime for the start of the workday"""
        return datetime.combine(date.date(), start_time)
    
    def _get_remaining_work_time(self) -> int:
        """Calculate remaining work time in minutes"""
        end_of_day = datetime.combine(
            self.current_time.date(),
            self.current_persona.core_hours[1]
        )
        remaining = (end_of_day - self.current_time).total_seconds() / 60
        return max(0, int(remaining))

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    # Example usage
    config = WorkPatternConfig()
    generator = EnhancedEventGenerator(config)
    
    # Example persona
    persona = PersonaProfile(
        id="dev_001",
        name="Alex Developer",
        role="Senior Developer",
        email="alex@example.com",
        team="Engineering",
        tier=1,
        work_style=WorkStyle.DEEP_FOCUS,
        energy_pattern=EnergyPattern.MORNING,
        core_hours=(time(9, 0), time(17, 0)),
        preferred_work_blocks=[(time(9, 0), time(12, 0)), (time(13, 0), time(16, 0))],
        system_weights={"vscode": 0.4, "terminal": 0.3, "browser": 0.3},
        project_weights={"project_a": 0.7, "project_b": 0.3},
        response_style={"urgent": 0.1, "normal": 0.6, "low": 0.3},
        deep_work_capacity=0.7,
        meeting_tolerance=0.3,
        energy_levels={
            9: 0.8, 10: 0.9, 11: 0.95,  # Morning peak
            12: 0.7, 13: 0.6, 14: 0.7,   # Post-lunch dip
            15: 0.8, 16: 0.7, 17: 0.6    # Afternoon
        }
    )
    
    # Generate a workday
    work_date = datetime(2025, 1, 15)
    events = generator.generate_workday(persona, work_date)
    
    # Save to file
    output_file = Path("enhanced_workday_events.json")
    with open(output_file, 'w') as f:
        json.dump(events, f, indent=2)
    
    print(f"Generated {len(events)} events for {persona.name} on {work_date.date()}")
    print(f"Saved to: {output_file.absolute()}")

if __name__ == "__main__":
    main()
