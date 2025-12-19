"""
Expanded Dataset Generator for EI Sandbox
Generates 15,000+ events across 4 weeks for 15 personas

Run: python generate_expanded_dataset.py
"""

import json
import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
import os

from parsers import ParserFactory

# ============================================================================
# CONFIGURATION
# ============================================================================

BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "dataset_expanded"
CURRENT_DIR = BASE_DIR / "dataset_by_system"

# Date range: 4 weeks in January 2025
START_DATE = datetime(2025, 1, 6)  # Monday
END_DATE = datetime(2025, 1, 31)   # Friday

# Week themes
WEEK_THEMES = {
    1: "normal",      # Jan 6-10: Baseline
    2: "sprint",      # Jan 13-17: Deadline pressure
    3: "crisis",      # Jan 20-24: Client issues, rework
    4: "month_end",   # Jan 27-31: Finance heavy
}

# ============================================================================
# METADATA DEFINITIONS
# ============================================================================

PERSONAS = {
    # Tier 1: Core Developers & Consultants (90% of team - the actual workers)
    "marcus_dev_001": {
        "name": "Marcus Rodriguez",
        "email": "marcus@alethi.io",
        "role": "Senior Full-Stack Developer",
        "team": "Engineering",
        "tier": 1,
        "events_per_day": (80, 120),
        "working_hours": (9, 18),
        "systems": {"github": 0.40, "slack": 0.30, "clickup": 0.15, "google_docs": 0.10, "gitlab": 0.05},
        "projects": {"client_a_ecommerce": 0.35, "client_b_crm": 0.30, "client_c_mobile": 0.25, "internal_tools": 0.10},
        "deep_work_prone": True,
        "meeting_load": "low",
    },
    "alex_dev_002": {
        "name": "Alex Kim",
        "email": "alex@alethi.io",
        "role": "Full-Stack Developer",
        "team": "Engineering",
        "tier": 1,
        "events_per_day": (70, 100),
        "working_hours": (9, 18),
        "systems": {"github": 0.45, "slack": 0.30, "clickup": 0.20, "google_docs": 0.05},
        "projects": {"client_d_analytics": 0.40, "client_e_portal": 0.35, "client_a_ecommerce": 0.15, "learning": 0.10},
        "deep_work_prone": True,
        "meeting_load": "low",
    },
    "sarah_dev_003": {
        "name": "Sarah Chen",
        "email": "sarah@alethi.io",
        "role": "Backend Developer",
        "team": "Engineering",
        "tier": 1,
        "events_per_day": (75, 110),
        "working_hours": (8, 17),
        "systems": {"github": 0.50, "slack": 0.25, "clickup": 0.15, "google_docs": 0.10},
        "projects": {"client_b_crm": 0.45, "client_f_api": 0.35, "infrastructure": 0.20},
        "deep_work_prone": True,
        "meeting_load": "low",
    },
    "david_dev_004": {
        "name": "David Chen",
        "email": "david@alethi.io",
        "role": "Frontend Developer",
        "team": "Engineering",
        "tier": 1,
        "events_per_day": (70, 95),
        "working_hours": (9, 18),
        "systems": {"github": 0.40, "figma": 0.20, "slack": 0.25, "clickup": 0.10, "notion": 0.05},
        "projects": {"client_c_mobile": 0.40, "client_d_analytics": 0.35, "client_g_dashboard": 0.25},
        "deep_work_prone": True,
        "meeting_load": "low",
    },
    "emma_ux_005": {
        "name": "Emma Thompson",
        "email": "emma@alethi.io",
        "role": "UX/UI Designer",
        "team": "Design",
        "tier": 1,
        "events_per_day": (60, 90),
        "working_hours": (9, 17),
        "systems": {"figma": 0.50, "slack": 0.25, "clickup": 0.15, "notion": 0.10},
        "projects": {"client_a_ecommerce": 0.30, "client_e_portal": 0.30, "client_g_dashboard": 0.25, "client_c_mobile": 0.15},
        "deep_work_prone": True,
        "meeting_load": "medium",
    },
    "lisa_designer_006": {
        "name": "Lisa Park",
        "email": "lisa@alethi.io",
        "role": "Product Designer",
        "team": "Design",
        "tier": 1,
        "events_per_day": (55, 85),
        "working_hours": (9, 17),
        "systems": {"figma": 0.45, "slack": 0.25, "clickup": 0.15, "google_docs": 0.10, "notion": 0.05},
        "projects": {"client_b_crm": 0.35, "client_d_analytics": 0.30, "client_f_api": 0.25, "internal_tools": 0.10},
        "deep_work_prone": True,
        "meeting_load": "low",
    },
    "tom_dev_007": {
        "name": "Tom Baker",
        "email": "tom@alethi.io",
        "role": "Full-Stack Developer",
        "team": "Engineering",
        "tier": 1,
        "events_per_day": (65, 95),
        "working_hours": (9, 18),
        "systems": {"github": 0.40, "slack": 0.30, "clickup": 0.20, "google_docs": 0.10},
        "projects": {"client_e_portal": 0.40, "client_g_dashboard": 0.35, "client_a_ecommerce": 0.25},
        "deep_work_prone": True,
        "meeting_load": "low",
    },
    "jennifer_consultant_008": {
        "name": "Jennifer Wu",
        "email": "jennifer@alethi.io",
        "role": "Technical Consultant",
        "team": "Consulting",
        "tier": 1,
        "events_per_day": (50, 75),
        "working_hours": (9, 17),
        "systems": {"slack": 0.35, "google_docs": 0.30, "clickup": 0.20, "notion": 0.15},
        "projects": {"client_f_api": 0.45, "client_b_crm": 0.30, "consulting": 0.25},
        "deep_work_prone": True,
        "meeting_load": "medium",
    },
    "michael_consultant_009": {
        "name": "Michael Brown",
        "email": "michael@alethi.io",
        "role": "Business Analyst",
        "team": "Consulting",
        "tier": 1,
        "events_per_day": (55, 80),
        "working_hours": (9, 18),
        "systems": {"clickup": 0.30, "google_docs": 0.30, "slack": 0.25, "excel": 0.15},
        "projects": {"client_d_analytics": 0.40, "client_e_portal": 0.35, "client_g_dashboard": 0.25},
        "deep_work_prone": False,
        "meeting_load": "medium",
    },
    "rachel_dev_010": {
        "name": "Rachel Green",
        "email": "rachel@alethi.io",
        "role": "DevOps Engineer",
        "team": "Engineering",
        "tier": 1,
        "events_per_day": (60, 85),
        "working_hours": (8, 17),
        "systems": {"github": 0.35, "gitlab": 0.25, "slack": 0.25, "clickup": 0.10, "notion": 0.05},
        "projects": {"infrastructure": 0.60, "client_a_ecommerce": 0.15, "client_b_crm": 0.15, "client_f_api": 0.10},
        "deep_work_prone": True,
        "meeting_load": "low",
        "after_hours_prone": True,
    },
    "chris_dev_011": {
        "name": "Chris Martinez",
        "email": "chris@alethi.io",
        "role": "Junior Developer",
        "team": "Engineering",
        "tier": 1,
        "events_per_day": (60, 85),
        "working_hours": (9, 17),
        "systems": {"github": 0.40, "slack": 0.30, "clickup": 0.20, "google_docs": 0.10},
        "projects": {"client_c_mobile": 0.35, "client_g_dashboard": 0.30, "internal_tools": 0.20, "learning": 0.15},
        "deep_work_prone": False,
        "meeting_load": "low",
    },
    "michelle_qa_012": {
        "name": "Michelle Lee",
        "email": "michelle@alethi.io",
        "role": "QA Engineer",
        "team": "Engineering",
        "tier": 1,
        "events_per_day": (55, 75),
        "working_hours": (9, 18),
        "systems": {"clickup": 0.35, "github": 0.25, "slack": 0.25, "google_docs": 0.10, "notion": 0.05},
        "projects": {"client_a_ecommerce": 0.30, "client_d_analytics": 0.30, "client_e_portal": 0.25, "client_c_mobile": 0.15},
        "deep_work_prone": False,
        "meeting_load": "medium",
    },
    "kevin_consultant_013": {
        "name": "Kevin Zhang",
        "email": "kevin@alethi.io",
        "role": "Data Consultant",
        "team": "Consulting",
        "tier": 1,
        "events_per_day": (50, 70),
        "working_hours": (9, 17),
        "systems": {"google_docs": 0.35, "excel": 0.25, "slack": 0.20, "clickup": 0.15, "notion": 0.05},
        "projects": {"client_d_analytics": 0.50, "client_f_api": 0.30, "client_b_crm": 0.20},
        "deep_work_prone": True,
        "meeting_load": "low",
    },
    
    # Tier 2: Management & Support (10% of team)
    "james_pm_014": {
        "name": "James Wilson",
        "email": "james@alethi.io",
        "role": "Project Manager",
        "team": "Delivery",
        "tier": 2,
        "events_per_day": (90, 130),
        "working_hours": (8, 18),
        "systems": {"slack": 0.35, "clickup": 0.30, "google_calendar": 0.20, "google_docs": 0.15},
        "projects": {"client_a_ecommerce": 0.20, "client_b_crm": 0.20, "client_c_mobile": 0.20, "client_d_analytics": 0.20, "internal_ops": 0.20},
        "deep_work_prone": False,
        "meeting_load": "high",
    },
    "amy_ops_015": {
        "name": "Amy Johnson",
        "email": "amy@alethi.io",
        "role": "Operations Manager",
        "team": "Operations",
        "tier": 2,
        "events_per_day": (50, 75),
        "working_hours": (9, 17),
        "systems": {"slack": 0.30, "clickup": 0.25, "google_calendar": 0.20, "excel": 0.15, "xero": 0.10},
        "projects": {"internal_ops": 0.60, "all_clients_billing": 0.30, "infrastructure": 0.10},
        "deep_work_prone": False,
        "meeting_load": "medium",
    },
}

# ============================================
# REALISTIC WORK TYPE DISTRIBUTIONS
# Based on actual knowledge firm patterns
# ============================================

# Role-based work type profiles (realistic for consulting/agency)
ROLE_WORK_PROFILES = {
    # MAKERS - High billable, high deep work, low meetings
    "developer": {
        "BILLABLE_CLIENT": 0.55,
        "NON_BILLABLE_CLIENT": 0.10,
        "BUSINESS_DEVELOPMENT": 0.02,
        "REWORK": 0.08,
        "INTERNAL_OPERATIONS": 0.05,
        "COORDINATION_OVERHEAD": 0.15,  # 15% meetings (standups, reviews)
        "LEARNING": 0.05,
    },
    "designer": {
        "BILLABLE_CLIENT": 0.50,
        "NON_BILLABLE_CLIENT": 0.15,
        "BUSINESS_DEVELOPMENT": 0.03,
        "REWORK": 0.10,  # Design revisions common
        "INTERNAL_OPERATIONS": 0.05,
        "COORDINATION_OVERHEAD": 0.12,
        "LEARNING": 0.05,
    },
    
    # MANAGERS - Balanced billable, high meetings, low deep work
    "project_manager": {
        "BILLABLE_CLIENT": 0.30,
        "NON_BILLABLE_CLIENT": 0.15,
        "BUSINESS_DEVELOPMENT": 0.05,
        "REWORK": 0.05,
        "INTERNAL_OPERATIONS": 0.10,
        "COORDINATION_OVERHEAD": 0.30,  # 30% meetings (client calls, standups, planning)
        "LEARNING": 0.05,
    },
    "account_manager": {
        "BILLABLE_CLIENT": 0.25,
        "NON_BILLABLE_CLIENT": 0.20,
        "BUSINESS_DEVELOPMENT": 0.15,  # High BD for account growth
        "REWORK": 0.03,
        "INTERNAL_OPERATIONS": 0.07,
        "COORDINATION_OVERHEAD": 0.25,
        "LEARNING": 0.05,
    },
    
    # STRATEGISTS - Medium billable, high strategic, high meetings
    "strategist": {
        "BILLABLE_CLIENT": 0.35,
        "NON_BILLABLE_CLIENT": 0.15,
        "BUSINESS_DEVELOPMENT": 0.20,  # High strategic work
        "REWORK": 0.03,
        "INTERNAL_OPERATIONS": 0.05,
        "COORDINATION_OVERHEAD": 0.17,
        "LEARNING": 0.05,
    },
    
    # EXECUTIVES - Low billable, very high meetings, high strategic
    "executive": {
        "BILLABLE_CLIENT": 0.15,
        "NON_BILLABLE_CLIENT": 0.10,
        "BUSINESS_DEVELOPMENT": 0.25,  # Very high strategic/BD
        "REWORK": 0.02,
        "INTERNAL_OPERATIONS": 0.08,
        "COORDINATION_OVERHEAD": 0.35,  # 35% meetings (leadership, client, strategy)
        "LEARNING": 0.05,
    },
    
    # OPERATIONS - Low billable, high internal ops, medium meetings
    "operations": {
        "BILLABLE_CLIENT": 0.10,
        "NON_BILLABLE_CLIENT": 0.05,
        "BUSINESS_DEVELOPMENT": 0.02,
        "REWORK": 0.03,
        "INTERNAL_OPERATIONS": 0.50,  # High ops work
        "COORDINATION_OVERHEAD": 0.25,
        "LEARNING": 0.05,
    },
    
    # FINANCE - Very low billable, very high internal ops
    "finance": {
        "BILLABLE_CLIENT": 0.05,
        "NON_BILLABLE_CLIENT": 0.05,
        "BUSINESS_DEVELOPMENT": 0.01,
        "REWORK": 0.02,
        "INTERNAL_OPERATIONS": 0.65,  # Very high ops (invoicing, reporting, budgets)
        "COORDINATION_OVERHEAD": 0.17,
        "LEARNING": 0.05,
    },
}

# Map persona roles to profiles
PERSONA_ROLE_MAP = {
    "marcus_dev_001": "developer",
    "alex_dev_002": "developer",
    "sarah_dev_003": "developer",
    "david_dev_004": "developer",
    "emma_ux_005": "designer",
    "lisa_designer_006": "designer",
    "tom_dev_007": "developer",
    "jennifer_consultant_008": "strategist",
    "michael_consultant_009": "strategist",
    "rachel_dev_010": "developer",
    "chris_dev_011": "developer",
    "michelle_qa_012": "developer",  # QA engineer
    "kevin_consultant_013": "strategist",
    "james_pm_014": "project_manager",
    "amy_ops_015": "operations",
}

def assign_work_type(project_id: str, client_id: str, person_id: str = None, is_rework: bool = False, is_meeting: bool = False, system: str = None, week_theme: str = "normal") -> str:
    """Assign work type based on role, context, and week theme - REALISTIC for knowledge firms"""
    
    # Override for explicit rework (BILLABLE but flagged)
    if is_rework:
        return "REWORK"
    
    # Override for meetings/coordination (NON-BILLABLE)
    if is_meeting or (system and system in ["google_calendar", "zoom"]):
        return "COORDINATION_OVERHEAD"
    
    # Get role-based profile
    role = PERSONA_ROLE_MAP.get(person_id, "developer")
    profile = ROLE_WORK_PROFILES.get(role, ROLE_WORK_PROFILES["developer"])
    
    # Adjust for week theme
    adjusted_profile = profile.copy()
    if week_theme == "crisis":
        # Crisis week: +10% rework, -10% billable
        adjusted_profile["REWORK"] = min(0.20, profile["REWORK"] + 0.10)
        adjusted_profile["BILLABLE_CLIENT"] = max(0.05, profile["BILLABLE_CLIENT"] - 0.10)
    elif week_theme == "sprint":
        # Sprint week: +5% billable, -5% meetings
        adjusted_profile["BILLABLE_CLIENT"] = min(0.70, profile["BILLABLE_CLIENT"] + 0.05)
        adjusted_profile["COORDINATION_OVERHEAD"] = max(0.05, profile["COORDINATION_OVERHEAD"] - 0.05)
    elif week_theme == "month_end":
        # Month end: +10% internal ops (for finance/ops roles)
        if role in ["finance", "operations"]:
            adjusted_profile["INTERNAL_OPERATIONS"] = min(0.75, profile["INTERNAL_OPERATIONS"] + 0.10)
            adjusted_profile["BILLABLE_CLIENT"] = max(0.02, profile["BILLABLE_CLIENT"] - 0.05)
    
    # Client work - use role profile
    if client_id and client_id != "internal":
        rand = random.random()
        cumulative = 0
        for work_type in ["BILLABLE_CLIENT", "NON_BILLABLE_CLIENT", "BUSINESS_DEVELOPMENT"]:
            cumulative += adjusted_profile[work_type]
            if rand < cumulative:
                return work_type
        return "BILLABLE_CLIENT"
    
    # Internal work - use role profile
    internal_types = ["INTERNAL_OPERATIONS", "COORDINATION_OVERHEAD", "LEARNING"]
    rand = random.random()
    cumulative = 0
    for work_type in internal_types:
        cumulative += adjusted_profile[work_type]
        if rand < cumulative:
            return work_type
    
    return "INTERNAL_OPERATIONS"

CLIENTS = {
    "client_a": {"name": "RetailCo", "domain": "E-commerce", "status": "active", "bill_rate": 175},
    "client_b": {"name": "SalesPro Inc", "domain": "SaaS/CRM", "status": "active", "bill_rate": 200},
    "client_c": {"name": "HealthTech Solutions", "domain": "Healthcare", "status": "active", "bill_rate": 225},
    "client_d": {"name": "DataViz Corp", "domain": "Analytics", "status": "active", "bill_rate": 190},
    "client_e": {"name": "FinServe Group", "domain": "FinTech", "status": "active", "bill_rate": 210},
    "client_f": {"name": "LogiTech Systems", "domain": "Logistics", "status": "active", "bill_rate": 180},
    "client_g": {"name": "MediaStream", "domain": "Media/Entertainment", "status": "active", "bill_rate": 165},
    "internal": {"name": "Internal", "domain": "N/A", "status": "always", "bill_rate": 0},
}

PROJECTS = {
    # Client A - RetailCo (E-commerce)
    "client_a_ecommerce": {
        "name": "E-commerce Platform", 
        "client_id": "client_a", 
        "status": "active", 
        "budget_hours": 600,
        "repo_aliases": [
            "client-a-ecommerce",      # Primary
            "retailco-shop-v2",        # Rebrand
            "ecom-platform",           # Shorthand
            "legacy-shop-system",      # Legacy
            "shop-frontend",           # Microservice split
            "shop-backend-api",        # Microservice split
            "ecommerce-monorepo"       # Consolidated
        ]
    },
    
    # Client B - SalesPro Inc (CRM)
    "client_b_crm": {
        "name": "CRM System", 
        "client_id": "client_b", 
        "status": "active", 
        "budget_hours": 500,
        "repo_aliases": [
            "client-b-crm",            # Primary
            "salespro-crm-v3",         # Version
            "crm-backend",             # Split
            "customer-mgmt-system",    # Descriptive
            "crm-frontend-app",        # Microservice split
            "crm-api-gateway",         # API layer
            "salespro-platform"        # Rebrand
        ]
    },
    
    # Client C - HealthTech (Healthcare)
    "client_c_mobile": {
        "name": "Patient Mobile App", 
        "client_id": "client_c", 
        "status": "active", 
        "budget_hours": 450,
        "repo_aliases": [
            "client-c-mobile",         # Primary
            "healthtech-app",          # Shorthand
            "patient-portal-mobile",   # Descriptive
            "health-app-v2",           # Version
            "patient-app-ios",         # Platform split
            "patient-app-android",     # Platform split
            "healthtech-mobile-mono"   # Monorepo
        ]
    },
    
    # Client D - DataViz (Analytics)
    "client_d_analytics": {
        "name": "Analytics Dashboard", 
        "client_id": "client_d", 
        "status": "active", 
        "budget_hours": 400,
        "repo_aliases": [
            "client-d-analytics",      # Primary
            "dataviz-dashboard",       # Shorthand
            "analytics-platform",      # Descriptive
            "bi-dashboard",            # Business Intelligence
            "analytics-frontend",      # Split
            "analytics-etl-pipeline",  # Backend split
            "dataviz-v3"               # Version
        ]
    },
    
    # Client E - FinServe (FinTech)
    "client_e_portal": {
        "name": "Customer Portal", 
        "client_id": "client_e", 
        "status": "active", 
        "budget_hours": 550,
        "repo_aliases": [
            "client-e-portal",         # Primary
            "finserve-portal-v2",      # Version
            "customer-portal",         # Generic
            "banking-portal",          # Descriptive
            "finserve-web-app",        # Platform
            "portal-backend-api",      # Split
            "fintech-platform"         # Rebrand
        ]
    },
    
    # Client F - LogiTech (Logistics)
    "client_f_api": {
        "name": "Logistics API", 
        "client_id": "client_f", 
        "status": "active", 
        "budget_hours": 350,
        "repo_aliases": [
            "client-f-api",            # Primary
            "logitech-api-v1",         # Version
            "logistics-backend",       # Descriptive
            "shipping-api",            # Specific
            "logistics-gateway",       # Gateway
            "tracking-service",        # Microservice
            "logitech-platform"        # Rebrand
        ]
    },
    
    # Client G - MediaStream (Media)
    "client_g_dashboard": {
        "name": "Content Dashboard", 
        "client_id": "client_g", 
        "status": "active", 
        "budget_hours": 300,
        "repo_aliases": [
            "client-g-dashboard",      # Primary
            "mediastream-cms",         # CMS
            "content-dashboard",       # Generic
            "media-admin",             # Admin
            "cms-frontend",            # Split
            "content-api",             # API split
            "mediastream-v2"           # Version
        ]
    },
    
    # Internal Projects
    "internal_ops": {
        "name": "Internal Operations", 
        "client_id": "internal", 
        "status": "ongoing", 
        "budget_hours": None,
        "repo_aliases": [
            "internal-ops",            # Primary
            "ops-tools",               # Tools
            "admin-system",            # Admin
            "operations-platform",     # Platform
            "internal-admin",          # Admin
            "ops-dashboard",           # Dashboard
            "company-ops"              # Generic
        ]
    },
    "internal_tools": {
        "name": "Internal Tools", 
        "client_id": "internal", 
        "status": "ongoing", 
        "budget_hours": None,
        "repo_aliases": [
            "internal-tools",          # Primary
            "dev-tools",               # Developer tools
            "tooling",                 # Generic
            "developer-platform",      # Platform
            "internal-utils",          # Utils
            "team-tools",              # Team
            "productivity-tools"       # Productivity
        ]
    },
    "infrastructure": {
        "name": "DevOps/Infrastructure", 
        "client_id": "internal", 
        "status": "ongoing", 
        "budget_hours": None,
        "repo_aliases": [
            "infrastructure",          # Primary
            "devops",                  # DevOps
            "k8s-configs",             # Kubernetes
            "terraform",               # IaC
            "infra-as-code",           # IaC
            "cloud-infrastructure",    # Cloud
            "platform-ops"             # Platform
        ]
    },
    "consulting": {
        "name": "Consulting Services", 
        "client_id": "internal", 
        "status": "ongoing", 
        "budget_hours": None,
        "repo_aliases": [
            "consulting",              # Primary
            "advisory",                # Advisory
            "consulting-projects",     # Projects
            "client-advisory",         # Client
            "professional-services",   # Services
            "consulting-docs",         # Docs
            "advisory-services"        # Services
        ]
    },
    "all_clients_billing": {
        "name": "Client Billing", 
        "client_id": "internal", 
        "status": "ongoing", 
        "budget_hours": None,
        "repo_aliases": [
            "billing",                 # Primary
            "invoicing",               # Invoicing
            "billing-system",          # System
            "finance-billing",         # Finance
            "invoice-generator",       # Generator
            "billing-automation",      # Automation
            "payment-processing"       # Payment
        ]
    },
    "learning": {
        "name": "Training/Learning", 
        "client_id": "internal", 
        "status": "ongoing", 
        "budget_hours": None,
        "repo_aliases": [
            "learning",                # Primary
            "training",                # Training
            "education",               # Education
            "learning-platform",       # Platform
            "training-materials",      # Materials
            "professional-development", # PD
            "team-learning"            # Team
        ]
    },
}

SLACK_CHANNELS = {
    "client-a": {"members": ["marcus_dev_001", "alex_dev_002", "emma_ux_005", "michelle_qa_012", "tom_dev_007"], "type": "project"},
    "client-b": {"members": ["sarah_dev_003", "marcus_dev_001", "lisa_designer_006", "jennifer_consultant_008", "kevin_consultant_013"], "type": "project"},
    "client-c": {"members": ["david_dev_004", "chris_dev_011", "emma_ux_005", "michelle_qa_012"], "type": "project"},
    "client-d": {"members": ["alex_dev_002", "david_dev_004", "michael_consultant_009", "kevin_consultant_013", "michelle_qa_012"], "type": "project"},
    "client-e": {"members": ["alex_dev_002", "tom_dev_007", "emma_ux_005", "michael_consultant_009"], "type": "project"},
    "client-f": {"members": ["sarah_dev_003", "jennifer_consultant_008", "rachel_dev_010", "kevin_consultant_013"], "type": "project"},
    "client-g": {"members": ["david_dev_004", "tom_dev_007", "chris_dev_011", "emma_ux_005"], "type": "project"},
    "dev-team": {"members": ["marcus_dev_001", "alex_dev_002", "sarah_dev_003", "david_dev_004", "tom_dev_007", "chris_dev_011", "rachel_dev_010"], "type": "team"},
    "design": {"members": ["emma_ux_005", "lisa_designer_006"], "type": "team"},
    "consulting": {"members": ["jennifer_consultant_008", "michael_consultant_009", "kevin_consultant_013"], "type": "team"},
    "qa-team": {"members": ["michelle_qa_012", "marcus_dev_001", "alex_dev_002"], "type": "team"},
    "general": {"members": list(PERSONAS.keys()), "type": "company"},
    "random": {"members": list(PERSONAS.keys()), "type": "social"},
    "leadership": {"members": ["james_pm_014", "amy_ops_015"], "type": "management"},
}

SHARED_MEETINGS = [
    {"name": "Client A Standup", "participants": ["marcus_dev_001", "alex_dev_002", "emma_ux_005", "tom_dev_007"], "frequency": "daily", "duration": 15, "time": "09:00"},
    {"name": "Client B Weekly", "participants": ["sarah_dev_003", "marcus_dev_001", "lisa_designer_006", "jennifer_consultant_008"], "frequency": "weekly", "day": 2, "duration": 60, "time": "14:00"},
    {"name": "Dev Team Sync", "participants": ["marcus_dev_001", "alex_dev_002", "sarah_dev_003", "david_dev_004", "tom_dev_007", "rachel_dev_010"], "frequency": "twice_weekly", "days": [1, 3], "duration": 30, "time": "10:00"},
    {"name": "Design Review", "participants": ["emma_ux_005", "lisa_designer_006", "james_pm_014"], "frequency": "weekly", "day": 3, "duration": 45, "time": "15:00"},
    {"name": "All Hands", "participants": list(PERSONAS.keys()), "frequency": "weekly", "day": 4, "duration": 60, "time": "16:00"},
    {"name": "Project Planning", "participants": ["james_pm_014", "marcus_dev_001", "sarah_dev_003", "emma_ux_005"], "frequency": "weekly", "day": 0, "duration": 60, "time": "11:00"},
]

# ============================================================================
# EVENT GENERATORS
# ============================================================================

class EventGenerator:
    """Base class for generating events"""
    
    def __init__(self):
        self.event_counter = 0
    
    def generate_id(self, system: str) -> str:
        self.event_counter += 1
        return f"{system}_{self.event_counter:06d}"
    
    def generate_timestamp(self, base_date: datetime, hour: int, minute: int = None) -> datetime:
        if minute is None:
            minute = random.randint(0, 59)
        return base_date.replace(hour=hour, minute=minute, second=random.randint(0, 59))


class SlackEventGenerator(EventGenerator):
    """Generate Slack events - Updated Dec 2025 to match Events API schema"""
    
    def generate(self, person_id: str, timestamp: datetime, channel: str, project_id: str = None, week_theme: str = "normal") -> Dict:
        event_types = ["message", "message", "message", "reaction_added", "file_shared"]
        event_type = random.choice(event_types)
        user_id = f"U{uuid.uuid4().hex[:8].upper()}"  # Slack user ID format
        
        # Build inner event object per Slack Events API Dec 2025
        inner_event = {
            "type": event_type,
            "event_ts": str(timestamp.timestamp()),
            "user": user_id,
            "channel": f"C{uuid.uuid4().hex[:8].upper()}",
            "channel_type": "channel" if channel.startswith("client") else "group",
            "ts": str(timestamp.timestamp()),
            "text": "x" * random.randint(10, 200),  # Placeholder
        }
        
        # Add optional fields
        if random.random() < 0.3:
            inner_event["thread_ts"] = str(timestamp.timestamp() - random.randint(60, 3600))
            inner_event["reply_count"] = random.randint(1, 5)
        if random.random() < 0.15:
            inner_event["reactions"] = [{"name": "thumbsup", "count": random.randint(1, 3), "users": [user_id]}]
        if random.random() < 0.4:
            inner_event["blocks"] = [{"type": "rich_text", "block_id": f"blk_{uuid.uuid4().hex[:6]}"}]
        if event_type == "message":
            inner_event["client_msg_id"] = str(uuid.uuid4())
        
        return {
            "id": self.generate_id("slack"),
            "system": "slack",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                # Slack Events API wrapper (Dec 2025 schema)
                "token": "REDACTED",
                "team_id": "T12345ABCD",
                "api_app_id": "A12345ABCD",
                "event": inner_event,
                "type": "event_callback",
                "event_id": f"Ev{uuid.uuid4().hex[:10].upper()}",
                "event_time": int(timestamp.timestamp()),
                "authed_users": [user_id],
                "event_context": f"4-eyJ...{uuid.uuid4().hex[:8]}",
            },
            "labels": {
                "project_id": project_id,
                "client_id": PROJECTS.get(project_id, {}).get("client_id") if project_id else None,
                "work_type": assign_work_type(project_id, PROJECTS.get(project_id, {}).get("client_id") if project_id else None, person_id=person_id, system="slack", week_theme=week_theme),
            }
        }


class GitHubEventGenerator(EventGenerator):
    """Generate GitHub events - Updated Dec 2025 to match Webhooks push event schema"""
    
    def generate(self, person_id: str, timestamp: datetime, repo: str, project_id: str, is_rework: bool = False, week_theme: str = "normal") -> Dict:
        files_changed = random.randint(1, 10)
        if is_rework:
            files_changed = random.randint(1, 3)  # Rework = same files
        
        before_sha = uuid.uuid4().hex + uuid.uuid4().hex[:8]  # 40 char SHA
        after_sha = uuid.uuid4().hex + uuid.uuid4().hex[:8]
        
        # Build commits array per GitHub Webhooks Dec 2025 schema
        commits = []
        for i in range(random.randint(1, 3)):
            commit_sha = uuid.uuid4().hex + uuid.uuid4().hex[:8]
            commits.append({
                "id": commit_sha,
                "tree_id": uuid.uuid4().hex + uuid.uuid4().hex[:8],
                "distinct": True,
                "message": "fix: rework changes" if is_rework else "feat: new feature",
                "timestamp": timestamp.isoformat() + "Z",
                "url": f"https://github.com/alethi/{repo}/commit/{commit_sha}",
                "author": {
                    "name": PERSONAS.get(person_id, {}).get("name", "Unknown"),
                    "email": PERSONAS.get(person_id, {}).get("email", "unknown@alethi.io"),
                    "username": person_id.split("_")[0]
                },
                "committer": {
                    "name": PERSONAS.get(person_id, {}).get("name", "Unknown"),
                    "email": PERSONAS.get(person_id, {}).get("email", "unknown@alethi.io"),
                    "username": person_id.split("_")[0]
                },
                "added": [f"src/file{j}.ts" for j in range(files_changed // 3)],
                "modified": [f"src/existing{j}.ts" for j in range(files_changed // 2)],
                "removed": [],
            })
        
        return {
            "id": self.generate_id("github"),
            "system": "github",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                # GitHub Webhooks push event (Dec 2025 schema)
                "ref": f"refs/heads/{'hotfix' if is_rework else 'feature'}/{uuid.uuid4().hex[:8]}",
                "before": before_sha,
                "after": after_sha,
                "repository": {
                    "id": random.randint(100000, 999999),
                    "node_id": f"R_kg{uuid.uuid4().hex[:12]}",
                    "name": repo,
                    "full_name": f"alethi/{repo}",
                    "private": True,
                    "html_url": f"https://github.com/alethi/{repo}",
                    "default_branch": "main",
                },
                "pusher": {
                    "name": person_id.split("_")[0],
                    "email": PERSONAS.get(person_id, {}).get("email", "unknown@alethi.io"),
                },
                "sender": {
                    "login": person_id.split("_")[0],
                    "id": random.randint(1000, 9999),
                    "node_id": f"U_kg{uuid.uuid4().hex[:12]}",
                    "type": "User",
                },
                "created": False,
                "deleted": False,
                "forced": is_rework,  # Force push more likely on rework
                "compare": f"https://github.com/alethi/{repo}/compare/{before_sha[:12]}...{after_sha[:12]}",
                "commits": commits,
                "head_commit": commits[-1] if commits else None,
            },
            "labels": {
                "project_id": project_id,
                "client_id": PROJECTS.get(project_id, {}).get("client_id"),
                "work_type": assign_work_type(project_id, PROJECTS.get(project_id, {}).get("client_id"), person_id=person_id, is_rework=is_rework, system="github", week_theme=week_theme),
                "is_rework": is_rework,
            }
        }


class ClickUpEventGenerator(EventGenerator):
    """Generate ClickUp events - Updated Dec 2025 to match webhook task payloads"""
    
    def generate(self, person_id: str, timestamp: datetime, project_id: str, is_status_reversal: bool = False, week_theme: str = "normal") -> Dict:
        statuses = ["to do", "in progress", "review", "done"]
        status_colors = {"to do": "#f9d900", "in progress": "#7C4DFF", "review": "#ff7800", "done": "#6bc950"}
        status_types = {"to do": "open", "in progress": "custom", "review": "custom", "done": "closed"}
        
        if is_status_reversal:
            status_from = "done"
            status_to = "in progress"
        else:
            idx = random.randint(0, len(statuses) - 2)
            status_from = statuses[idx]
            status_to = statuses[idx + 1]
        
        client_id = PROJECTS.get(project_id, {}).get("client_id", "internal")
        task_id = f"{random.randint(1, 9)}{uuid.uuid4().hex[:6]}"
        user_id = random.randint(100, 999)
        
        return {
            "id": self.generate_id("clickup"),
            "system": "clickup",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                # ClickUp webhook payload (Dec 2025 schema)
                "event": "taskStatusUpdated",
                "task_id": task_id,
                "webhook_id": str(uuid.uuid4()),
                "history_items": [
                    {
                        "id": str(random.randint(2800000000000000000, 2900000000000000000)),
                        "type": 1,
                        "date": str(int(timestamp.timestamp() * 1000)),
                        "field": "status",
                        "parent_id": str(random.randint(100000000, 999999999)),
                        "data": {"status_type": status_types.get(status_to, "custom")},
                        "source": None,
                        "user": {
                            "id": user_id,
                            "username": PERSONAS.get(person_id, {}).get("name", "Unknown").split()[0],
                            "email": PERSONAS.get(person_id, {}).get("email", "unknown@alethi.io"),
                            "color": "#7b68ee",
                            "initials": PERSONAS.get(person_id, {}).get("name", "U")[0],
                            "profilePicture": None,
                        },
                        "before": {
                            "status": status_from,
                            "color": status_colors.get(status_from, "#808080"),
                            "orderindex": statuses.index(status_from),
                            "type": status_types.get(status_from, "custom"),
                        },
                        "after": {
                            "status": status_to,
                            "color": status_colors.get(status_to, "#808080"),
                            "orderindex": statuses.index(status_to),
                            "type": status_types.get(status_to, "custom"),
                        },
                    }
                ],
            },
            "labels": {
                "project_id": project_id,
                "client_id": client_id,
                "work_type": assign_work_type(project_id, client_id, person_id=person_id, is_rework=is_status_reversal, system="clickup", week_theme=week_theme),
                "is_rework": is_status_reversal,
            }
        }


class FigmaEventGenerator(EventGenerator):
    """Generate Figma events - Updated Dec 2025 to match Webhooks V2 schema"""
    
    def generate(self, person_id: str, timestamp: datetime, file_name: str, project_id: str, collaborators: List[str] = None, week_theme: str = "normal") -> Dict:
        file_key = f"{uuid.uuid4().hex[:22]}"
        event_types = ["FILE_UPDATE", "FILE_VERSION_UPDATE", "FILE_COMMENT", "LIBRARY_PUBLISH"]
        event_type = random.choice(event_types)
        
        return {
            "id": self.generate_id("figma"),
            "system": "figma",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                # Figma Webhooks V2 envelope (Dec 2025 schema)
                "event_type": event_type,
                "webhook_id": str(uuid.uuid4()),
                "passcode": f"passcode_{uuid.uuid4().hex[:8]}",
                "timestamp": timestamp.isoformat() + "Z",
                "file_key": file_key,
                "file_name": file_name,
                "triggered_by": {
                    "id": str(random.randint(100000, 999999)),
                    "handle": PERSONAS.get(person_id, {}).get("name", "Unknown").split()[0].lower(),
                    "email": PERSONAS.get(person_id, {}).get("email", "unknown@alethi.io"),
                },
                # Context info
                "context": {
                    "type": "file",
                    "team_id": "team_12345",
                },
                # Event-specific payload
                "payload": {
                    "version_id": str(random.randint(100000000, 999999999)),
                    "label": f"Version {random.randint(1, 50)}" if event_type == "FILE_VERSION_UPDATE" else None,
                    "description": "Design updates" if event_type == "FILE_VERSION_UPDATE" else None,
                },
                # Additional metadata for EI
                "collaboration": {
                    "active_users": len(collaborators) if collaborators else 1,
                    "comments_count": random.randint(0, 10),
                },
            },
            "labels": {
                "project_id": project_id,
                "client_id": PROJECTS.get(project_id, {}).get("client_id"),
                "work_type": assign_work_type(project_id, PROJECTS.get(project_id, {}).get("client_id"), person_id=person_id, system="figma", week_theme=week_theme),
                "is_collaboration": bool(collaborators and len(collaborators) > 1),
                "collaborators": collaborators or [person_id],
            }
        }


class CalendarEventGenerator(EventGenerator):
    """Generate Google Calendar events"""
    
    def generate(self, person_id: str, timestamp: datetime, meeting_name: str, duration: int, participants: List[str], project_id: str = None, week_theme: str = "normal") -> Dict:
        return {
            "id": self.generate_id("google_calendar"),
            "system": "google_calendar",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                "kind": "calendar#event",
                "summary": meeting_name,
                "start": {"dateTime": timestamp.isoformat(), "timeZone": "Australia/Sydney"},
                "end": {"dateTime": (timestamp + timedelta(minutes=duration)).isoformat(), "timeZone": "Australia/Sydney"},
                "attendees": [{"email": PERSONAS.get(p, {}).get("email", f"{p}@alethi.io")} for p in participants],
                "conferenceData": {"conferenceId": f"meet_{uuid.uuid4().hex[:8]}"} if random.random() < 0.8 else {},
                "organizer": {"email": PERSONAS.get(person_id, {}).get("email")},
            },
            "labels": {
                "project_id": project_id,
                "client_id": PROJECTS.get(project_id, {}).get("client_id") if project_id else None,
                "work_type": assign_work_type(project_id, PROJECTS.get(project_id, {}).get("client_id") if project_id else None, person_id=person_id, is_meeting=True, system="google_calendar", week_theme=week_theme),
                "participants": participants,
                "duration_minutes": duration,
            }
        }


class GoogleDocsEventGenerator(EventGenerator):
    """Generate Google Docs events"""
    
    def generate(self, person_id: str, timestamp: datetime, doc_name: str, project_id: str, week_theme: str = "normal") -> Dict:
        return {
            "id": self.generate_id("google_docs"),
            "system": "google_docs",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                "document_id": f"doc_{uuid.uuid4().hex[:12]}",
                "document_name": doc_name,
                "revision_id": str(random.randint(1, 100)),
                "changes_count": random.randint(1, 50),
                "system_specific": "document_edit",
                "api_version": "v1",
            },
            "labels": {
                "project_id": project_id,
                "client_id": PROJECTS.get(project_id, {}).get("client_id"),
                "work_type": assign_work_type(project_id, PROJECTS.get(project_id, {}).get("client_id"), person_id=person_id, system="google_docs", week_theme=week_theme),
            }
        }


class NotionEventGenerator(EventGenerator):
    """Generate Notion events - Updated Dec 2025 to match API version 2025-09-03"""
    
    def generate(self, person_id: str, timestamp: datetime, page_name: str, project_id: str, week_theme: str = "normal") -> Dict:
        page_id = str(uuid.uuid4())
        database_id = str(uuid.uuid4())
        data_source_id = str(uuid.uuid4())  # New in 2025-09-03 for multi-source databases
        
        return {
            "id": self.generate_id("notion"),
            "system": "notion",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                # Notion API 2025-09-03 schema
                "object": "page",
                "id": page_id,
                "created_time": (timestamp - timedelta(days=random.randint(1, 30))).isoformat() + "Z",
                "last_edited_time": timestamp.isoformat() + "Z",
                "created_by": {
                    "object": "user",
                    "id": str(uuid.uuid4()),
                },
                "last_edited_by": {
                    "object": "user",
                    "id": str(uuid.uuid4()),
                    "name": PERSONAS.get(person_id, {}).get("name", "Unknown"),
                    "avatar_url": None,
                    "type": "person",
                    "person": {
                        "email": PERSONAS.get(person_id, {}).get("email", "unknown@alethi.io"),
                    },
                },
                "parent": {
                    "type": "database_id",
                    "database_id": database_id,
                },
                # New in 2025-09-03: data_source_id for multi-source databases
                "data_source_id": data_source_id,
                "archived": False,
                "in_trash": False,
                "properties": {
                    "title": {
                        "id": "title",
                        "type": "title",
                        "title": [{"type": "text", "text": {"content": page_name}}],
                    },
                },
                "url": f"https://www.notion.so/{page_id.replace('-', '')}",
                "public_url": None,
                # API version marker
                "api_version": "2025-09-03",
            },
            "labels": {
                "project_id": project_id,
                "client_id": PROJECTS.get(project_id, {}).get("client_id"),
                "work_type": assign_work_type(project_id, PROJECTS.get(project_id, {}).get("client_id"), person_id=person_id, system="notion", week_theme=week_theme),
            }
        }


class HubSpotEventGenerator(EventGenerator):
    """Generate HubSpot events"""
    
    def generate(self, person_id: str, timestamp: datetime, client_id: str, activity_type: str = "note", week_theme: str = "normal") -> Dict:
        return {
            "id": self.generate_id("hubspot"),
            "system": "hubspot",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                "engagement_id": f"eng_{uuid.uuid4().hex[:8]}",
                "engagement_type": activity_type,
                "company_id": f"company_{client_id}",
                "company_name": CLIENTS.get(client_id, {}).get("name", "Unknown"),
                "system_specific": "crm_activity",
                "api_version": "v3",
            },
            "labels": {
                "project_id": f"{client_id}_account" if client_id != "internal" else "new_business",
                "client_id": client_id,
                "work_type": assign_work_type(f"{client_id}_account" if client_id != "internal" else "new_business", client_id, person_id=person_id, system="hubspot", week_theme=week_theme),
            }
        }


class ExcelEventGenerator(EventGenerator):
    """Generate Excel events"""
    
    def generate(self, person_id: str, timestamp: datetime, file_name: str, project_id: str) -> Dict:
        return {
            "id": self.generate_id("excel"),
            "system": "excel",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                "file_name": file_name,
                "sheet_count": random.randint(1, 5),
                "cells_modified": random.randint(10, 200),
                "system_specific": "spreadsheet_edit",
                "api_version": "v1",
            },
            "labels": {
                "project_id": project_id,
                "client_id": "internal",
                "work_type": "internal_operations",
            }
        }


class XeroEventGenerator(EventGenerator):
    """Generate Xero events"""
    
    def generate(self, person_id: str, timestamp: datetime, activity_type: str, project_id: str) -> Dict:
        return {
            "id": self.generate_id("xero"),
            "system": "xero",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                "activity_type": activity_type,
                "invoice_id": f"inv_{uuid.uuid4().hex[:8]}" if "invoice" in activity_type else None,
                "amount": random.randint(1000, 50000) if "invoice" in activity_type else None,
                "system_specific": "accounting_activity",
                "api_version": "2.0",
            },
            "labels": {
                "project_id": project_id,
                "client_id": "internal",
                "work_type": "internal_operations",
            }
        }


class GitLabEventGenerator(EventGenerator):
    """Generate GitLab events - Updated Dec 2025 to match Push Hook webhook schema"""
    
    def generate(self, person_id: str, timestamp: datetime, repo: str, project_id: str) -> Dict:
        before_sha = uuid.uuid4().hex + uuid.uuid4().hex[:8]  # 40 char SHA
        after_sha = uuid.uuid4().hex + uuid.uuid4().hex[:8]
        project_gitlab_id = random.randint(10, 999)
        user_id = random.randint(1, 100)
        
        # Build commits per GitLab Push Hook Dec 2025 schema
        commits = []
        for i in range(random.randint(1, 3)):
            commit_sha = uuid.uuid4().hex + uuid.uuid4().hex[:8]
            commits.append({
                "id": commit_sha,
                "message": "CI/CD update" if i == 0 else "Additional changes",
                "title": "CI/CD update" if i == 0 else "Additional changes",
                "timestamp": timestamp.isoformat() + "+00:00",
                "url": f"https://gitlab.com/alethi/{repo}/-/commit/{commit_sha}",
                "author": {
                    "name": PERSONAS.get(person_id, {}).get("name", "Unknown"),
                    "email": PERSONAS.get(person_id, {}).get("email", "unknown@alethi.io"),
                },
                "added": ["CHANGELOG"] if i == 0 else [],
                "modified": ["app/controller/application.rb"],
                "removed": [],
            })
        
        return {
            "id": self.generate_id("gitlab"),
            "system": "gitlab",
            "person_id": person_id,
            "timestamp": timestamp.isoformat() + "+11:00",
            "unix_timestamp": int(timestamp.timestamp()),
            "data": {
                # GitLab Push Hook (Dec 2025 schema)
                "object_kind": "push",
                "event_name": "push",
                "before": before_sha,
                "after": after_sha,
                "ref": f"refs/heads/feature/{uuid.uuid4().hex[:8]}",
                "ref_protected": False,
                "checkout_sha": after_sha,
                "message": None,
                "user_id": user_id,
                "user_name": PERSONAS.get(person_id, {}).get("name", "Unknown"),
                "user_username": person_id.split("_")[0],
                "user_email": PERSONAS.get(person_id, {}).get("email", "unknown@alethi.io"),
                "user_avatar": f"https://gitlab.com/uploads/-/system/user/avatar/{user_id}/avatar.png",
                "project_id": project_gitlab_id,
                "project": {
                    "id": project_gitlab_id,
                    "name": repo,
                    "description": "",
                    "web_url": f"https://gitlab.com/alethi/{repo}",
                    "avatar_url": None,
                    "git_ssh_url": f"git@gitlab.com:alethi/{repo}.git",
                    "git_http_url": f"https://gitlab.com/alethi/{repo}.git",
                    "namespace": "alethi",
                    "visibility_level": 0,
                    "path_with_namespace": f"alethi/{repo}",
                    "default_branch": "main",
                    "ci_config_path": ".gitlab-ci.yml",
                    "homepage": f"https://gitlab.com/alethi/{repo}",
                    "url": f"git@gitlab.com:alethi/{repo}.git",
                    "ssh_url": f"git@gitlab.com:alethi/{repo}.git",
                    "http_url": f"https://gitlab.com/alethi/{repo}.git",
                },
                "commits": commits,
                "total_commits_count": len(commits),
                "push_options": {},
                "repository": {
                    "name": repo,
                    "url": f"git@gitlab.com:alethi/{repo}.git",
                    "description": "",
                    "homepage": f"https://gitlab.com/alethi/{repo}",
                    "git_http_url": f"https://gitlab.com/alethi/{repo}.git",
                    "git_ssh_url": f"git@gitlab.com:alethi/{repo}.git",
                    "visibility_level": 0,
                },
            },
            "labels": {
                "project_id": project_id,
                "client_id": PROJECTS.get(project_id, {}).get("client_id"),
                "work_type": "billable_client" if "client" in project_id else "internal_operations",
            }
        }


# ============================================================================
# MAIN DATASET GENERATOR
# ============================================================================

class DatasetGenerator:
    """Main class to generate the complete expanded dataset"""
    
    def __init__(self):
        self.generators = {
            "slack": SlackEventGenerator(),
            "github": GitHubEventGenerator(),
            "clickup": ClickUpEventGenerator(),
            "figma": FigmaEventGenerator(),
            "google_calendar": CalendarEventGenerator(),
            "google_docs": GoogleDocsEventGenerator(),
            "notion": NotionEventGenerator(),
            "hubspot": HubSpotEventGenerator(),
            "excel": ExcelEventGenerator(),
            "xero": XeroEventGenerator(),
            "gitlab": GitLabEventGenerator(),
        }
        self.all_events = []
        self.events_by_system = {sys: [] for sys in self.generators.keys()}
        self.events_by_persona = {pid: [] for pid in PERSONAS.keys()}
        self.events_by_week = {1: [], 2: [], 3: [], 4: []}

    def _attach_vendor_fields(self, event: Dict[str, Any]) -> Dict[str, Any]:
        system = event.get("system")
        data = event.get("data", {})

        vendor: Dict[str, Any] = {
            "name": system,
            "version": "latest",
            "contract": "api",
            "event_type": None,
        }

        if system == "slack":
            vendor["contract"] = "events_api"
            vendor["event_type"] = data.get("type")
        elif system == "github":
            vendor["contract"] = "webhook"
            vendor["event_type"] = "push" if "commits" in data else None
        elif system == "gitlab":
            vendor["contract"] = "webhook"
            vendor["event_type"] = data.get("object_kind")
        elif system == "clickup":
            vendor["contract"] = "webhook"
            vendor["event_type"] = data.get("event")
        elif system == "figma":
            vendor["contract"] = "webhooks_v2"
            vendor["event_type"] = data.get("event_type")
        elif system == "notion":
            vendor["contract"] = "api"
            vendor["version"] = data.get("api_version", "2025-09-03")
            vendor["event_type"] = data.get("object")
        elif system == "google_calendar":
            vendor["contract"] = "api"
            vendor["event_type"] = data.get("kind")
        elif system == "google_docs":
            vendor["contract"] = "synthetic"
            vendor["event_type"] = data.get("system_specific")
        elif system == "excel":
            vendor["contract"] = "synthetic"
            vendor["event_type"] = data.get("system_specific")
        elif system == "hubspot":
            vendor["contract"] = "webhook"
            vendor["event_type"] = "contact.propertyChange"
        elif system == "xero":
            vendor["contract"] = "webhook"
            vendor["event_type"] = "events"

        event["vendor"] = vendor

        if system == "hubspot":
            dt_local = datetime.fromisoformat(event["timestamp"].replace("+11:00", ""))
            dt_utc = (dt_local - timedelta(hours=11)).replace(tzinfo=timezone.utc)
            occurred_at_ms = int(dt_utc.timestamp() * 1000)
            event["vendor_payload"] = [
                {
                    "eventId": random.randint(1000000000, 4999999999),
                    "subscriptionId": random.randint(1, 999999),
                    "portalId": random.randint(1, 999999),
                    "appId": random.randint(1, 9999999),
                    "occurredAt": occurred_at_ms,
                    "subscriptionType": "contact.propertyChange",
                    "eventType": "contact.propertyChange",
                    "attemptNumber": 0,
                    "objectId": random.randint(100000, 999999999),
                    "propertyName": "lifecyclestage",
                    "propertyValue": "subscriber",
                    "changeSource": "INTEGRATION",
                }
            ]
        elif system == "xero":
            activity_type = (data.get("activity_type") or "UPDATE").upper()
            if "INVOICE" in activity_type:
                event_category = "INVOICE"
            elif "PAYMENT" in activity_type:
                event_category = "PAYMENT"
            else:
                event_category = "INVOICE"

            if "CREATED" in activity_type:
                event_type = "CREATE"
            elif "DELETED" in activity_type:
                event_type = "DELETE"
            else:
                event_type = "UPDATE"

            dt_local = datetime.fromisoformat(event["timestamp"].replace("+11:00", ""))
            dt_utc = (dt_local - timedelta(hours=11)).replace(tzinfo=timezone.utc)
            event_date_utc = dt_utc.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]

            resource_id = data.get("invoice_id") or str(uuid.uuid4())
            resource_url = f"https://api.xero.com/api.xro/2.0/Invoices/{resource_id}"
            event["vendor_payload"] = {
                "events": [
                    {
                        "resourceUrl": resource_url,
                        "resourceId": resource_id,
                        "eventDateUtc": event_date_utc,
                        "eventType": event_type,
                        "eventCategory": event_category,
                        "tenantId": str(uuid.uuid4()),
                    }
                ]
            }
        else:
            event["vendor_payload"] = data

        try:
            activity_event = ParserFactory.parse_event(event)
            if activity_event:
                event["ei_normalized"] = activity_event.to_dict()
        except Exception:
            pass

        return event
    
    def get_week_number(self, date: datetime) -> int:
        """Get week number (1-4) for a date"""
        day_offset = (date - START_DATE).days
        return min(4, max(1, (day_offset // 7) + 1))
    
    def is_working_day(self, date: datetime, person_id: str) -> bool:
        """Check if this is a working day for the person"""
        persona = PERSONAS.get(person_id, {})
        working_days = persona.get("working_days", [0, 1, 2, 3, 4])  # Default Mon-Fri
        return date.weekday() in working_days
    
    def get_project_for_persona(self, person_id: str) -> str:
        """Randomly select a project based on persona's project distribution"""
        persona = PERSONAS.get(person_id, {})
        projects = persona.get("projects", {"internal_ops": 1.0})
        return random.choices(list(projects.keys()), weights=list(projects.values()))[0]
    
    def get_system_for_persona(self, person_id: str) -> str:
        """Randomly select a system based on persona's system distribution"""
        persona = PERSONAS.get(person_id, {})
        systems = persona.get("systems", {"slack": 1.0})
        return random.choices(list(systems.keys()), weights=list(systems.values()))[0]
    
    def generate_day_events(self, date: datetime, person_id: str, week_theme: str) -> List[Dict]:
        """Generate all events for a person on a specific day with sequential timestamps"""
        events = []
        persona = PERSONAS.get(person_id, {})
        
        if not self.is_working_day(date, person_id):
            return events
        
        # Determine event count based on tier and week theme
        min_events, max_events = persona.get("events_per_day", (40, 60))
        
        # Adjust for week theme
        if week_theme == "sprint":
            min_events = int(min_events * 1.2)
            max_events = int(max_events * 1.2)
        elif week_theme == "crisis":
            min_events = int(min_events * 1.3)
            max_events = int(max_events * 1.3)
        elif week_theme == "month_end" and persona.get("team") == "Finance":
            min_events = int(min_events * 1.5)
            max_events = int(max_events * 1.5)
        
        num_events = random.randint(min_events, max_events)
        
        # Get working hours
        start_hour, end_hour = persona.get("working_hours", (9, 17))
        
        # Calculate total working seconds
        total_work_seconds = (end_hour - start_hour) * 3600
        
        # Generate sequential timestamps with realistic spacing
        # Average 2-10 minutes between events
        timestamps = []
        current_time = date.replace(hour=start_hour, minute=0, second=0)
        
        for _ in range(num_events):
            # Add random interval (2-10 minutes) to avoid clustering
            interval_seconds = random.randint(120, 600)
            current_time = current_time + timedelta(seconds=interval_seconds)
            
            # Ensure we don't go past end of workday
            if current_time.hour >= end_hour:
                break
            
            timestamps.append(current_time)
        
        # Generate events with sequential timestamps
        # Add context switching: 30% of events are interruptions (different project)
        primary_project = self.get_project_for_persona(person_id)
        
        for i, timestamp in enumerate(timestamps):
            system = self.get_system_for_persona(person_id)
            
            # 30% chance of context switch (interruption)
            if random.random() < 0.30:
                # Interruption: random project from persona's distribution
                project_id = self.get_project_for_persona(person_id)
            else:
                # Normal work: stick to primary project
                project_id = primary_project
            
            # Add temporal patterns: adjust for day of week
            day_of_week = timestamp.weekday()
            
            # Monday: More meetings, more context switching
            if day_of_week == 0 and random.random() < 0.15:
                system = "google_calendar"  # Force meeting
                project_id = random.choice(list(PROJECTS.keys()))  # Multi-project meeting
            
            # Friday: More documentation, wrap-up work
            elif day_of_week == 4 and random.random() < 0.20:
                system = random.choice(["google_docs", "notion", "slack"])
            
            event = self.generate_event(person_id, timestamp, system, project_id, week_theme)
            if event:
                events.append(event)
        
        return events
    
    def generate_event(self, person_id: str, timestamp: datetime, system: str, project_id: str, week_theme: str) -> Optional[Dict]:
        """Generate a single event"""
        generator = self.generators.get(system)
        if not generator:
            return None
        
        # Determine if this should be a rework event (more likely in crisis week)
        is_rework = week_theme == "crisis" and random.random() < 0.15
        
        if system == "slack":
            # Pick a channel the person is in
            person_channels = [ch for ch, data in SLACK_CHANNELS.items() if person_id in data["members"]]
            channel = random.choice(person_channels) if person_channels else "general"
            event = generator.generate(person_id, timestamp, channel, project_id, week_theme)
            return self._attach_vendor_fields(event)
        
        elif system == "github":
            # Use realistic repo name with variations (simulate real-world naming)
            project_info = PROJECTS.get(project_id, {})
            repo_aliases = project_info.get('repo_aliases', [project_id.replace('_', '-')])
            # 70% use primary name, 30% use aliases for realism
            if random.random() < 0.7:
                repo = repo_aliases[0]  # Primary name
            else:
                repo = random.choice(repo_aliases)  # Random alias
            event = generator.generate(person_id, timestamp, repo, project_id, is_rework, week_theme)
            return self._attach_vendor_fields(event)
        
        elif system == "clickup":
            is_status_reversal = is_rework and random.random() < 0.5
            event = generator.generate(person_id, timestamp, project_id, is_status_reversal, week_theme)
            return self._attach_vendor_fields(event)
        
        elif system == "figma":
            file_name = f"{project_id.replace('_', ' ').title()} Design"
            event = generator.generate(person_id, timestamp, file_name, project_id, None, week_theme)
            return self._attach_vendor_fields(event)
        
        elif system == "google_calendar":
            # Generate ad-hoc meetings
            meeting_name = f"Meeting - {project_id.replace('_', ' ').title()}"
            duration = random.choice([15, 30, 45, 60])
            participants = [person_id]
            event = generator.generate(person_id, timestamp, meeting_name, duration, participants, project_id, week_theme)
            return self._attach_vendor_fields(event)
        
        elif system == "google_docs":
            doc_name = f"{project_id.replace('_', ' ').title()} Document"
            event = generator.generate(person_id, timestamp, doc_name, project_id, week_theme)
            return self._attach_vendor_fields(event)
        
        elif system == "notion":
            page_name = f"{project_id.replace('_', ' ').title()} Notes"
            event = generator.generate(person_id, timestamp, page_name, project_id, week_theme)
            return self._attach_vendor_fields(event)
        
        elif system == "hubspot":
            client_id = PROJECTS.get(project_id, {}).get("client_id", "internal")
            event = generator.generate(person_id, timestamp, client_id, "note", week_theme)
            return self._attach_vendor_fields(event)
        
        elif system == "excel":
            file_name = f"{project_id.replace('_', ' ').title()} Spreadsheet.xlsx"
            event = generator.generate(person_id, timestamp, file_name, project_id)
            return self._attach_vendor_fields(event)
        
        elif system == "xero":
            activity = random.choice(["invoice_created", "payment_received", "expense_logged", "report_generated"])
            event = generator.generate(person_id, timestamp, activity, project_id)
            return self._attach_vendor_fields(event)
        
        elif system == "gitlab":
            repo = f"{project_id.replace('_', '-')}-infra"
            event = generator.generate(person_id, timestamp, repo, project_id)
            return self._attach_vendor_fields(event)
        
        return None
    
    def generate_shared_meetings(self, date: datetime) -> List[Dict]:
        """Generate shared meeting events for all participants"""
        events = []
        day_of_week = date.weekday()
        
        for meeting in SHARED_MEETINGS:
            should_generate = False
            
            if meeting["frequency"] == "daily" and day_of_week < 5:
                should_generate = True
            elif meeting["frequency"] == "weekly" and day_of_week == meeting.get("day", 0):
                should_generate = True
            elif meeting["frequency"] == "twice_weekly" and day_of_week in meeting.get("days", []):
                should_generate = True
            
            if should_generate:
                time_parts = meeting["time"].split(":")
                timestamp = date.replace(hour=int(time_parts[0]), minute=int(time_parts[1]), second=0)
                
                # Determine project from meeting name
                project_id = None
                if "Client X" in meeting["name"]:
                    project_id = "client_x_website"
                elif "Client Y" in meeting["name"]:
                    project_id = "client_y_rebrand"
                
                # Generate event for each participant
                for participant in meeting["participants"]:
                    if self.is_working_day(date, participant):
                        event = self.generators["google_calendar"].generate(
                            participant, timestamp, meeting["name"], 
                            meeting["duration"], meeting["participants"], project_id
                        )
                        events.append(event)
        
        return events
    
    def generate_edge_cases(self, week: int) -> List[Dict]:
        """Generate specific edge case scenarios"""
        events = []
        
        if week == 3:  # Crisis week - add rework scenarios
            # Emma's design rework
            base_date = START_DATE + timedelta(days=14)  # Jan 20
            for i in range(5):
                timestamp = base_date.replace(hour=10 + i*2, minute=random.randint(0, 30))
                event = self.generators["figma"].generate(
                    "emma_ux_005", timestamp, "Client B CRM Design v1", "client_b_crm"
                )
                event["labels"]["is_rework"] = True
                events.append(event)
            
            # Rachel's after-hours deployment
            incident_date = START_DATE + timedelta(days=16)  # Jan 22
            for hour in [21, 21, 21, 22]:
                timestamp = incident_date.replace(hour=hour, minute=random.randint(0, 45))
                event = self.generators["github"].generate(
                    "rachel_dev_010", timestamp, "infrastructure", "infrastructure", False
                )
                event["labels"]["is_after_hours"] = True
                events.append(event)
        
        if week == 2:  # Sprint week - add deep work blocks
            # Marcus's coding marathon
            sprint_date = START_DATE + timedelta(days=9)  # Jan 15
            for i in range(8):
                timestamp = sprint_date.replace(hour=9 + i//2, minute=(i % 2) * 30)
                event = self.generators["github"].generate(
                    "marcus_dev_001", timestamp, "client-a-ecommerce", "client_a_ecommerce", False
                )
                event["labels"]["is_deep_work"] = True
                events.append(event)
        
        return events
    
    def generate_full_dataset(self):
        """Generate the complete dataset"""
        print("🚀 Starting dataset generation...")
        
        current_date = START_DATE
        while current_date <= END_DATE:
            if current_date.weekday() < 5:  # Weekdays only
                week = self.get_week_number(current_date)
                week_theme = WEEK_THEMES.get(week, "normal")
                
                print(f"  Generating {current_date.strftime('%Y-%m-%d')} (Week {week}: {week_theme})")
                
                # Generate events for each persona
                for person_id in PERSONAS.keys():
                    day_events = self.generate_day_events(current_date, person_id, week_theme)
                    self.all_events.extend(day_events)
                    
                    for event in day_events:
                        self.events_by_system[event["system"]].append(event)
                        self.events_by_persona[person_id].append(event)
                        self.events_by_week[week].append(event)
                
                # Generate shared meetings
                meeting_events = self.generate_shared_meetings(current_date)
                self.all_events.extend(meeting_events)
                for event in meeting_events:
                    self.events_by_system[event["system"]].append(event)
                    self.events_by_persona[event["person_id"]].append(event)
                    self.events_by_week[week].append(event)
            
            current_date += timedelta(days=1)
        
        # Add edge cases
        for week in range(1, 5):
            edge_events = self.generate_edge_cases(week)
            self.all_events.extend(edge_events)
            for event in edge_events:
                self.events_by_system[event["system"]].append(event)
                self.events_by_persona[event["person_id"]].append(event)
                self.events_by_week[week].append(event)
        
        print(f"\n✅ Generated {len(self.all_events)} total events")
    
    def save_dataset(self):
        """Save the generated dataset to files"""
        # Create output directory
        OUTPUT_DIR.mkdir(exist_ok=True)
        (OUTPUT_DIR / "events_by_system").mkdir(exist_ok=True)
        (OUTPUT_DIR / "events_by_persona").mkdir(exist_ok=True)
        (OUTPUT_DIR / "events_by_week").mkdir(exist_ok=True)
        (OUTPUT_DIR / "metadata").mkdir(exist_ok=True)
        
        # Save metadata
        print("\n📁 Saving metadata...")
        with open(OUTPUT_DIR / "metadata" / "personas.json", "w") as f:
            json.dump(PERSONAS, f, indent=2)
        with open(OUTPUT_DIR / "metadata" / "clients.json", "w") as f:
            json.dump(CLIENTS, f, indent=2)
        with open(OUTPUT_DIR / "metadata" / "projects.json", "w") as f:
            json.dump(PROJECTS, f, indent=2)
        with open(OUTPUT_DIR / "metadata" / "channels.json", "w") as f:
            json.dump(SLACK_CHANNELS, f, indent=2)
        with open(OUTPUT_DIR / "metadata" / "meetings.json", "w") as f:
            json.dump(SHARED_MEETINGS, f, indent=2, default=str)
        
        # Save events by system
        print("📁 Saving events by system...")
        for system, events in self.events_by_system.items():
            with open(OUTPUT_DIR / "events_by_system" / f"{system}_events.json", "w") as f:
                json.dump(events, f, indent=2)
            print(f"  {system}: {len(events)} events")
        
        # Save events by persona
        print("📁 Saving events by persona...")
        for person_id, events in self.events_by_persona.items():
            with open(OUTPUT_DIR / "events_by_persona" / f"{person_id}.json", "w") as f:
                json.dump(events, f, indent=2)
        
        # Save events by week
        print("📁 Saving events by week...")
        for week, events in self.events_by_week.items():
            with open(OUTPUT_DIR / "events_by_week" / f"week{week}.json", "w") as f:
                json.dump(events, f, indent=2)
            print(f"  Week {week}: {len(events)} events")
        
        # Also update the original dataset_by_system folder for backward compatibility
        print("\n📁 Updating original dataset_by_system folder...")
        for system, events in self.events_by_system.items():
            with open(CURRENT_DIR / f"{system}_events.json", "w") as f:
                json.dump(events, f, indent=2)
        
        print("\n✅ Dataset saved successfully!")
    
    def print_summary(self):
        """Print dataset summary"""
        print("\n" + "="*60)
        print("DATASET SUMMARY")
        print("="*60)
        print(f"Total Events: {len(self.all_events)}")
        print(f"Date Range: {START_DATE.strftime('%Y-%m-%d')} to {END_DATE.strftime('%Y-%m-%d')}")
        print(f"Personas: {len(PERSONAS)}")
        print(f"Clients: {len(CLIENTS)}")
        print(f"Projects: {len(PROJECTS)}")
        
        print("\nEvents by System:")
        for system, events in sorted(self.events_by_system.items(), key=lambda x: -len(x[1])):
            print(f"  {system}: {len(events)}")
        
        print("\nEvents by Week:")
        for week, events in self.events_by_week.items():
            print(f"  Week {week} ({WEEK_THEMES[week]}): {len(events)}")
        
        print("\nEvents by Persona (Top 5):")
        sorted_personas = sorted(self.events_by_persona.items(), key=lambda x: -len(x[1]))[:5]
        for person_id, events in sorted_personas:
            name = PERSONAS[person_id]["name"]
            print(f"  {name}: {len(events)}")
        
        print("="*60)


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    generator = DatasetGenerator()
    generator.generate_full_dataset()
    generator.save_dataset()
    generator.print_summary()
