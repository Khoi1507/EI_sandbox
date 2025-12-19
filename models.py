"""
Effort Intelligence Sandbox - Core Data Models

Canonical Data Model (CDM) for EI Pipeline

This module defines the core data structures used throughout the EI system:
- SystemType, ActivityType, WorkType: Enumerations for classification
- Person, Client, Project: Entity models
- ActivityEvent: Normalized activity primitive
- WorkBlock: Temporal segment of focused work
- InferenceResult: Project/client inference output
- DayReconstruction: Complete workday reconstruction

All models use dataclasses for immutability and type safety.

Author: Alethi
Version: 2.0 (2025 API Compliant)
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class SystemType(Enum):
    """Supported integration systems"""
    SLACK = "slack"
    GITHUB = "github"
    GITLAB = "gitlab"
    CLICKUP = "clickup"
    FIGMA = "figma"
    HUBSPOT = "hubspot"
    GOOGLE_CALENDAR = "google_calendar"
    GOOGLE_DOCS = "google_docs"
    NOTION = "notion"
    EXCEL = "excel"
    XERO = "xero"


class ActivityType(Enum):
    """Normalized activity types"""
    COMMUNICATION = "communication"
    CODE_COMMIT = "code_commit"
    CODE_REVIEW = "code_review"
    TASK_UPDATE = "task_update"
    DESIGN_WORK = "design_work"
    DOCUMENT_EDIT = "document_edit"
    MEETING = "meeting"
    CRM_UPDATE = "crm_update"
    FINANCIAL_WORK = "financial_work"
    UNKNOWN = "unknown"


class WorkType(Enum):
    """Economic classification"""
    BILLABLE_CLIENT = "billable_client"
    NON_BILLABLE_CLIENT = "non_billable_client"
    INTERNAL_OPERATIONS = "internal_operations"
    INTERNAL_COLLABORATION = "internal_collaboration"
    INTERNAL_DEVELOPMENT = "internal_development"
    BUSINESS_DEVELOPMENT = "business_development"
    LEARNING = "learning"
    REWORK = "rework"
    COORDINATION_OVERHEAD = "coordination_overhead"
    UNKNOWN = "unknown"


# Color scheme for work types (for UI visualization)
WORK_TYPE_COLORS = {
    # Billable types
    "billable_client": "#10B981",        # Green - Money/Revenue
    "non_billable_client": "#3B82F6",    # Blue - Client Work (non-revenue)
    "business_development": "#8B5CF6",   # Purple - Strategic/Growth
    "rework": "#EF4444",                 # Red - Problems/Issues
    
    # Internal types
    "internal_operations": "#F59E0B",    # Amber - Operations
    "internal_collaboration": "#06B6D4", # Cyan - Teamwork
    "internal_development": "#6366F1",   # Indigo - Building
    "learning": "#EC4899",               # Pink - Growth/Education
    "coordination_overhead": "#94A3B8",  # Slate - Administrative
    
    # Unknown
    "unknown": "#9CA3AF"                 # Gray - Uncertain
}

# Simplified color scheme for main categories (matching UI image)
BILLABLE_TYPE_COLORS = {
    "client_work": "#10B981",      # Green - $ Client Work (BILLABLE_CLIENT)
    "project_work": "#3B82F6",     # Blue - 🗂️ Project Work (NON_BILLABLE_CLIENT, INTERNAL_DEVELOPMENT)
    "strategic": "#8B5CF6",        # Purple - 📈 Strategic (BUSINESS_DEVELOPMENT)
    "rework": "#EF4444",           # Red - ⏱️ Rework (REWORK)
    "learning": "#EC4899"          # Pink - 📚 Learning (LEARNING)
}

def get_work_type_color(work_type: str) -> str:
    """Get color for a work type"""
    return WORK_TYPE_COLORS.get(work_type, "#9CA3AF")

def get_billable_category_color(work_type: str) -> str:
    """Map work type to simplified billable category color"""
    mapping = {
        "billable_client": "client_work",
        "non_billable_client": "project_work",
        "internal_development": "project_work",
        "business_development": "strategic",
        "rework": "rework",
        "learning": "learning",
        "internal_operations": "project_work",
        "internal_collaboration": "project_work",
        "coordination_overhead": "project_work",
        "unknown": "project_work"
    }
    category = mapping.get(work_type, "project_work")
    return BILLABLE_TYPE_COLORS.get(category, "#9CA3AF")


@dataclass
class Person:
    """Person entity in CDM
    
    Represents an individual team member with their role and cost information.
    
    Attributes:
        id: Unique identifier for the person
        name: Full name
        email: Email address
        role: Job role/title
        team: Optional team assignment
        cost_rate: Optional hourly cost rate for margin calculations
    """
    id: str
    name: str
    email: str
    role: str
    team: Optional[str] = None
    cost_rate: Optional[float] = None
    
    def __hash__(self) -> int:
        return hash(self.id)
    
    def __post_init__(self) -> None:
        """Validate person data after initialization"""
        if not self.id or not self.name or not self.email:
            raise ValueError("Person must have id, name, and email")
        if self.cost_rate is not None and self.cost_rate < 0:
            raise ValueError("Cost rate cannot be negative")


@dataclass
class Client:
    """Client entity in CDM
    
    Represents a client organization.
    
    Attributes:
        id: Unique identifier for the client
        name: Client organization name
        domain: Optional domain/industry
        active: Whether client is currently active
    """
    id: str
    name: str
    domain: Optional[str] = None
    active: bool = True
    
    def __hash__(self) -> int:
        return hash(self.id)
    
    def __post_init__(self) -> None:
        """Validate client data after initialization"""
        if not self.id or not self.name:
            raise ValueError("Client must have id and name")


@dataclass
class Project:
    """Project entity in CDM
    
    Represents a client project with timeline and budget.
    
    Attributes:
        id: Unique identifier for the project
        name: Project name
        client_id: Reference to client
        start_date: Optional project start date
        end_date: Optional project end date
        budget_hours: Optional budgeted hours
    """
    id: str
    name: str
    client_id: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    budget_hours: Optional[float] = None
    
    def __hash__(self) -> int:
        return hash(self.id)
    
    def __post_init__(self) -> None:
        """Validate project data after initialization"""
        if not self.id or not self.name or not self.client_id:
            raise ValueError("Project must have id, name, and client_id")
        if self.budget_hours is not None and self.budget_hours < 0:
            raise ValueError("Budget hours cannot be negative")
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date")


@dataclass
class ActivityEvent:
    """
    Normalized activity event - the core primitive of EI
    This is what raw system events get normalized into
    """
    # Identity
    id: str
    person_id: str
    
    # Temporal
    timestamp: datetime
    unix_timestamp: int
    
    # System context
    system: SystemType
    activity_type: ActivityType
    
    # Content metadata (NO actual content, just metadata)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Inference results (populated by EI pipeline)
    project_id: Optional[str] = None
    client_id: Optional[str] = None
    work_type: WorkType = WorkType.UNKNOWN
    confidence: float = 0.0
    
    # Relationships
    related_events: List[str] = field(default_factory=list)
    
    # Raw source (for debugging)
    raw_event_id: str = ""
    
    def __repr__(self) -> str:
        return f"ActivityEvent({self.person_id}, {self.system.value}, {self.activity_type.value}, {self.timestamp})"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'id': self.id,
            'person_id': self.person_id,
            'timestamp': self.timestamp.isoformat(),
            'unix_timestamp': self.unix_timestamp,
            'system': self.system.value,
            'activity_type': self.activity_type.value,
            'metadata': self.metadata,
            'project_id': self.project_id,
            'client_id': self.client_id,
            'work_type': self.work_type.value,
            'confidence': self.confidence
        }


@dataclass
class WorkBlock:
    """
    Temporal segment of focused work (20-120 minutes)
    The fundamental unit of effort reconstruction
    """
    # Identity
    id: str
    person_id: str
    
    # Temporal bounds
    start_time: datetime
    end_time: datetime
    duration_minutes: float
    
    # Constituent events
    events: List[ActivityEvent] = field(default_factory=list)
    event_count: int = 0
    
    # Dominant characteristics
    primary_system: Optional[SystemType] = None
    primary_activity: Optional[ActivityType] = None
    
    # Inference results
    project_id: Optional[str] = None
    client_id: Optional[str] = None
    work_type: WorkType = WorkType.UNKNOWN
    confidence: float = 0.0

    confidence_breakdown: Dict[str, Any] = field(default_factory=dict)
    requires_human_review: bool = False
    inference_reasoning: List[str] = field(default_factory=list)
    inference_signals_used: List[str] = field(default_factory=list)
    audit: Dict[str, Any] = field(default_factory=dict)
    
    # Work characteristics
    is_deep_work: bool = False
    is_fragmented: bool = False
    context_switches: int = 0
    systems_used: List[SystemType] = field(default_factory=list)
    
    # Economic value
    billable_minutes: float = 0.0
    
    def __repr__(self) -> str:
        return f"WorkBlock({self.person_id}, {self.duration_minutes:.0f}min, {self.event_count} events, {self.start_time.strftime('%H:%M')})"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'id': self.id,
            'person_id': self.person_id,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'duration_minutes': self.duration_minutes,
            'event_count': self.event_count,
            'primary_system': self.primary_system.value if self.primary_system else None,
            'primary_activity': self.primary_activity.value if self.primary_activity else None,
            'project_id': self.project_id,
            'client_id': self.client_id,
            'work_type': self.work_type.value,
            'confidence': self.confidence,
            'confidence_breakdown': self.confidence_breakdown,
            'requires_human_review': self.requires_human_review,
            'inference_reasoning': self.inference_reasoning,
            'inference_signals_used': self.inference_signals_used,
            'audit': self.audit,
            'is_deep_work': self.is_deep_work,
            'is_fragmented': self.is_fragmented,
            'context_switches': self.context_switches,
            'systems_used': [s.value for s in self.systems_used],
            'billable_minutes': self.billable_minutes
        }


@dataclass
class InferenceResult:
    """Result of project/client inference"""
    project_id: Optional[str]
    client_id: Optional[str]
    work_type: WorkType
    confidence: float
    reasoning: List[str] = field(default_factory=list)
    signals_used: List[str] = field(default_factory=list)
    requires_human_review: bool = False
    confidence_breakdown: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DayReconstruction:
    """
    Complete reconstruction of a person's workday
    The ultimate output of EI
    """
    person_id: str
    date: datetime
    
    # WorkBlocks
    work_blocks: List[WorkBlock] = field(default_factory=list)
    total_blocks: int = 0
    
    # Time allocation
    total_work_minutes: float = 0.0
    billable_minutes: float = 0.0
    non_billable_minutes: float = 0.0
    
    # Work patterns
    deep_work_blocks: int = 0
    fragmented_blocks: int = 0
    total_context_switches: int = 0
    
    # Client breakdown
    client_time: Dict[str, float] = field(default_factory=dict)
    project_time: Dict[str, float] = field(default_factory=dict)
    
    # Utilization
    utilization_rate: float = 0.0
    
    def __repr__(self) -> str:
        return f"DayReconstruction({self.person_id}, {self.date.date()}, {self.total_blocks} blocks, {self.total_work_minutes:.0f}min)"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'person_id': self.person_id,
            'date': self.date.date().isoformat(),
            'total_blocks': self.total_blocks,
            'total_work_minutes': self.total_work_minutes,
            'billable_minutes': self.billable_minutes,
            'non_billable_minutes': self.non_billable_minutes,
            'deep_work_blocks': self.deep_work_blocks,
            'fragmented_blocks': self.fragmented_blocks,
            'total_context_switches': self.total_context_switches,
            'utilization_rate': self.utilization_rate,
            'client_time': self.client_time,
            'project_time': self.project_time
        }
