"""
WorkBlock Temporal Segmentation Engine
Reconstructs continuous work sessions from discrete activity events
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional
from collections import Counter
import uuid

from models import ActivityEvent, WorkBlock, SystemType, ActivityType, WorkType


class WorkBlockEngine:
    """
    Temporal segmentation engine that groups ActivityEvents into WorkBlocks
    
    Core algorithm:
    1. Sort events by timestamp
    2. Detect session boundaries (gaps > threshold)
    3. Group events into blocks
    4. Classify block characteristics
    """
    
    def __init__(
        self,
        min_block_minutes: int = 20,
        max_block_minutes: int = 120,
        session_gap_minutes: int = 25,  # IMPROVED: More realistic (was 15)
        deep_work_threshold_minutes: int = 30  # IMPROVED: More achievable (was 45)
    ):
        self.min_block_minutes = min_block_minutes
        self.max_block_minutes = max_block_minutes
        self.session_gap_minutes = session_gap_minutes
        self.deep_work_threshold_minutes = deep_work_threshold_minutes
    
    def segment_into_workblocks(
        self,
        events: List[ActivityEvent],
        person_id: str
    ) -> List[WorkBlock]:
        """
        Main segmentation algorithm
        Groups events into WorkBlocks based on temporal proximity
        """
        if not events:
            return []
        
        # Sort by timestamp
        sorted_events = sorted(events, key=lambda e: e.timestamp)
        
        # Filter to specific person
        person_events = [e for e in sorted_events if e.person_id == person_id]
        
        if not person_events:
            return []
        
        workblocks = []
        current_block_events = []
        block_start_time = None
        
        for i, event in enumerate(person_events):
            if not current_block_events:
                # Start new block
                current_block_events = [event]
                block_start_time = event.timestamp
            else:
                # Check time gap from last event
                last_event = current_block_events[-1]
                time_gap = (event.timestamp - last_event.timestamp).total_seconds() / 60
                
                # IMPROVED: Context-aware session gap
                # If same project, allow longer gaps (people take breaks but continue same work)
                gap_threshold = self.session_gap_minutes
                if hasattr(last_event, 'project_id') and hasattr(event, 'project_id'):
                    if last_event.project_id and event.project_id == last_event.project_id:
                        gap_threshold = 40  # Extended tolerance for same project
                
                # Check if we should end current block
                should_end_block = (
                    time_gap > gap_threshold or
                    len(current_block_events) > 0 and 
                    (event.timestamp - block_start_time).total_seconds() / 60 > self.max_block_minutes
                )
                
                if should_end_block:
                    # Create WorkBlock from current events
                    if len(current_block_events) > 0:
                        block = self._create_workblock(
                            current_block_events,
                            person_id,
                            block_start_time
                        )
                        if block:
                            workblocks.append(block)
                    
                    # Start new block
                    current_block_events = [event]
                    block_start_time = event.timestamp
                else:
                    # Add to current block
                    current_block_events.append(event)
        
        # Create final block
        if current_block_events:
            block = self._create_workblock(
                current_block_events,
                person_id,
                block_start_time
            )
            if block:
                workblocks.append(block)
        
        return workblocks
    
    def _create_workblock(
        self,
        events: List[ActivityEvent],
        person_id: str,
        start_time: datetime
    ) -> Optional[WorkBlock]:
        """Create a WorkBlock from a list of events"""
        if not events:
            return None
        
        # Calculate temporal bounds
        end_time = events[-1].timestamp
        duration_minutes = (end_time - start_time).total_seconds() / 60
        
        # Filter out very short blocks
        if duration_minutes < self.min_block_minutes:
            return None
        
        # Analyze block characteristics
        systems_used = [e.system for e in events]
        activities = [e.activity_type for e in events]
        
        system_counter = Counter(systems_used)
        activity_counter = Counter(activities)
        
        primary_system = system_counter.most_common(1)[0][0] if system_counter else None
        primary_activity = activity_counter.most_common(1)[0][0] if activity_counter else None
        
        # IMPROVED: Distinguish productive vs disruptive context switches
        total_switches = 0
        disruptive_switches = 0
        
        for i in range(1, len(events)):
            if events[i].system != events[i-1].system:
                total_switches += 1
                
                # Check if switch is disruptive (different projects)
                if (hasattr(events[i], 'project_id') and hasattr(events[i-1], 'project_id') and
                    events[i].project_id and events[i-1].project_id and
                    events[i].project_id != events[i-1].project_id):
                    disruptive_switches += 1
        
        context_switches = total_switches
        
        # Calculate primary activity percentage
        activity_counter = Counter(activities)
        primary_activity_count = activity_counter.most_common(1)[0][1] if activity_counter else 0
        primary_activity_percentage = primary_activity_count / len(events) if events else 0
        
        # Calculate switches per hour
        switches_per_hour = (context_switches / duration_minutes * 60) if duration_minutes > 0 else 0
        
        # IMPROVED: More realistic deep work criteria
        is_deep_work = (
            duration_minutes >= self.deep_work_threshold_minutes and
            context_switches <= 8 and  # IMPROVED: Allow more tool switching (was 2)
            len(set(systems_used)) <= 4 and  # IMPROVED: Realistic multi-tool work (was 2)
            primary_activity_percentage > 0.6  # NEW: 60% focused on one activity
        )
        
        # IMPROVED: More realistic fragmentation criteria
        # Check for sustained focus periods
        has_sustained_focus = any(
            sum(1 for e in events[i:i+5] if e.system == events[i].system) >= 4
            for i in range(len(events) - 4)
        ) if len(events) >= 5 else False
        
        is_fragmented = (
            switches_per_hour > 20 and  # IMPROVED: More than 1 switch every 3 min
            len(set(systems_used)) > 6 and  # IMPROVED: Excessive tool hopping (was 4)
            not has_sustained_focus  # NEW: No sustained focus on any system
        ) or disruptive_switches > 5  # NEW: Too many cross-project switches
        
        # Create WorkBlock
        block = WorkBlock(
            id=f"wb_{person_id}_{start_time.strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}",
            person_id=person_id,
            start_time=start_time,
            end_time=end_time,
            duration_minutes=duration_minutes,
            events=events,
            event_count=len(events),
            primary_system=primary_system,
            primary_activity=primary_activity,
            is_deep_work=is_deep_work,
            is_fragmented=is_fragmented,
            context_switches=context_switches,
            systems_used=list(set(systems_used))
        )
        
        return block
    
    def analyze_workday(
        self,
        workblocks: List[WorkBlock],
        person_id: str
    ) -> Dict:
        """Analyze a person's workday from their WorkBlocks"""
        person_blocks = [wb for wb in workblocks if wb.person_id == person_id]
        
        if not person_blocks:
            return {
                'person_id': person_id,
                'total_blocks': 0,
                'total_work_minutes': 0,
                'deep_work_blocks': 0,
                'fragmented_blocks': 0,
                'total_context_switches': 0,
                'systems_breakdown': {},
                'activities_breakdown': {},
                'meeting_load': {}
            }
        
        # Calculate metrics
        total_work_minutes = sum(wb.duration_minutes for wb in person_blocks)
        deep_work_blocks = sum(1 for wb in person_blocks if wb.is_deep_work)
        fragmented_blocks = sum(1 for wb in person_blocks if wb.is_fragmented)
        total_context_switches = sum(wb.context_switches for wb in person_blocks)
        
        # System breakdown
        all_systems = []
        for wb in person_blocks:
            all_systems.extend(wb.systems_used)
        systems_breakdown = dict(Counter(all_systems))
        
        # Activity breakdown
        all_activities = []
        for wb in person_blocks:
            for event in wb.events:
                all_activities.append(event.activity_type)
        activities_breakdown = dict(Counter(all_activities))
        
        # NEW: Meeting load analysis
        meeting_load = self._analyze_meeting_load(person_blocks, total_work_minutes)
        
        return {
            'person_id': person_id,
            'total_blocks': len(person_blocks),
            'total_work_minutes': total_work_minutes,
            'deep_work_blocks': deep_work_blocks,
            'fragmented_blocks': fragmented_blocks,
            'total_context_switches': total_context_switches,
            'avg_block_duration': total_work_minutes / len(person_blocks) if person_blocks else 0,
            'systems_breakdown': {str(k.value): v for k, v in systems_breakdown.items()},
            'activities_breakdown': {str(k.value): v for k, v in activities_breakdown.items()},
            'deep_work_percentage': (deep_work_blocks / len(person_blocks) * 100) if person_blocks else 0,
            'fragmentation_rate': (total_context_switches / len(person_blocks)) if person_blocks else 0,
            'meeting_load': meeting_load  # NEW
        }
    
    def _analyze_meeting_load(self, person_blocks: List[WorkBlock], total_work_minutes: float) -> Dict:
        """
        NEW: Analyze meeting burden on productivity
        Critical for C-suite to see coordination overhead
        """
        from models import ActivityType
        
        # Find meeting blocks
        meeting_blocks = [
            wb for wb in person_blocks 
            if wb.primary_activity == ActivityType.MEETING
        ]
        
        total_meeting_minutes = sum(wb.duration_minutes for wb in meeting_blocks)
        meeting_percentage = (total_meeting_minutes / total_work_minutes * 100) if total_work_minutes > 0 else 0
        
        # Classify meeting load
        if meeting_percentage > 40:
            status = 'OVERLOADED'
            recommendation = 'Critical: Reduce meeting load to preserve deep work time'
        elif meeting_percentage > 25:
            status = 'HIGH'
            recommendation = 'Consider reducing meeting frequency'
        elif meeting_percentage > 15:
            status = 'MODERATE'
            recommendation = 'Healthy meeting balance'
        else:
            status = 'LOW'
            recommendation = 'Good focus time available'
        
        return {
            'status': status,
            'meeting_percentage': round(meeting_percentage, 1),
            'meeting_minutes': round(total_meeting_minutes, 1),
            'meeting_blocks': len(meeting_blocks),
            'recommendation': recommendation
        }


class WorkBlockVisualizer:
    """Simple text-based visualization of WorkBlocks"""
    
    @staticmethod
    def visualize_day(workblocks: List[WorkBlock], person_id: str, target_date: str = None) -> str:
        """Create a timeline visualization of a person's workday
        
        Args:
            workblocks: List of all WorkBlocks
            person_id: Person to visualize
            target_date: Optional date string (YYYY-MM-DD) to filter to single day.
                        If None, shows all days grouped by date.
        """
        from collections import defaultdict
        
        person_blocks = sorted(
            [wb for wb in workblocks if wb.person_id == person_id],
            key=lambda wb: wb.start_time
        )
        
        if not person_blocks:
            return f"No WorkBlocks found for {person_id}"
        
        # Group blocks by date
        blocks_by_date = defaultdict(list)
        for wb in person_blocks:
            blocks_by_date[wb.start_time.date()].append(wb)
        
        # Filter to target date if specified
        if target_date:
            from datetime import datetime
            target = datetime.strptime(target_date, '%Y-%m-%d').date()
            if target not in blocks_by_date:
                return f"No WorkBlocks found for {person_id} on {target_date}"
            blocks_by_date = {target: blocks_by_date[target]}
        
        lines = []
        lines.append(f"\n{'='*80}")
        lines.append(f"WorkDay Reconstruction: {person_id}")
        lines.append(f"Period: {min(blocks_by_date.keys())} to {max(blocks_by_date.keys())} ({len(blocks_by_date)} days)")
        lines.append(f"{'='*80}")
        
        block_num = 0
        for date in sorted(blocks_by_date.keys()):
            day_blocks = blocks_by_date[date]
            day_minutes = sum(wb.duration_minutes for wb in day_blocks)
            
            lines.append(f"\n📅 {date} ({len(day_blocks)} blocks, {day_minutes:.0f} min)")
            lines.append("-" * 60)
            
            for wb in day_blocks:
                block_num += 1
                # Block header
                deep_work_marker = "🔥 DEEP" if wb.is_deep_work else ""
                fragmented_marker = "⚠️ FRAG" if wb.is_fragmented else ""
                rework_marker = "🔄 REWORK" if wb.work_type.value == 'rework' else ""
                markers = " ".join(filter(None, [deep_work_marker, fragmented_marker, rework_marker]))
                
                lines.append(f"  [{wb.start_time.strftime('%H:%M')}-{wb.end_time.strftime('%H:%M')}] "
                            f"{wb.duration_minutes:.0f}min | {wb.primary_system.value if wb.primary_system else 'N/A'} "
                            f"| {wb.event_count} events {markers}")
                
                if wb.project_id:
                    lines.append(f"    → {wb.project_id} ({wb.work_type.value}) {wb.confidence:.0%} conf")
        
        # Summary
        total_minutes = sum(wb.duration_minutes for wb in person_blocks)
        deep_work_count = sum(1 for wb in person_blocks if wb.is_deep_work)
        
        lines.append(f"\n{'='*80}")
        lines.append(f"Summary: {len(person_blocks)} blocks | {total_minutes:.0f} min total | "
                    f"{deep_work_count} deep work | {len(blocks_by_date)} days")
        lines.append(f"{'='*80}\n")
        
        return "\n".join(lines)
