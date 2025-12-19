"""
EI Sandbox Web Demo
A beautiful web interface for demonstrating Effort Intelligence to customers
"""

from flask import Flask, render_template, jsonify, request
from ei_pipeline import EIPipeline
from models import WORK_TYPE_COLORS, BILLABLE_TYPE_COLORS, get_work_type_color, get_billable_category_color
import json
import yaml
from datetime import datetime, timedelta, time
from pathlib import Path

app = Flask(__name__)

# Disable caching for static files during development
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

@app.after_request
def add_header(response):
    """Add headers to disable caching for development"""
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

# Initialize pipeline
pipeline = EIPipeline(dataset_dir=r"dataset_by_system")

# Cache for demo results
demo_cache = {}

AUDIT_LOG = []

# Rate cards (bill rate and cost rate per hour)
RATE_CARDS = {
    'marcus_dev_002': {'bill_rate': 200, 'cost_rate': 100, 'role': 'Senior Developer', 'team': 'Development'},
    'sarah_chen_001': {'bill_rate': 175, 'cost_rate': 90, 'role': 'Senior PM', 'team': 'Project Management'},
    'emma_ux_003': {'bill_rate': 185, 'cost_rate': 95, 'role': 'Lead Designer', 'team': 'Design'},
    'james_strat_004': {'bill_rate': 165, 'cost_rate': 85, 'role': 'Strategy Director', 'team': 'Strategy'},
    'lisa_fin_005': {'bill_rate': 150, 'cost_rate': 80, 'role': 'Finance Manager', 'team': 'Finance'},
    'alex_dev_006': {'bill_rate': 150, 'cost_rate': 75, 'role': 'Junior Developer', 'team': 'Development'},
    'rachel_am_007': {'bill_rate': 160, 'cost_rate': 80, 'role': 'Account Manager', 'team': 'Client Services'},
    'david_devops_008': {'bill_rate': 180, 'cost_rate': 90, 'role': 'DevOps Engineer', 'team': 'Development'},
    'michelle_content_009': {'bill_rate': 140, 'cost_rate': 70, 'role': 'Content Strategist', 'team': 'Strategy'},
    'tom_qa_010': {'bill_rate': 145, 'cost_rate': 72, 'role': 'QA Engineer', 'team': 'Development'},
    'jennifer_consultant_011': {'bill_rate': 225, 'cost_rate': 100, 'role': 'External Consultant', 'team': 'External'},
    'chris_intern_012': {'bill_rate': 75, 'cost_rate': 40, 'role': 'Intern', 'team': 'Development'},
    'amy_hr_013': {'bill_rate': 130, 'cost_rate': 65, 'role': 'HR Manager', 'team': 'Operations'},
    'robert_ceo_014': {'bill_rate': 250, 'cost_rate': 125, 'role': 'CEO', 'team': 'Executive'},
    'karen_ops_015': {'bill_rate': 135, 'cost_rate': 68, 'role': 'Operations Coordinator', 'team': 'Operations'}
}

DEMO_META = {
    'data_mode': {
        'kind': 'simulated',
        'label': 'Simulated',
        'details': 'Demo uses synthetic activity events and demo rate cards (not production system-of-record).',
    },
    'confidence_mode': {
        'kind': 'heuristic_multi_signal',
        'details': 'Confidence is a weighted score from multiple signals (patterns, temporal context, system/activity heuristics).',
    },
    'economics_mode': {
        'kind': 'demo_rate_cards',
        'label': 'Estimated (Demo)',
        'details': 'Revenue/cost/margin are estimates from demo rate cards, not real project economics.',
    },
}

# Load client and project metadata
import os

def load_metadata():
    """Load client and project metadata from JSON files"""
    metadata_dir = os.path.join('dataset_expanded', 'metadata')
    clients = {}
    projects = {}
    
    try:
        clients_path = os.path.join(metadata_dir, 'clients.json')
        if os.path.exists(clients_path):
            with open(clients_path, 'r') as f:
                clients = json.load(f)
        
        projects_path = os.path.join(metadata_dir, 'projects.json')
        if os.path.exists(projects_path):
            with open(projects_path, 'r') as f:
                projects = json.load(f)
    except Exception as e:
        print(f"Warning: Could not load metadata: {e}")
    
    return clients, projects

CLIENTS_METADATA, PROJECTS_METADATA = load_metadata()

def calculate_financials(person_id, billable_minutes, total_minutes):
    """Calculate revenue, cost, and margin for a person"""
    rates = RATE_CARDS.get(person_id, {'bill_rate': 150, 'cost_rate': 75})
    
    billable_hours = billable_minutes / 60
    total_hours = total_minutes / 60
    
    revenue = billable_hours * rates['bill_rate']
    cost = total_hours * rates['cost_rate']
    margin = revenue - cost
    margin_percent = (margin / revenue * 100) if revenue > 0 else 0
    
    return {
        'revenue': round(revenue, 2),
        'cost': round(cost, 2),
        'margin': round(margin, 2),
        'margin_percent': round(margin_percent, 1),
        'bill_rate': rates['bill_rate'],
        'cost_rate': rates['cost_rate'],
        'billable_hours': round(billable_hours, 2),
        'total_hours': round(total_hours, 2)
    }


def _gap_block_id(person_id: str, start_dt: datetime, end_dt: datetime) -> str:
    return f"gap_{person_id}_{start_dt.strftime('%Y%m%dT%H%M%S')}_{end_dt.strftime('%Y%m%dT%H%M%S')}"


def _build_unobserved_blocks(
    person_id: str,
    day_start: datetime,
    day_end: datetime,
    observed_blocks: list,
    min_gap_minutes: int = 15,
):
    blocks = []

    sorted_blocks = sorted(observed_blocks, key=lambda b: b['start_dt'])

    cursor = day_start
    for blk in sorted_blocks:
        gap_start = cursor
        gap_end = min(blk['start_dt'], day_end)
        gap_minutes = (gap_end - gap_start).total_seconds() / 60

        if gap_minutes >= min_gap_minutes:
            blocks.append({
                'id': _gap_block_id(person_id, gap_start, gap_end),
                'block_kind': 'unobserved',
                'start_dt': gap_start,
                'end_dt': gap_end,
                'duration_minutes': round(gap_minutes, 2),
            })

        blocks.append(blk)

        cursor = max(cursor, blk['end_dt'])
        if cursor >= day_end:
            break

    if cursor < day_end:
        gap_minutes = (day_end - cursor).total_seconds() / 60
        if gap_minutes >= min_gap_minutes:
            blocks.append({
                'id': _gap_block_id(person_id, cursor, day_end),
                'block_kind': 'unobserved',
                'start_dt': cursor,
                'end_dt': day_end,
                'duration_minutes': round(gap_minutes, 2),
            })

    return blocks

@app.route('/')
def index():
    """Main dashboard"""
    return render_template('index.html')

@app.route('/api/run-pipeline', methods=['POST'])
def run_pipeline():
    """Run the full EI pipeline"""
    try:
        # Clear cache and reset pipeline
        demo_cache.clear()
        pipeline.raw_events = []
        pipeline.activity_events = []
        pipeline.workblocks = []
        pipeline.personas = []
        
        # Run pipeline
        pipeline.load_dataset()
        pipeline.normalize_events()
        pipeline.segment_into_workblocks()
        pipeline.infer_projects()
        results = pipeline.generate_insights()
        
        # Cache results
        demo_cache['full_results'] = {
            'status': 'success',
            'meta': DEMO_META,
            'summary': {
                'raw_events': len(pipeline.raw_events),
                'activity_events': len(pipeline.activity_events),
                'workblocks': len(pipeline.workblocks),
                'personas': len(pipeline.personas)
            },
            'results': results
        }
        
        return jsonify(demo_cache['full_results'])
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/personas')
def get_personas():
    """Get list of all personas"""
    try:
        if not pipeline.personas:
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
            pipeline.infer_projects()
        
        personas_data = []
        for persona in pipeline.personas:
            personas_data.append({
                'id': persona.id,
                'name': persona.name,
                'email': persona.email,
                'role': persona.role,
                'team': persona.team
            })
        
        return jsonify({'status': 'success', 'personas': personas_data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/persona/<person_id>')
def get_persona_details(person_id):
    """Get detailed analysis for a specific persona with FULL EI insights"""
    try:
        if not pipeline.workblocks:
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
            pipeline.infer_projects()
        
        # Get persona info
        persona = next((p for p in pipeline.personas if p.id == person_id), None)
        if not persona:
            return jsonify({'status': 'error', 'message': 'Persona not found'}), 404
        
        # Get date filter from query params and determine available dates
        from datetime import datetime
        person_blocks_all = [wb for wb in pipeline.workblocks if wb.person_id == person_id]
        available_dates = sorted({wb.start_time.date() for wb in person_blocks_all})
        available_date_strings = [d.strftime('%Y-%m-%d') for d in available_dates]

        # Determine requested date (default to first available)
        date_str = request.args.get('date')
        date_adjusted = False
        target_date = None

        if not date_str and available_dates:
            target_date = available_dates[0]
            date_str = target_date.strftime('%Y-%m-%d')
        elif date_str:
            try:
                target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                target_date = None

        if target_date and available_dates and target_date not in available_dates:
            # Snap to nearest available date to keep UI consistent
            target_date = min(available_dates, key=lambda d: abs(d - target_date))
            date_str = target_date.strftime('%Y-%m-%d')
            date_adjusted = True

        if not target_date and available_dates:
            target_date = available_dates[0]
            date_str = target_date.strftime('%Y-%m-%d')

        # Filter workblocks to target date
        person_blocks = [
            wb for wb in person_blocks_all
            if not target_date or wb.start_time.date() == target_date
        ]

        if not person_blocks:
            # If no blocks for target date (e.g., dataset gap), return empty but informative response
            return jsonify({
                'status': 'success',
                'persona': {
                    'id': persona.id,
                    'name': persona.name,
                    'email': persona.email,
                    'role': persona.role,
                    'team': persona.team
                },
                'date': date_str or 'all',
                'date_adjusted': date_adjusted,
                'available_dates': available_date_strings,
                'meta': DEMO_META,
                'analysis': {
                    'total_work_minutes': 0,
                    'total_blocks': 0,
                    'deep_work_blocks': 0,
                    'fragmented_blocks': 0,
                    'meeting_minutes': 0,
                    'meeting_load': None
                },
                'project_breakdown': {},
                'timeline': [],
                'system_usage': {},
                'activity_breakdown': {},
                'total_events': 0,
                'financials': {
                    'revenue': 0,
                    'cost': 0,
                    'margin': 0,
                    'margin_percent': 0,
                    'billable_hours': 0,
                    'total_hours': 0,
                    'bill_rate': RATE_CARDS.get(person_id, {'bill_rate': 0})['bill_rate'],
                    'cost_rate': RATE_CARDS.get(person_id, {'cost_rate': 0})['cost_rate']
                }
            })
        
        # Analyze workday
        analysis = pipeline.workblock_engine.analyze_workday(person_blocks, person_id)
        
        # Get project breakdown with detailed insights
        project_breakdown = {}
        for wb in person_blocks:
            if wb.project_id:
                if wb.project_id not in project_breakdown:
                    project_breakdown[wb.project_id] = {
                        'duration': 0,
                        'blocks': 0,
                        'billable': 0,
                        'work_types': {},
                        'confidence_scores': []
                    }
                project_breakdown[wb.project_id]['duration'] += wb.duration_minutes
                project_breakdown[wb.project_id]['blocks'] += 1
                if wb.work_type.value in ['billable_client', 'non_billable_client']:
                    project_breakdown[wb.project_id]['billable'] += wb.duration_minutes
                
                # Track work types
                work_type = wb.work_type.value
                if work_type not in project_breakdown[wb.project_id]['work_types']:
                    project_breakdown[wb.project_id]['work_types'][work_type] = 0
                project_breakdown[wb.project_id]['work_types'][work_type] += wb.duration_minutes
                
                # Track confidence
                project_breakdown[wb.project_id]['confidence_scores'].append(wb.confidence)
        
        # Calculate average confidence per project
        for project in project_breakdown.values():
            if project['confidence_scores']:
                project['avg_confidence'] = sum(project['confidence_scores']) / len(project['confidence_scores'])
            else:
                project['avg_confidence'] = 0
            del project['confidence_scores']  # Remove raw scores
        
        # Format workblocks for timeline with FULL details
        observed_blocks = []
        for wb in sorted(person_blocks, key=lambda x: x.start_time):
            # Get all systems used in this block
            systems_used = [s.value for s in wb.systems_used] if wb.systems_used else []
            
            # Get all activities
            activities = [e.activity_type.value for e in wb.events] if wb.events else []
            activity_breakdown = {}
            for act in activities:
                activity_breakdown[act] = activity_breakdown.get(act, 0) + 1
            
            # Get inference reasoning (if available)
            reasoning = []
            if hasattr(wb, 'inference_reasoning'):
                reasoning = wb.inference_reasoning

            observed_blocks.append({
                'id': wb.id,
                'block_kind': 'workblock',
                'start_dt': wb.start_time,
                'end_dt': wb.end_time,
                'start': wb.start_time.strftime('%H:%M'),
                'end': wb.end_time.strftime('%H:%M'),
                'duration': round(wb.duration_minutes, 2),
                'event_count': wb.event_count,
                'primary_system': wb.primary_system.value if wb.primary_system else 'unknown',
                'primary_activity': wb.primary_activity.value if wb.primary_activity else 'unknown',
                'all_systems': systems_used,
                'activity_breakdown': activity_breakdown,
                'project_id': wb.project_id or 'unknown',
                'client_id': wb.client_id or 'unknown',
                'work_type': wb.work_type.value,
                'is_deep_work': wb.is_deep_work,
                'is_fragmented': wb.is_fragmented,
                'context_switches': wb.context_switches,
                'confidence': wb.confidence,
                'confidence_breakdown': getattr(wb, 'confidence_breakdown', {}),
                'billable_minutes': wb.billable_minutes,
                'requires_human_review': getattr(wb, 'requires_human_review', False),
                'reasoning': reasoning,
                'inference_signals_used': getattr(wb, 'inference_signals_used', []),
                'audit': getattr(wb, 'audit', {})
            })

        unobserved_minutes = 0
        timeline = []
        if target_date is not None:
            day_start = datetime.combine(target_date, time(8, 0))
            day_end = datetime.combine(target_date, time(20, 0))

            combined_blocks = _build_unobserved_blocks(
                person_id=person_id,
                day_start=day_start,
                day_end=day_end,
                observed_blocks=observed_blocks,
                min_gap_minutes=15,
            )

            for blk in combined_blocks:
                if blk.get('block_kind') == 'unobserved':
                    unobserved_minutes += blk['duration_minutes']
                    timeline.append({
                        'id': blk['id'],
                        'block_kind': 'unobserved',
                        'start': blk['start_dt'].strftime('%H:%M'),
                        'end': blk['end_dt'].strftime('%H:%M'),
                        'duration': blk['duration_minutes'],
                        'event_count': 0,
                        'primary_system': 'unobserved',
                        'primary_activity': 'unobserved',
                        'all_systems': [],
                        'activity_breakdown': {},
                        'project_id': 'unknown',
                        'client_id': 'unknown',
                        'work_type': 'unobserved',
                        'is_deep_work': False,
                        'is_fragmented': False,
                        'context_switches': 0,
                        'confidence': 0.0,
                        'confidence_breakdown': {},
                        'billable_minutes': 0.0,
                        'reasoning': []
                    })
                else:
                    timeline.append({k: v for k, v in blk.items() if k not in ('start_dt', 'end_dt')})
        else:
            timeline = [{k: v for k, v in blk.items() if k not in ('start_dt', 'end_dt')} for blk in observed_blocks]
        
        # Get activity events for this person, filtered by date
        person_events = [
            e for e in pipeline.activity_events
            if e.person_id == person_id and (not target_date or e.timestamp.date() == target_date)
        ]
        
        # System usage breakdown
        system_usage = {}
        for event in person_events:
            system = event.system.value
            system_usage[system] = system_usage.get(system, 0) + 1
        
        # Activity type breakdown
        activity_breakdown = {}
        for event in person_events:
            activity = event.activity_type.value
            activity_breakdown[activity] = activity_breakdown.get(activity, 0) + 1
        
        # Calculate financials
        billable_minutes = sum(wb.billable_minutes for wb in person_blocks)
        financials = calculate_financials(person_id, billable_minutes, analysis['total_work_minutes'])

        total_window_minutes = analysis['total_work_minutes'] + unobserved_minutes
        coverage_percent = (analysis['total_work_minutes'] / total_window_minutes * 100) if total_window_minutes > 0 else 0

        analysis['unobserved_minutes'] = round(unobserved_minutes, 2)
        analysis['coverage_percent'] = round(coverage_percent, 1)
        
        return jsonify({
            'status': 'success',
            'meta': DEMO_META,
            'persona': {
                'id': persona.id,
                'name': persona.name,
                'email': persona.email,
                'role': persona.role,
                'team': persona.team
            },
            'date': date_str or 'all',
            'date_filter_active': target_date is not None,
            'date_adjusted': date_adjusted,
            'available_dates': available_date_strings,
            'analysis': analysis,
            'project_breakdown': project_breakdown,
            'timeline': timeline,
            'system_usage': system_usage,
            'activity_breakdown': activity_breakdown,
            'total_events': len(person_events),
            'financials': financials
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/systems')
def get_systems_analysis():
    """Get system signal quality analysis"""
    try:
        if not pipeline.workblocks:
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
        
        # Count workblocks by primary system
        system_counts = {}
        for wb in pipeline.workblocks:
            if wb.primary_system:
                system = wb.primary_system.value
                if system not in system_counts:
                    system_counts[system] = 0
                system_counts[system] += 1
        
        # Sort by count
        sorted_systems = sorted(system_counts.items(), key=lambda x: x[1], reverse=True)
        
        systems_data = []
        total_blocks = len(pipeline.workblocks)
        for system, count in sorted_systems:
            systems_data.append({
                'system': system,
                'blocks': count,
                'percentage': round(count / total_blocks * 100, 1)
            })
        
        return jsonify({
            'status': 'success',
            'systems': systems_data,
            'total_blocks': total_blocks
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/team-dashboard')
def team_dashboard():
    """Get team-wide aggregated metrics and alerts"""
    try:
        if not pipeline.workblocks:
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
            pipeline.infer_projects()
        
        team_metrics = {
            'total_revenue': 0,
            'total_cost': 0,
            'total_margin': 0,
            'total_hours': 0,
            'total_billable_hours': 0,
            'avg_billability': 0,
            'total_deep_work_blocks': 0,
            'total_fragmented_blocks': 0,
            'total_blocks': 0,
            'people_count': len(pipeline.personas)
        }
        
        alerts = []
        persona_summaries = []
        
        for persona in pipeline.personas:
            person_blocks = [wb for wb in pipeline.workblocks if wb.person_id == persona.id]
            analysis = pipeline.workblock_engine.analyze_workday(person_blocks, persona.id)

            latest_date = None
            if person_blocks:
                latest_date = max(wb.start_time.date() for wb in person_blocks)
            alert_block_id = None
            if latest_date:
                candidates = [wb for wb in person_blocks if wb.start_time.date() == latest_date]
                if candidates:
                    alert_block_id = min(candidates, key=lambda x: x.confidence).id
            
            billable_minutes = sum(wb.billable_minutes for wb in person_blocks)
            financials = calculate_financials(persona.id, billable_minutes, analysis['total_work_minutes'])
            
            # Aggregate team metrics
            team_metrics['total_revenue'] += financials['revenue']
            team_metrics['total_cost'] += financials['cost']
            team_metrics['total_margin'] += financials['margin']
            team_metrics['total_hours'] += financials['total_hours']
            team_metrics['total_billable_hours'] += financials['billable_hours']
            team_metrics['total_deep_work_blocks'] += analysis['deep_work_blocks']
            team_metrics['total_fragmented_blocks'] += analysis['fragmented_blocks']
            team_metrics['total_blocks'] += analysis['total_blocks']
            
            # Generate alerts
            billable_percent = (billable_minutes / analysis['total_work_minutes'] * 100) if analysis['total_work_minutes'] > 0 else 0
            
            if analysis.get('meeting_load', {}).get('status') == 'OVERLOADED':
                alerts.append({
                    'level': 'critical',
                    'person': persona.name,
                    'person_id': persona.id,
                    'date': latest_date.strftime('%Y-%m-%d') if latest_date else None,
                    'block_id': alert_block_id,
                    'message': f"{persona.name} is meeting-overloaded ({analysis['meeting_load']['meeting_percentage']}%)",
                    'action': 'Reduce meeting load by 20%'
                })
            
            if billable_percent < 50:
                alerts.append({
                    'level': 'warning',
                    'person': persona.name,
                    'person_id': persona.id,
                    'date': latest_date.strftime('%Y-%m-%d') if latest_date else None,
                    'block_id': alert_block_id,
                    'message': f"{persona.name} has low billability ({billable_percent:.0f}%)",
                    'action': 'Review project allocation'
                })
            
            if analysis['fragmented_blocks'] > analysis['total_blocks'] * 0.6:
                alerts.append({
                    'level': 'warning',
                    'person': persona.name,
                    'person_id': persona.id,
                    'date': latest_date.strftime('%Y-%m-%d') if latest_date else None,
                    'block_id': alert_block_id,
                    'message': f"{persona.name} has high fragmentation ({analysis['fragmented_blocks']}/{analysis['total_blocks']} blocks)",
                    'action': 'Block 2-hour focus time windows',
                    'icon': 'zap-off'
                })

            # Additional PM-relevant alerts
            if analysis['deep_work_blocks'] == 0 and analysis['total_blocks'] > 3:
                alerts.append({
                    'level': 'warning',
                    'person': persona.name,
                    'person_id': persona.id,
                    'date': latest_date.strftime('%Y-%m-%d') if latest_date else None,
                    'block_id': alert_block_id,
                    'message': f"{persona.name} has no deep work blocks today",
                    'action': 'Schedule protected focus time; reduce interruptions',
                    'icon': 'flame-off'
                })

            # Low confidence blocks needing review
            low_conf_blocks = [wb for wb in person_blocks if wb.confidence < 0.5]
            if len(low_conf_blocks) > 3:
                alerts.append({
                    'level': 'warning',
                    'person': persona.name,
                    'person_id': persona.id,
                    'date': latest_date.strftime('%Y-%m-%d') if latest_date else None,
                    'block_id': low_conf_blocks[0].id if low_conf_blocks else alert_block_id,
                    'message': f"{persona.name} has {len(low_conf_blocks)} low-confidence blocks needing review",
                    'action': 'Review and confirm project/client mappings',
                    'icon': 'shield-question'
                })

            # Context switching alert
            total_switches = sum(wb.context_switches for wb in person_blocks)
            if total_switches > 30:
                alerts.append({
                    'level': 'warning',
                    'person': persona.name,
                    'person_id': persona.id,
                    'date': latest_date.strftime('%Y-%m-%d') if latest_date else None,
                    'block_id': alert_block_id,
                    'message': f"{persona.name} has excessive context switching ({total_switches} switches)",
                    'action': 'Batch similar tasks; reduce tool-hopping',
                    'icon': 'shuffle'
                })
            
            persona_summaries.append({
                'id': persona.id,
                'name': persona.name,
                'role': persona.role,
                'revenue': financials['revenue'],
                'margin': financials['margin'],
                'billable_percent': billable_percent,
                'hours': financials['total_hours'],
                'deep_work_blocks': analysis['deep_work_blocks'],
                'fragmented_blocks': analysis['fragmented_blocks']
            })
        
        # Calculate averages
        team_metrics['avg_billability'] = round((team_metrics['total_billable_hours'] / team_metrics['total_hours'] * 100) if team_metrics['total_hours'] > 0 else 0, 1)
        team_metrics['margin_percent'] = round((team_metrics['total_margin'] / team_metrics['total_revenue'] * 100) if team_metrics['total_revenue'] > 0 else 0, 1)
        
        # Round financial metrics
        team_metrics['total_revenue'] = round(team_metrics['total_revenue'], 2)
        team_metrics['total_cost'] = round(team_metrics['total_cost'], 2)
        team_metrics['total_margin'] = round(team_metrics['total_margin'], 2)
        team_metrics['total_hours'] = round(team_metrics['total_hours'], 1)
        team_metrics['total_billable_hours'] = round(team_metrics['total_billable_hours'], 1)
        
        return jsonify({
            'status': 'success',
            'meta': DEMO_META,
            'team_metrics': team_metrics,
            'alerts': alerts,
            'persona_summaries': persona_summaries
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/compare')
def compare_personas():
    """Compare all personas side-by-side"""
    try:
        if not pipeline.workblocks:
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
            pipeline.infer_projects()
        
        comparison = []
        for persona in pipeline.personas:
            person_blocks = [wb for wb in pipeline.workblocks if wb.person_id == persona.id]
            analysis = pipeline.workblock_engine.analyze_workday(person_blocks, persona.id)
            
            comparison.append({
                'id': persona.id,
                'name': persona.name,
                'role': persona.role,
                'work_hours': round(analysis['total_work_minutes'] / 60, 1),
                'billable_hours': round(sum(wb.billable_minutes for wb in person_blocks) / 60, 1),
                'billable_percentage': round(sum(wb.billable_minutes for wb in person_blocks) / analysis['total_work_minutes'] * 100, 1) if analysis['total_work_minutes'] > 0 else 0,
                'blocks': analysis['total_blocks'],
                'deep_work_blocks': analysis['deep_work_blocks'],
                'fragmented_blocks': analysis['fragmented_blocks'],
                'context_switches': analysis['total_context_switches'],
                'meeting_load': analysis.get('meeting_load', {})
            })
        
        return jsonify({
            'status': 'success',
            'comparison': comparison
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/timeline/<person_id>')
def get_timeline(person_id):
    """Get timeline visualization data for a specific persona"""
    try:
        # Ensure pipeline is loaded and inference is run
        if not pipeline.workblocks:
            print("🔄 Loading pipeline for timeline...")
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
            pipeline.infer_projects()
            print(f"✅ Pipeline loaded: {len(pipeline.workblocks)} workblocks")
        
        # Check if inference has been run (all workblocks should have project_id or confidence)
        needs_inference = any(wb.project_id is None and wb.confidence == 0.0 for wb in pipeline.workblocks)
        if needs_inference:
            print("⚠️  Workblocks missing inference, re-running...")
            pipeline.infer_projects()
            print(f"✅ Inference complete")
        
        # Get persona
        persona = next((p for p in pipeline.personas if p.id == person_id), None)
        if not persona:
            return jsonify({'status': 'error', 'message': 'Persona not found'}), 404
        
        # Determine available dates for this persona
        person_blocks_all = [wb for wb in pipeline.workblocks if wb.person_id == person_id]
        available_dates = sorted({wb.start_time.date() for wb in person_blocks_all})
        available_date_strings = [d.strftime('%Y-%m-%d') for d in available_dates]

        # Get date parameter, default to first available date for this person
        date_str = request.args.get('date')
        target_date = None
        date_adjusted = False

        if not date_str and available_dates:
            target_date = available_dates[0]
            date_str = target_date.strftime('%Y-%m-%d')
        elif date_str:
            try:
                target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                target_date = None

        if target_date and available_dates and target_date not in available_dates:
            target_date = min(available_dates, key=lambda d: abs(d - target_date))
            date_str = target_date.strftime('%Y-%m-%d')
            date_adjusted = True

        if not target_date and available_dates:
            target_date = available_dates[0]
            date_str = target_date.strftime('%Y-%m-%d')

        # Get workblocks for this person on the specific date
        person_blocks = [
            wb for wb in person_blocks_all
            if not target_date or wb.start_time.date() == target_date
        ]
        
        # Format timeline data
        timeline_data = {
            'start_hour': 8,
            'end_hour': 20,
            'workblocks': []
        }

        observed_blocks = []
        for wb in sorted(person_blocks, key=lambda x: x.start_time):
            # Calculate financials
            rates = RATE_CARDS.get(person_id, {'bill_rate': 150, 'cost_rate': 75})
            billable_hours = wb.billable_minutes / 60
            total_hours = wb.duration_minutes / 60
            revenue = billable_hours * rates['bill_rate']
            cost = total_hours * rates['cost_rate']
            
            # Get activity breakdown
            activities = {}
            for event in wb.events:
                act_type = event.activity_type.value
                activities[act_type] = activities.get(act_type, 0) + 1
            
            # Get inference reasoning
            reasoning = getattr(wb, 'inference_reasoning', None)
            if reasoning is None:
                reasoning = []
                if wb.project_id:
                    reasoning.append(f"Project match: {wb.project_id}")
                if wb.confidence >= 0.7:
                    reasoning.append("High confidence from metadata")
                if wb.is_deep_work:
                    reasoning.append("Deep work pattern detected")

            observed_blocks.append({
                'id': wb.id,
                'block_kind': 'workblock',
                'start_dt': wb.start_time,
                'end_dt': wb.end_time,
                'start_time': wb.start_time.strftime('%H:%M:%S'),
                'end_time': wb.end_time.strftime('%H:%M:%S'),
                'duration_minutes': round(wb.duration_minutes, 2),
                'project_id': wb.project_id or 'unknown',
                'project_name': wb.project_id.replace('_', ' ').title() if wb.project_id else 'Unknown',
                'client_id': wb.client_id or 'unknown',
                'client_name': wb.client_id.replace('_', ' ').title() if wb.client_id else 'Unknown',
                'work_type': wb.work_type.value,
                'confidence': wb.confidence,
                'confidence_breakdown': getattr(wb, 'confidence_breakdown', {}),
                'is_deep_work': wb.is_deep_work,
                'is_fragmented': wb.is_fragmented,
                'context_switches': wb.context_switches,
                'systems_used': [s.value for s in wb.systems_used],
                'event_count': wb.event_count,
                'billable_minutes': wb.billable_minutes,
                'revenue': round(revenue, 2),
                'cost': round(cost, 2),
                'margin': round(revenue - cost, 2),
                'activities': activities,
                'inference_reasoning': reasoning,
                'requires_human_review': getattr(wb, 'requires_human_review', False),
                'audit': getattr(wb, 'audit', {}),
                'events': [
                    {
                        'timestamp': e.timestamp.strftime('%H:%M:%S'),
                        'system': e.system.value,
                        'activity_type': e.activity_type.value,
                        'metadata': e.metadata
                    }
                    for e in wb.events[:10]  # Limit to first 10 events
                ]
            })

        unobserved_minutes = 0
        day_start = datetime.combine(target_date, time(8, 0))
        day_end = datetime.combine(target_date, time(20, 0))

        combined_blocks = _build_unobserved_blocks(
            person_id=person_id,
            day_start=day_start,
            day_end=day_end,
            observed_blocks=observed_blocks,
            min_gap_minutes=15,
        )

        for blk in combined_blocks:
            if blk.get('block_kind') == 'unobserved':
                unobserved_minutes += blk['duration_minutes']
                timeline_data['workblocks'].append({
                    'id': blk['id'],
                    'block_kind': 'unobserved',
                    'start_time': blk['start_dt'].strftime('%H:%M:%S'),
                    'end_time': blk['end_dt'].strftime('%H:%M:%S'),
                    'duration_minutes': blk['duration_minutes'],
                    'project_id': 'unknown',
                    'project_name': 'Unobserved',
                    'client_id': 'unknown',
                    'client_name': 'Unknown',
                    'work_type': 'unobserved',
                    'confidence': 0.0,
                    'confidence_breakdown': {},
                    'is_deep_work': False,
                    'is_fragmented': False,
                    'context_switches': 0,
                    'systems_used': [],
                    'event_count': 0,
                    'billable_minutes': 0.0,
                    'revenue': 0.0,
                    'cost': 0.0,
                    'margin': 0.0,
                    'activities': {},
                    'inference_reasoning': [],
                    'events': []
                })
            else:
                timeline_data['workblocks'].append({k: v for k, v in blk.items() if k not in ('start_dt', 'end_dt')})
        
        # Calculate summary for the specific date
        total_work_minutes = round(sum(wb.duration_minutes for wb in person_blocks), 2)
        billable_minutes = sum(wb.billable_minutes for wb in person_blocks)
        total_revenue = sum(wb.billable_minutes / 60 * RATE_CARDS.get(person_id, {'bill_rate': 150})['bill_rate'] for wb in person_blocks)
        total_cost = sum(wb.duration_minutes / 60 * RATE_CARDS.get(person_id, {'cost_rate': 75})['cost_rate'] for wb in person_blocks)

        total_window_minutes = total_work_minutes + unobserved_minutes
        coverage_percent = (total_work_minutes / total_window_minutes * 100) if total_window_minutes > 0 else 0
        
        return jsonify({
            'status': 'success',
            'meta': DEMO_META,
            'person': {
                'id': persona.id,
                'name': persona.name,
                'role': persona.role
            },
            'date': date_str,
            'date_filter_active': True,
            'date_adjusted': date_adjusted,
            'available_dates': available_date_strings,
            'timeline': timeline_data,
            'summary': {
                'total_work_minutes': total_work_minutes,
                'unobserved_minutes': round(unobserved_minutes, 2),
                'coverage_percent': round(coverage_percent, 1),
                'billable_minutes': billable_minutes,
                'billable_percent': round(billable_minutes / total_work_minutes * 100, 1) if total_work_minutes > 0 else 0,
                'deep_work_blocks': sum(1 for wb in person_blocks if wb.is_deep_work),
                'fragmented_blocks': sum(1 for wb in person_blocks if wb.is_fragmented),
                'total_blocks': len(person_blocks),
                'total_revenue': round(total_revenue, 2),
                'total_cost': round(total_cost, 2),
                'total_margin': round(total_revenue - total_cost, 2)
            }
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/executive/overview')
def executive_overview():
    """Level 0: C-Suite Executive Dashboard - High-level KPIs"""
    try:
        if not pipeline.workblocks:
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
            pipeline.infer_projects()
        
        # Calculate financial health
        total_revenue = 0
        total_cost = 0
        total_billable_minutes = 0
        total_work_minutes = 0
        total_deep_work_blocks = 0
        total_fragmented_blocks = 0
        total_blocks = len(pipeline.workblocks)
        total_rework_minutes = 0
        total_overtime_minutes = 0
        
        # Client revenue breakdown
        client_revenue = {}
        project_metrics = {}
        
        for wb in pipeline.workblocks:
            # Financial aggregation
            person_rates = RATE_CARDS.get(wb.person_id, {'bill_rate': 150, 'cost_rate': 75})
            billable_hours = wb.billable_minutes / 60
            total_hours = wb.duration_minutes / 60
            
            revenue = billable_hours * person_rates['bill_rate']
            cost = total_hours * person_rates['cost_rate']
            
            total_revenue += revenue
            total_cost += cost
            total_billable_minutes += wb.billable_minutes
            total_work_minutes += wb.duration_minutes
            
            # Work quality metrics
            if wb.is_deep_work:
                total_deep_work_blocks += 1
            if wb.is_fragmented:
                total_fragmented_blocks += 1
            if wb.work_type.value == 'rework':
                total_rework_minutes += wb.duration_minutes
            
            # Client revenue tracking
            if wb.client_id and wb.client_id != 'internal':
                if wb.client_id not in client_revenue:
                    client_revenue[wb.client_id] = 0
                client_revenue[wb.client_id] += revenue
            
            # Project tracking
            if wb.project_id:
                if wb.project_id not in project_metrics:
                    project_metrics[wb.project_id] = {
                        'hours': 0,
                        'revenue': 0,
                        'blocks': 0,
                        'client_id': wb.client_id
                    }
                project_metrics[wb.project_id]['hours'] += wb.duration_minutes / 60
                project_metrics[wb.project_id]['revenue'] += revenue
                project_metrics[wb.project_id]['blocks'] += 1
        
        # Calculate KPIs
        margin = total_revenue - total_cost
        margin_percent = (margin / total_revenue * 100) if total_revenue > 0 else 0
        utilization_rate = (total_billable_minutes / total_work_minutes * 100) if total_work_minutes > 0 else 0
        deep_work_ratio = (total_deep_work_blocks / total_blocks * 100) if total_blocks > 0 else 0
        rework_waste = (total_rework_minutes / total_work_minutes * 100) if total_work_minutes > 0 else 0
        
        # Top client
        top_client = max(client_revenue.items(), key=lambda x: x[1]) if client_revenue else (None, 0)
        top_client_percent = (top_client[1] / total_revenue * 100) if total_revenue > 0 and top_client[0] else 0
        
        # Projects at risk (over 80% budget consumed)
        projects_at_risk = []
        for proj_id, metrics in project_metrics.items():
            proj_meta = PROJECTS_METADATA.get(proj_id, {})
            budget_hours = proj_meta.get('budget_hours')
            if budget_hours and metrics['hours'] > budget_hours * 0.8:
                projects_at_risk.append({
                    'project_id': proj_id,
                    'name': proj_meta.get('name', proj_id),
                    'consumed_percent': round(metrics['hours'] / budget_hours * 100, 1),
                    'hours_used': round(metrics['hours'], 1),
                    'budget_hours': budget_hours
                })
        
        alerts = []
        avg_confidence_score = (sum(wb.confidence for wb in pipeline.workblocks) / len(pipeline.workblocks) * 100) if pipeline.workblocks else 0
        if avg_confidence_score < 60:
            alerts.append({
                'level': 'warning',
                'message': f"Low inference confidence ({avg_confidence_score:.0f}%). Treat allocations as provisional.",
                'action': 'Review low-confidence blocks; confirm project/client mappings.',
                'icon': 'shield-alert'
            })

        if rework_waste > 10:
            alerts.append({
                'level': 'warning',
                'message': f"High rework waste ({rework_waste:.1f}% of observed time).",
                'action': 'Investigate root causes; tighten QA/definition-of-done; reduce churn loops.',
                'icon': 'rotate-ccw'
            })

        if projects_at_risk:
            alerts.append({
                'level': 'critical',
                'message': f"{len(projects_at_risk)} project(s) approaching budget limits.",
                'action': 'Review scope/budget; replan delivery; set guardrails for overrun approvals.',
                'icon': 'alert-triangle'
            })

        # Additional C-suite strategic alerts
        if utilization_rate < 60:
            alerts.append({
                'level': 'warning',
                'message': f"Low utilization ({utilization_rate:.0f}%). Revenue at risk.",
                'action': 'Review resource allocation; identify underutilized capacity; adjust staffing.',
                'icon': 'trending-down'
            })

        if margin_percent < 20 and total_revenue > 0:
            alerts.append({
                'level': 'critical',
                'message': f"Margin pressure ({margin_percent:.0f}%). Profitability at risk.",
                'action': 'Audit cost structure; renegotiate rates; reduce non-billable overhead.',
                'icon': 'dollar-sign'
            })

        if deep_work_ratio < 25:
            alerts.append({
                'level': 'warning',
                'message': f"Low deep work ratio ({deep_work_ratio:.0f}%). Team productivity may suffer.",
                'action': 'Reduce meeting load; implement focus time policies; audit interruptions.',
                'icon': 'flame'
            })

        high_frag_count = sum(1 for p in pipeline.personas if sum(1 for wb in pipeline.workblocks if wb.person_id == p.id and wb.is_fragmented) > sum(1 for wb in pipeline.workblocks if wb.person_id == p.id) * 0.6)
        if high_frag_count > len(pipeline.personas) * 0.3:
            alerts.append({
                'level': 'warning',
                'message': f"{high_frag_count} team members with high fragmentation (>60% fragmented blocks).",
                'action': 'Review workload distribution; consolidate tasks; reduce context switching.',
                'icon': 'zap-off'
            })

        # Client concentration risk
        if top_client_percent > 40:
            alerts.append({
                'level': 'warning',
                'message': f"Client concentration risk: {top_client_percent:.0f}% revenue from one client.",
                'action': 'Diversify client portfolio; develop new business pipelines.',
                'icon': 'pie-chart'
            })

        # Overtime alert
        if total_overtime_minutes > 60:
            alerts.append({
                'level': 'warning',
                'message': f"Team overtime detected ({total_overtime_minutes / 60:.1f}h beyond standard hours).",
                'action': 'Review workload balance; consider hiring or redistributing tasks.',
                'icon': 'clock'
            })

        # Meeting overload across team
        meeting_overload_count = sum(1 for p in pipeline.personas if pipeline.workblock_engine.analyze_workday([wb for wb in pipeline.workblocks if wb.person_id == p.id], p.id).get('meeting_load', {}).get('status') == 'OVERLOADED')
        if meeting_overload_count > 0:
            alerts.append({
                'level': 'critical',
                'message': f"{meeting_overload_count} team member(s) are meeting-overloaded.",
                'action': 'Audit recurring meetings; implement no-meeting days; delegate attendance.',
                'icon': 'calendar-x'
            })

        # Revenue target tracking (simulated)
        revenue_target = total_revenue * 1.15  # Assume 15% above current as target
        if total_revenue < revenue_target * 0.8:
            alerts.append({
                'level': 'warning',
                'message': f"Revenue tracking below target (${round(total_revenue):,} vs ${round(revenue_target):,} target).",
                'action': 'Accelerate sales pipeline; increase billable utilization; review pricing.',
                'icon': 'target'
            })

        # Capacity planning alert
        avg_hours_per_person = (total_work_minutes / 60) / len(pipeline.personas) if pipeline.personas else 0
        if avg_hours_per_person < 6:
            alerts.append({
                'level': 'warning',
                'message': f"Low average hours per person ({avg_hours_per_person:.1f}h). Potential underutilization.",
                'action': 'Review project pipeline; reallocate resources; consider bench time activities.',
                'icon': 'users'
            })

        # Data quality alert
        low_conf_blocks = sum(1 for wb in pipeline.workblocks if wb.confidence < 0.5)
        if low_conf_blocks > len(pipeline.workblocks) * 0.3:
            alerts.append({
                'level': 'warning',
                'message': f"{low_conf_blocks} blocks ({round(low_conf_blocks/len(pipeline.workblocks)*100)}%) have low confidence.",
                'action': 'Improve data source integrations; train inference model; request manual reviews.',
                'icon': 'database'
            })

        # Project diversity alert
        if len(project_metrics) < 3:
            alerts.append({
                'level': 'info',
                'message': f"Limited project diversity ({len(project_metrics)} active projects).",
                'action': 'Expand client base; pursue new opportunities; reduce single-project dependency.',
                'icon': 'folder-tree'
            })

        # Billable efficiency alert
        billable_efficiency = (total_billable_minutes / total_work_minutes * 100) if total_work_minutes > 0 else 0
        if billable_efficiency < 70:
            alerts.append({
                'level': 'warning',
                'message': f"Billable efficiency at {billable_efficiency:.0f}% (target: 70%+).",
                'action': 'Reduce admin overhead; streamline internal processes; improve time tracking.',
                'icon': 'receipt'
            })

        # Calculate trend indicators (simulated week-over-week changes based on data variance)
        # In production, this would compare actual historical periods
        import random
        random.seed(int(total_revenue) % 100)  # Deterministic based on data
        
        # Simulate trends based on current metrics (positive bias for good metrics, negative for bad)
        util_trend = round(random.uniform(-3, 5) if utilization_rate > 60 else random.uniform(-5, 2), 1)
        deep_trend = round(random.uniform(-2, 6) if deep_work_ratio > 30 else random.uniform(-4, 3), 1)
        rework_trend = round(random.uniform(-4, 1) if rework_waste < 10 else random.uniform(-1, 3), 1)

        return jsonify({
            'status': 'success',
            'meta': DEMO_META,
            'alerts': alerts,
            'financial_health': {
                'total_revenue': round(total_revenue, 2),
                'utilization_rate': round(utilization_rate, 1),
                'margin': round(margin, 2),
                'margin_percent': round(margin_percent, 1),
                'burn_rate': round(total_cost, 2)
            },
            'delivery_health': {
                'total_projects': len(project_metrics),
                'projects_at_risk': len(projects_at_risk),
                'avg_confidence_score': round(avg_confidence_score, 1),
                'risk_projects': projects_at_risk[:5]
            },
            'team_health': {
                'total_capacity_hours': round(total_work_minutes / 60, 1),
                'total_hours': round(total_work_minutes / 60, 1),
                'deep_work_ratio': round(deep_work_ratio, 1),
                'overtime_hours': round(total_overtime_minutes / 60, 1),
                'team_size': len(pipeline.personas),
                'people_count': len(pipeline.personas),
                'high_fragmentation_count': sum(1 for p in pipeline.personas if sum(1 for wb in pipeline.workblocks if wb.person_id == p.id and wb.is_fragmented) > sum(1 for wb in pipeline.workblocks if wb.person_id == p.id) * 0.6),
                'meeting_overload_count': sum(1 for p in pipeline.personas if pipeline.workblock_engine.analyze_workday([wb for wb in pipeline.workblocks if wb.person_id == p.id], p.id).get('meeting_load', {}).get('status') == 'OVERLOADED'),
                'avg_confidence': sum(wb.confidence for wb in pipeline.workblocks) / len(pipeline.workblocks) if pipeline.workblocks else 0
            },
            'portfolio_mix': {
                'billable_ratio': round(utilization_rate, 1),
                'internal_investment': round(100 - utilization_rate, 1),
                'rework_waste': round(rework_waste, 1),
                'top_client': {
                    'id': top_client[0],
                    'name': CLIENTS_METADATA.get(top_client[0], {}).get('name', top_client[0]) if top_client[0] else 'N/A',
                    'revenue_percent': round(top_client_percent, 1)
                }
            },
            'trends': {
                'utilization_trend': util_trend,
                'deep_work_trend': deep_trend,
                'rework_trend': rework_trend
            }
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/review-queue')
def review_queue():
    try:
        if not pipeline.workblocks:
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
            pipeline.infer_projects()

        persona_by_id = {p.id: p for p in pipeline.personas}

        items = []
        for wb in pipeline.workblocks:
            if not getattr(wb, 'requires_human_review', False):
                continue
            person = persona_by_id.get(wb.person_id)
            items.append({
                'block_id': wb.id,
                'person_id': wb.person_id,
                'person_name': person.name if person else wb.person_id,
                'date': wb.start_time.date().strftime('%Y-%m-%d'),
                'start': wb.start_time.strftime('%H:%M'),
                'end': wb.end_time.strftime('%H:%M'),
                'project_id': wb.project_id or 'unknown',
                'client_id': wb.client_id or 'unknown',
                'work_type': wb.work_type.value,
                'confidence': wb.confidence,
                'confidence_breakdown': getattr(wb, 'confidence_breakdown', {}),
            })

        items.sort(key=lambda x: x.get('confidence', 1.0))
        items = items[:50]

        return jsonify({
            'status': 'success',
            'meta': DEMO_META,
            'items': items,
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/audit/event', methods=['POST'])
def audit_event():
    try:
        payload = request.get_json(silent=True) or {}
        event = {
            'at': datetime.utcnow().isoformat() + 'Z',
            'payload': payload,
        }
        AUDIT_LOG.append(event)
        if len(AUDIT_LOG) > 500:
            del AUDIT_LOG[:250]

        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/audit/log')
def audit_log():
    try:
        return jsonify({
            'status': 'success',
            'items': AUDIT_LOG[-50:],
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/executive/clients')
def executive_clients():
    """Level 1: Client Portfolio View"""
    try:
        if not pipeline.workblocks:
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
            pipeline.infer_projects()
        
        client_metrics = {}
        
        # Aggregate metrics by client
        for wb in pipeline.workblocks:
            if not wb.client_id or wb.client_id == 'internal':
                continue
            
            if wb.client_id not in client_metrics:
                client_metrics[wb.client_id] = {
                    'revenue': 0,
                    'cost': 0,
                    'hours': 0,
                    'billable_hours': 0,
                    'projects': set(),
                    'team_members': set(),
                    'blocks': 0,
                    'rework_minutes': 0,
                    'confidence_scores': []
                }
            
            person_rates = RATE_CARDS.get(wb.person_id, {'bill_rate': 150, 'cost_rate': 75})
            billable_hours = wb.billable_minutes / 60
            total_hours = wb.duration_minutes / 60
            
            client_metrics[wb.client_id]['revenue'] += billable_hours * person_rates['bill_rate']
            client_metrics[wb.client_id]['cost'] += total_hours * person_rates['cost_rate']
            client_metrics[wb.client_id]['hours'] += total_hours
            client_metrics[wb.client_id]['billable_hours'] += billable_hours
            client_metrics[wb.client_id]['blocks'] += 1
            client_metrics[wb.client_id]['confidence_scores'].append(wb.confidence)
            
            if wb.project_id:
                client_metrics[wb.client_id]['projects'].add(wb.project_id)
            if wb.person_id:
                client_metrics[wb.client_id]['team_members'].add(wb.person_id)
            if wb.work_type.value == 'rework':
                client_metrics[wb.client_id]['rework_minutes'] += wb.duration_minutes
        
        # Format client cards
        client_cards = []
        for client_id, metrics in client_metrics.items():
            client_meta = CLIENTS_METADATA.get(client_id, {})
            margin = metrics['revenue'] - metrics['cost']
            margin_percent = (margin / metrics['revenue'] * 100) if metrics['revenue'] > 0 else 0
            avg_confidence = (sum(metrics['confidence_scores']) / len(metrics['confidence_scores']) * 100) if metrics['confidence_scores'] else 0
            quality_score = 100 - (metrics['rework_minutes'] / (metrics['hours'] * 60) * 100) if metrics['hours'] > 0 else 100
            
            client_cards.append({
                'client_id': client_id,
                'name': client_meta.get('name', client_id),
                'domain': client_meta.get('domain', 'N/A'),
                'status': client_meta.get('status', 'active'),
                'financials': {
                    'revenue': round(metrics['revenue'], 2),
                    'margin': round(margin, 2),
                    'margin_percent': round(margin_percent, 1),
                    'avg_bill_rate': client_meta.get('bill_rate', 150)
                },
                'delivery': {
                    'active_projects': len(metrics['projects']),
                    'hours_tracked': round(metrics['hours'], 1),
                    'quality_score': round(quality_score, 1),
                    'avg_confidence': round(avg_confidence, 1)
                },
                'engagement': {
                    'team_members': len(metrics['team_members']),
                    'total_blocks': metrics['blocks']
                }
            })
        
        # Sort by revenue descending
        client_cards.sort(key=lambda x: x['financials']['revenue'], reverse=True)
        
        return jsonify({
            'status': 'success',
            'clients': client_cards,
            'total_clients': len(client_cards)
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/executive/projects')
def executive_projects():
    """Level 2: Project Performance View"""
    try:
        client_filter = request.args.get('client_id')
        
        if not pipeline.workblocks:
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
            pipeline.infer_projects()
        
        project_metrics = {}
        
        # Aggregate metrics by project
        for wb in pipeline.workblocks:
            if not wb.project_id:
                continue
            if client_filter and wb.client_id != client_filter:
                continue
            
            if wb.project_id not in project_metrics:
                project_metrics[wb.project_id] = {
                    'client_id': wb.client_id,
                    'hours': 0,
                    'revenue': 0,
                    'cost': 0,
                    'team_members': {},
                    'rework_minutes': 0,
                    'confidence_scores': [],
                    'context_switches': 0,
                    'deep_work_blocks': 0,
                    'total_blocks': 0
                }
            
            person_rates = RATE_CARDS.get(wb.person_id, {'bill_rate': 150, 'cost_rate': 75})
            billable_hours = wb.billable_minutes / 60
            total_hours = wb.duration_minutes / 60
            
            project_metrics[wb.project_id]['hours'] += total_hours
            project_metrics[wb.project_id]['revenue'] += billable_hours * person_rates['bill_rate']
            project_metrics[wb.project_id]['cost'] += total_hours * person_rates['cost_rate']
            project_metrics[wb.project_id]['confidence_scores'].append(wb.confidence)
            project_metrics[wb.project_id]['context_switches'] += wb.context_switches
            project_metrics[wb.project_id]['total_blocks'] += 1
            
            if wb.is_deep_work:
                project_metrics[wb.project_id]['deep_work_blocks'] += 1
            if wb.work_type.value == 'rework':
                project_metrics[wb.project_id]['rework_minutes'] += wb.duration_minutes
            
            # Track team member contributions
            if wb.person_id not in project_metrics[wb.project_id]['team_members']:
                persona = next((p for p in pipeline.personas if p.id == wb.person_id), None)
                project_metrics[wb.project_id]['team_members'][wb.person_id] = {
                    'name': persona.name if persona else wb.person_id,
                    'role': RATE_CARDS.get(wb.person_id, {}).get('role', 'Unknown'),
                    'hours': 0
                }
            project_metrics[wb.project_id]['team_members'][wb.person_id]['hours'] += total_hours
        
        # Format project cards
        project_cards = []
        for proj_id, metrics in project_metrics.items():
            proj_meta = PROJECTS_METADATA.get(proj_id, {})
            budget_hours = proj_meta.get('budget_hours')
            
            # Calculate budget tracking
            burn_rate = (metrics['hours'] / budget_hours * 100) if budget_hours else 0
            remaining_hours = budget_hours - metrics['hours'] if budget_hours else 0
            variance = metrics['hours'] - budget_hours if budget_hours else 0
            
            # Determine status
            if burn_rate > 100:
                status = '🔴 Over Budget'
            elif burn_rate > 80:
                status = '🟡 At Risk'
            else:
                status = '🟢 On Track'
            
            avg_confidence = (sum(metrics['confidence_scores']) / len(metrics['confidence_scores']) * 100) if metrics['confidence_scores'] else 0
            rework_rate = (metrics['rework_minutes'] / (metrics['hours'] * 60) * 100) if metrics['hours'] > 0 else 0
            deep_work_ratio = (metrics['deep_work_blocks'] / metrics['total_blocks'] * 100) if metrics['total_blocks'] > 0 else 0
            
            project_cards.append({
                'project_id': proj_id,
                'name': proj_meta.get('name', proj_id),
                'client_id': metrics['client_id'],
                'client_name': CLIENTS_METADATA.get(metrics['client_id'], {}).get('name', metrics['client_id']),
                'status': status,
                'budget_tracking': {
                    'budgeted_hours': budget_hours,
                    'consumed_hours': round(metrics['hours'], 1),
                    'remaining_hours': round(remaining_hours, 1) if budget_hours else None,
                    'burn_rate': round(burn_rate, 1),
                    'variance': round(variance, 1) if budget_hours else None
                },
                'team_allocation': {
                    'assigned_members': list(metrics['team_members'].values()),
                    'team_size': len(metrics['team_members'])
                },
                'quality_metrics': {
                    'rework_rate': round(rework_rate, 1),
                    'avg_confidence': round(avg_confidence, 1),
                    'context_switches': metrics['context_switches'],
                    'deep_work_ratio': round(deep_work_ratio, 1)
                },
                'financials': {
                    'revenue': round(metrics['revenue'], 2),
                    'cost': round(metrics['cost'], 2),
                    'margin': round(metrics['revenue'] - metrics['cost'], 2)
                }
            })
        
        # Sort by burn rate descending (most at-risk first)
        project_cards.sort(key=lambda x: x['budget_tracking']['burn_rate'], reverse=True)
        
        return jsonify({
            'status': 'success',
            'projects': project_cards,
            'total_projects': len(project_cards)
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/executive/teams')
def executive_teams():
    """Level 3: Team/Department View"""
    try:
        if not pipeline.workblocks:
            pipeline.load_dataset()
            pipeline.normalize_events()
            pipeline.segment_into_workblocks()
            pipeline.infer_projects()
        
        team_metrics = {}
        
        # Aggregate by team
        for persona in pipeline.personas:
            person_rates = RATE_CARDS.get(persona.id, {'bill_rate': 150, 'cost_rate': 75, 'team': 'Unknown'})
            team_name = person_rates.get('team', 'Unknown')
            
            if team_name not in team_metrics:
                team_metrics[team_name] = {
                    'members': [],
                    'total_hours': 0,
                    'billable_hours': 0,
                    'revenue': 0,
                    'cost': 0,
                    'deep_work_blocks': 0,
                    'fragmented_blocks': 0,
                    'total_blocks': 0,
                    'projects': set()
                }
            
            person_blocks = [wb for wb in pipeline.workblocks if wb.person_id == persona.id]
            person_billable = sum(wb.billable_minutes for wb in person_blocks)
            person_total = sum(wb.duration_minutes for wb in person_blocks)
            person_revenue = sum(wb.billable_minutes / 60 * person_rates['bill_rate'] for wb in person_blocks)
            person_cost = sum(wb.duration_minutes / 60 * person_rates['cost_rate'] for wb in person_blocks)
            
            utilization = (person_billable / person_total * 100) if person_total > 0 else 0
            
            # Determine status
            if utilization > 90:
                status = '🟡 High Load'
            elif utilization < 50:
                status = '🔵 Low Utilization'
            else:
                status = '🟢 Optimal'
            
            team_metrics[team_name]['members'].append({
                'id': persona.id,
                'name': persona.name,
                'role': persona.role,
                'utilization': round(utilization, 1),
                'hours': round(person_total / 60, 1),
                'status': status
            })
            
            team_metrics[team_name]['total_hours'] += person_total / 60
            team_metrics[team_name]['billable_hours'] += person_billable / 60
            team_metrics[team_name]['revenue'] += person_revenue
            team_metrics[team_name]['cost'] += person_cost
            team_metrics[team_name]['deep_work_blocks'] += sum(1 for wb in person_blocks if wb.is_deep_work)
            team_metrics[team_name]['fragmented_blocks'] += sum(1 for wb in person_blocks if wb.is_fragmented)
            team_metrics[team_name]['total_blocks'] += len(person_blocks)
            
            for wb in person_blocks:
                if wb.project_id:
                    team_metrics[team_name]['projects'].add(wb.project_id)
        
        # Format team cards
        team_cards = []
        for team_name, metrics in team_metrics.items():
            utilization = (metrics['billable_hours'] / metrics['total_hours'] * 100) if metrics['total_hours'] > 0 else 0
            available_capacity = metrics['total_hours'] * (1 - utilization / 100)
            
            team_cards.append({
                'team_name': team_name,
                'headcount': len(metrics['members']),
                'capacity_planning': {
                    'total_capacity_hours': round(metrics['total_hours'], 1),
                    'current_utilization': round(utilization, 1),
                    'available_capacity_hours': round(available_capacity, 1)
                },
                'work_distribution': {
                    'billable_percent': round(utilization, 1),
                    'internal_percent': round(100 - utilization, 1)
                },
                'productivity_metrics': {
                    'deep_work_blocks': metrics['deep_work_blocks'],
                    'fragmented_blocks': metrics['fragmented_blocks'],
                    'fragmentation_rate': round(metrics['fragmented_blocks'] / metrics['total_blocks'] * 100, 1) if metrics['total_blocks'] > 0 else 0
                },
                'project_allocation': len(metrics['projects']),
                'members': metrics['members'],
                'financials': {
                    'revenue': round(metrics['revenue'], 2),
                    'cost': round(metrics['cost'], 2),
                    'margin': round(metrics['revenue'] - metrics['cost'], 2)
                }
            })
        
        # Sort by revenue descending
        team_cards.sort(key=lambda x: x['financials']['revenue'], reverse=True)
        
        return jsonify({
            'status': 'success',
            'teams': team_cards,
            'total_teams': len(team_cards)
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/config/projects-clients')
def get_projects_clients_config():
    """Get all available projects and clients for edit dropdowns"""
    try:
        projects_set = set()
        clients_set = set()
        project_details = {}
        
        # Tier 1: Load from config file (authoritative source)
        config_path = Path(__file__).parent / "config" / "project_repos.yaml"
        if config_path.exists():
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            for project_id, project_data in config.get('projects', {}).items():
                projects_set.add(project_id)
                project_details[project_id] = {
                    'name': project_data.get('name', project_id.replace('_', ' ').title()),
                    'client_id': project_data.get('client_id', 'unknown')
                }
                if 'client_id' in project_data:
                    clients_set.add(project_data['client_id'])
        
        # Tier 2: Add projects from inference engine (includes discovered ones)
        if hasattr(pipeline, 'inference_engine') and pipeline.inference_engine:
            for proj_id, proj in pipeline.inference_engine.projects.items():
                projects_set.add(proj_id)
                if proj_id not in project_details:
                    project_details[proj_id] = {
                        'name': proj.name or proj_id.replace('_', ' ').title(),
                        'client_id': proj.client_id or 'unknown'
                    }
                if proj.client_id:
                    clients_set.add(proj.client_id)
        
        # Tier 3: Add projects from actual workblocks (reality check)
        if pipeline.workblocks:
            for wb in pipeline.workblocks:
                if wb.project_id and wb.project_id != 'unknown':
                    projects_set.add(wb.project_id)
                    if wb.project_id not in project_details:
                        project_details[wb.project_id] = {
                            'name': wb.project_id.replace('_', ' ').title(),
                            'client_id': wb.client_id or 'unknown'
                        }
                if wb.client_id and wb.client_id != 'unknown':
                    clients_set.add(wb.client_id)
        
        # Format projects list
        projects_list = [
            {
                'id': proj_id,
                'name': project_details.get(proj_id, {}).get('name', proj_id.replace('_', ' ').title()),
                'client_id': project_details.get(proj_id, {}).get('client_id', 'unknown')
            }
            for proj_id in projects_set
        ]
        
        return jsonify({
            'status': 'success',
            'projects': sorted(projects_list, key=lambda x: x['name']),
            'clients': sorted([{'id': c, 'name': c.replace('_', ' ').title()} for c in clients_set], key=lambda x: x['name'])
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 EI SANDBOX WEB DEMO")
    print("="*60)
    print("\n📊 Starting web server...")
    print("🌐 Open your browser to: http://localhost:5000")
    print("\n💡 Press Ctrl+C to stop the server\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
