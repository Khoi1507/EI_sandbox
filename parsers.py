"""
System-specific parsers to normalize raw events into ActivityEvents
Each parser knows how to extract metadata from system-specific payloads
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from models import ActivityEvent, SystemType, ActivityType, WorkType


class EventParser:
    """Base class for system-specific parsers"""
    
    def parse(self, raw_event: Dict[str, Any]) -> Optional[ActivityEvent]:
        """Parse raw event into normalized ActivityEvent"""
        raise NotImplementedError


class SlackParser(EventParser):
    """Parse Slack Events API payloads (Dec 2025 schema)"""
    
    def parse(self, raw_event: Dict[str, Any]) -> Optional[ActivityEvent]:
        try:
            event_data = raw_event.get('data', {})
            event_obj = event_data.get('event', event_data)  # Handle both nested and flat structures
            
            # Extract metadata (NO content) - Dec 2025 Events API schema
            metadata = {
                # Core event fields
                'channel': event_obj.get('channel'),
                'channel_type': event_obj.get('channel_type', 'channel'),
                'event_type': event_obj.get('type'),
                'user': event_obj.get('user'),  # Dec 2025: user ID field
                # Wrapper fields (Dec 2025 schema)
                'team_id': event_data.get('team_id'),
                'api_app_id': event_data.get('api_app_id'),
                'event_id': event_data.get('event_id'),
                'event_time': event_data.get('event_time'),
                'event_context': event_data.get('event_context'),
                # Message metadata
                'has_thread': event_obj.get('thread_ts') is not None,
                'has_blocks': len(event_obj.get('blocks', [])) > 0,
                'has_reactions': len(event_obj.get('reactions', [])) > 0,
                'reaction_count': sum(r.get('count', 0) for r in event_obj.get('reactions', [])),
                'reply_count': event_obj.get('reply_count', 0),
                'message_length': len(event_obj.get('text', '')),
                'has_client_msg_id': event_obj.get('client_msg_id') is not None,
                'event_ts': event_obj.get('event_ts'),
                'ts': event_obj.get('ts'),
            }
            
            return ActivityEvent(
                id=f"normalized_{raw_event['id']}",
                person_id=raw_event['person_id'],
                timestamp=datetime.fromisoformat(raw_event['timestamp'].replace('+11:00', '')),
                unix_timestamp=raw_event['unix_timestamp'],
                system=SystemType.SLACK,
                activity_type=ActivityType.COMMUNICATION,
                metadata=metadata,
                raw_event_id=raw_event['id']
            )
        except Exception as e:
            print(f"Error parsing Slack event: {e}")
            return None


class GitHubParser(EventParser):
    """Parse GitHub webhook payloads (Dec 2025 push event schema)"""
    
    def parse(self, raw_event: Dict[str, Any]) -> Optional[ActivityEvent]:
        try:
            event_data = raw_event.get('data', {})
            
            # Determine activity type
            if 'commits' in event_data:
                activity_type = ActivityType.CODE_COMMIT
            elif 'pull_request' in event_data:
                activity_type = ActivityType.CODE_REVIEW
            else:
                activity_type = ActivityType.CODE_COMMIT
            
            # Extract metadata (Dec 2025 push webhook schema)
            repo = event_data.get('repository', {})
            commits = event_data.get('commits', [])
            head_commit = event_data.get('head_commit', {})
            pusher = event_data.get('pusher', {})
            sender = event_data.get('sender', {})
            
            metadata = {
                # Repository info
                'repository': repo.get('name'),
                'repository_full_name': repo.get('full_name'),
                'repository_id': repo.get('id'),
                'repository_node_id': repo.get('node_id'),
                'repository_private': repo.get('private', False),
                'default_branch': repo.get('default_branch'),
                # Push event fields (Dec 2025)
                'ref': event_data.get('ref', ''),
                'branch': event_data.get('ref', '').replace('refs/heads/', ''),
                'before': event_data.get('before'),
                'after': event_data.get('after'),
                'created': event_data.get('created', False),
                'deleted': event_data.get('deleted', False),
                'forced': event_data.get('forced', False),
                'compare_url': event_data.get('compare'),
                # Commit info
                'commit_count': len(commits),
                'files_changed': sum(
                    len(c.get('added', [])) + len(c.get('modified', [])) + len(c.get('removed', []))
                    for c in commits
                ),
                'head_commit_id': head_commit.get('id') if head_commit else None,
                'head_commit_message': head_commit.get('message') if head_commit else None,
                # Pusher/sender info (Dec 2025)
                'pusher_name': pusher.get('name'),
                'pusher_email': pusher.get('email'),
                'sender_login': sender.get('login'),
                'sender_id': sender.get('id'),
                'sender_type': sender.get('type'),
            }
            
            # Infer project from repo name
            project_hint = repo.get('name', '').lower()
            if 'client' in project_hint:
                metadata['project_hint'] = project_hint
            
            return ActivityEvent(
                id=f"normalized_{raw_event['id']}",
                person_id=raw_event['person_id'],
                timestamp=datetime.fromisoformat(raw_event['timestamp'].replace('+11:00', '')),
                unix_timestamp=raw_event['unix_timestamp'],
                system=SystemType.GITHUB,
                activity_type=activity_type,
                metadata=metadata,
                raw_event_id=raw_event['id']
            )
        except Exception as e:
            print(f"Error parsing GitHub event: {e}")
            return None


class ClickUpParser(EventParser):
    """Parse ClickUp webhook payloads (Dec 2025 task webhook schema)"""
    
    def parse(self, raw_event: Dict[str, Any]) -> Optional[ActivityEvent]:
        try:
            event_data = raw_event.get('data', {})
            history_items = event_data.get('history_items', [])
            
            # Extract metadata (Dec 2025 webhook schema)
            metadata = {
                'task_id': event_data.get('task_id'),
                'event_type': event_data.get('event'),
                'webhook_id': event_data.get('webhook_id'),
                'changes_count': len(history_items),
            }
            
            # Extract change details from history_items (Dec 2025 schema)
            if history_items:
                first_change = history_items[0]
                metadata['history_item_id'] = first_change.get('id')
                metadata['history_item_type'] = first_change.get('type')
                metadata['field_changed'] = first_change.get('field')
                metadata['change_date'] = first_change.get('date')  # Unix ms timestamp
                metadata['parent_id'] = first_change.get('parent_id')
                metadata['status_type'] = first_change.get('data', {}).get('status_type')
                
                # User who made the change (Dec 2025)
                user = first_change.get('user', {})
                if user:
                    metadata['change_user_id'] = user.get('id')
                    metadata['change_user_name'] = user.get('username')
                    metadata['change_user_email'] = user.get('email')
                
                # Check for status changes
                if first_change.get('field') == 'status':
                    before = first_change.get('before', {})
                    after = first_change.get('after', {})
                    metadata['status_from'] = before.get('status')
                    metadata['status_to'] = after.get('status')
                    metadata['status_from_type'] = before.get('type')
                    metadata['status_to_type'] = after.get('type')
                    metadata['status_from_color'] = before.get('color')
                    metadata['status_to_color'] = after.get('color')
            
            return ActivityEvent(
                id=f"normalized_{raw_event['id']}",
                person_id=raw_event['person_id'],
                timestamp=datetime.fromisoformat(raw_event['timestamp'].replace('+11:00', '')),
                unix_timestamp=raw_event['unix_timestamp'],
                system=SystemType.CLICKUP,
                activity_type=ActivityType.TASK_UPDATE,
                metadata=metadata,
                raw_event_id=raw_event['id']
            )
        except Exception as e:
            print(f"Error parsing ClickUp event: {e}")
            return None


class FigmaParser(EventParser):
    """Parse Figma webhook payloads (Dec 2025 Webhooks V2 schema)"""
    
    def parse(self, raw_event: Dict[str, Any]) -> Optional[ActivityEvent]:
        try:
            event_data = raw_event.get('data', {})
            
            # Dec 2025 Webhooks V2 schema
            triggered_by = event_data.get('triggered_by', {})
            context = event_data.get('context', {})
            payload = event_data.get('payload', {})
            collaboration = event_data.get('collaboration', {})
            
            metadata = {
                # Webhook envelope (Dec 2025 V2)
                'event_type': event_data.get('event_type'),
                'webhook_id': event_data.get('webhook_id'),
                'passcode': event_data.get('passcode'),
                'webhook_timestamp': event_data.get('timestamp'),
                # File info
                'file_key': event_data.get('file_key'),
                'file_name': event_data.get('file_name'),
                # Triggered by user (Dec 2025)
                'triggered_by_id': triggered_by.get('id'),
                'triggered_by_handle': triggered_by.get('handle'),
                'triggered_by_email': triggered_by.get('email'),
                # Context (Dec 2025)
                'context_type': context.get('type'),
                'team_id': context.get('team_id'),
                # Payload details
                'version_id': payload.get('version_id'),
                'version_label': payload.get('label'),
                'version_description': payload.get('description'),
                # Collaboration metadata
                'active_users': collaboration.get('active_users', 0),
                'comments_count': collaboration.get('comments_count', 0),
            }
            
            # Extract project hint from file name
            file_name = event_data.get('file_name', '').lower()
            if 'client' in file_name:
                metadata['project_hint'] = file_name
            
            return ActivityEvent(
                id=f"normalized_{raw_event['id']}",
                person_id=raw_event['person_id'],
                timestamp=datetime.fromisoformat(raw_event['timestamp'].replace('+11:00', '')),
                unix_timestamp=raw_event['unix_timestamp'],
                system=SystemType.FIGMA,
                activity_type=ActivityType.DESIGN_WORK,
                metadata=metadata,
                raw_event_id=raw_event['id']
            )
        except Exception as e:
            print(f"Error parsing Figma event: {e}")
            return None


class NotionParser(EventParser):
    """Parse Notion API payloads (Dec 2025 API version 2025-09-03)"""
    
    def parse(self, raw_event: Dict[str, Any]) -> Optional[ActivityEvent]:
        try:
            event_data = raw_event.get('data', {})
            
            # Dec 2025 API 2025-09-03 schema
            last_edited_by = event_data.get('last_edited_by', {})
            parent = event_data.get('parent', {})
            properties = event_data.get('properties', {})
            
            # Extract title from properties
            title_prop = properties.get('title', {})
            title_list = title_prop.get('title', [])
            page_title = title_list[0].get('text', {}).get('content', '') if title_list else ''
            
            metadata = {
                # Page info (Dec 2025)
                'object_type': event_data.get('object'),
                'page_id': event_data.get('id'),
                'page_title': page_title,
                'created_time': event_data.get('created_time'),
                'last_edited_time': event_data.get('last_edited_time'),
                'archived': event_data.get('archived', False),
                'in_trash': event_data.get('in_trash', False),
                'url': event_data.get('url'),
                # New in 2025-09-03: data_source_id for multi-source databases
                'data_source_id': event_data.get('data_source_id'),
                # Parent info
                'parent_type': parent.get('type'),
                'parent_database_id': parent.get('database_id'),
                # Last edited by user
                'last_edited_by_id': last_edited_by.get('id'),
                'last_edited_by_name': last_edited_by.get('name'),
                'last_edited_by_email': last_edited_by.get('person', {}).get('email'),
                # API version
                'api_version': event_data.get('api_version', '2025-09-03'),
            }
            
            return ActivityEvent(
                id=f"normalized_{raw_event['id']}",
                person_id=raw_event['person_id'],
                timestamp=datetime.fromisoformat(raw_event['timestamp'].replace('+11:00', '')),
                unix_timestamp=raw_event['unix_timestamp'],
                system=SystemType.NOTION,
                activity_type=ActivityType.DOCUMENT_EDIT,
                metadata=metadata,
                raw_event_id=raw_event['id']
            )
        except Exception as e:
            print(f"Error parsing Notion event: {e}")
            return None


class GitLabParser(EventParser):
    """Parse GitLab webhook payloads (Dec 2025 Push Hook schema)"""
    
    def parse(self, raw_event: Dict[str, Any]) -> Optional[ActivityEvent]:
        try:
            event_data = raw_event.get('data', {})
            
            # Dec 2025 Push Hook schema
            project = event_data.get('project', {})
            repository = event_data.get('repository', {})
            commits = event_data.get('commits', [])
            
            metadata = {
                # Event type (Dec 2025)
                'object_kind': event_data.get('object_kind'),
                'event_name': event_data.get('event_name'),
                # Push info
                'ref': event_data.get('ref', ''),
                'branch': event_data.get('ref', '').replace('refs/heads/', ''),
                'before': event_data.get('before'),
                'after': event_data.get('after'),
                'checkout_sha': event_data.get('checkout_sha'),
                'ref_protected': event_data.get('ref_protected', False),
                # User info (Dec 2025)
                'user_id': event_data.get('user_id'),
                'user_name': event_data.get('user_name'),
                'user_username': event_data.get('user_username'),
                'user_email': event_data.get('user_email'),
                # Project info
                'project_id': event_data.get('project_id'),
                'project_name': project.get('name'),
                'project_path': project.get('path_with_namespace'),
                'project_web_url': project.get('web_url'),
                'default_branch': project.get('default_branch'),
                'namespace': project.get('namespace'),
                # Commit info
                'commit_count': len(commits),
                'total_commits_count': event_data.get('total_commits_count', len(commits)),
                'files_changed': sum(
                    len(c.get('added', [])) + len(c.get('modified', [])) + len(c.get('removed', []))
                    for c in commits
                ),
            }
            
            # Infer project from project name
            project_name = project.get('name', '').lower()
            if 'client' in project_name:
                metadata['project_hint'] = project_name
            
            return ActivityEvent(
                id=f"normalized_{raw_event['id']}",
                person_id=raw_event['person_id'],
                timestamp=datetime.fromisoformat(raw_event['timestamp'].replace('+11:00', '')),
                unix_timestamp=raw_event['unix_timestamp'],
                system=SystemType.GITLAB,
                activity_type=ActivityType.CODE_COMMIT,
                metadata=metadata,
                raw_event_id=raw_event['id']
            )
        except Exception as e:
            print(f"Error parsing GitLab event: {e}")
            return None


class GenericParser(EventParser):
    """Generic parser for systems without specific implementation"""
    
    def __init__(self, system: SystemType, activity_type: ActivityType):
        self.system = system
        self.activity_type = activity_type
    
    def parse(self, raw_event: Dict[str, Any]) -> Optional[ActivityEvent]:
        try:
            metadata = {
                'system_specific': raw_event.get('data', {}).get('system_specific', ''),
                'api_version': raw_event.get('data', {}).get('api_version', '')
            }
            
            return ActivityEvent(
                id=f"normalized_{raw_event['id']}",
                person_id=raw_event['person_id'],
                timestamp=datetime.fromisoformat(raw_event['timestamp'].replace('+11:00', '')),
                unix_timestamp=raw_event['unix_timestamp'],
                system=self.system,
                activity_type=self.activity_type,
                metadata=metadata,
                raw_event_id=raw_event['id']
            )
        except Exception as e:
            print(f"Error parsing generic event: {e}")
            return None


class ParserFactory:
    """Factory to get appropriate parser for each system (Dec 2025 schemas)"""
    
    _parsers = {
        'slack': SlackParser(),
        'github': GitHubParser(),
        'clickup': ClickUpParser(),
        'figma': FigmaParser(),
        'notion': NotionParser(),  # Dec 2025: dedicated parser for 2025-09-03 API
        'gitlab': GitLabParser(),  # Dec 2025: dedicated parser for Push Hook
        'google_calendar': GenericParser(SystemType.GOOGLE_CALENDAR, ActivityType.MEETING),
        'google_docs': GenericParser(SystemType.GOOGLE_DOCS, ActivityType.DOCUMENT_EDIT),
        'hubspot': GenericParser(SystemType.HUBSPOT, ActivityType.CRM_UPDATE),
        'excel': GenericParser(SystemType.EXCEL, ActivityType.FINANCIAL_WORK),
        'xero': GenericParser(SystemType.XERO, ActivityType.FINANCIAL_WORK),
    }
    
    @classmethod
    def get_parser(cls, system: str) -> EventParser:
        """Get parser for system"""
        return cls._parsers.get(system, GenericParser(SystemType.SLACK, ActivityType.UNKNOWN))
    
    @classmethod
    def parse_event(cls, raw_event: Dict[str, Any]) -> Optional[ActivityEvent]:
        """
        Parse raw event using appropriate parser
        
        Two modes:
        1. PRODUCTION MODE: Real events without labels → Extract hints from metadata
        2. TEST/DEMO MODE: Synthetic events with labels → Use labels as ground truth
        """
        system = raw_event.get('system')

        ei_norm = raw_event.get('ei_normalized')
        if isinstance(ei_norm, dict):
            try:
                ts_str = ei_norm.get('timestamp') or raw_event.get('timestamp')
                if ts_str is None:
                    return None
                ts_str = ts_str.replace('Z', '+00:00')
                parsed_ts = datetime.fromisoformat(ts_str)
                if parsed_ts.tzinfo is not None:
                    parsed_ts = parsed_ts.astimezone(timezone(timedelta(hours=11))).replace(tzinfo=None)

                sys_val = ei_norm.get('system') or system
                act_val = ei_norm.get('activity_type') or ActivityType.UNKNOWN.value
                wt_val = ei_norm.get('work_type') or WorkType.UNKNOWN.value

                system = sys_val

                activity_event = ActivityEvent(
                    id=ei_norm.get('id', f"normalized_{raw_event.get('id', '')}"),
                    person_id=ei_norm.get('person_id', raw_event.get('person_id')),
                    timestamp=parsed_ts,
                    unix_timestamp=int(ei_norm.get('unix_timestamp', raw_event.get('unix_timestamp', 0))),
                    system=SystemType(sys_val),
                    activity_type=ActivityType(act_val),
                    metadata=ei_norm.get('metadata', {}) or {},
                    project_id=ei_norm.get('project_id'),
                    client_id=ei_norm.get('client_id'),
                    work_type=WorkType(wt_val),
                    confidence=float(ei_norm.get('confidence', 0.0)),
                    raw_event_id=raw_event.get('id', ''),
                )
            except Exception as e:
                print(f"Error parsing ei_normalized event: {e}")
                activity_event = None
        else:
            parser = cls.get_parser(system)

            raw_for_parse = raw_event
            if 'data' not in raw_event and 'vendor_payload' in raw_event:
                raw_for_parse = dict(raw_event)
                raw_for_parse['data'] = raw_event.get('vendor_payload')

            activity_event = parser.parse(raw_for_parse)
        
        if not activity_event:
            return None
        
        # DEMO MODE: Extract labels from synthetic dataset if present
        # This is ONLY for testing/demo purposes with generated data
        # Real production events won't have these labels
        if 'labels' in raw_event:
            labels = raw_event['labels']
            
            # Store labels as metadata hints for inference engine
            # Don't directly assign - let inference engine validate
            if 'project_id' in labels and labels['project_id']:
                activity_event.metadata['project_hint'] = labels['project_id']
            if 'client_id' in labels and labels['client_id']:
                activity_event.metadata['client_hint'] = labels['client_id']
            if 'work_type' in labels and labels['work_type']:
                # Convert string work_type to enum and store as hint
                try:
                    work_type_enum = WorkType[labels['work_type']]
                    activity_event.metadata['work_type_hint'] = labels['work_type']
                except (KeyError, ValueError):
                    pass
        
        # PRODUCTION MODE: Extract hints from actual event data
        # This works for both real and synthetic events
        data = raw_event.get('data') or raw_event.get('vendor_payload') or {}
        
        # Extract project hints from various fields
        hints = []
        
        # GitHub: repo name
        if system == 'github' and 'repository' in data:
            repo_name = data['repository'].get('name', '')
            if repo_name:
                hints.append(repo_name)
        
        # ClickUp: task list/folder
        if system == 'clickup' and 'task' in data:
            task = data['task']
            if 'list' in task:
                hints.append(task['list'].get('name', ''))
            if 'folder' in task:
                hints.append(task['folder'].get('name', ''))
        
        # Slack: channel name
        if system == 'slack' and 'event' in data:
            channel = data['event'].get('channel', '')
            if channel:
                hints.append(f"channel_{channel}")
        
        # Figma: file name
        if system == 'figma' and 'file_name' in data:
            hints.append(data['file_name'])
        
        # Google Calendar: meeting title
        if system == 'google_calendar' and 'summary' in data:
            hints.append(data['summary'])
        
        # HubSpot: company name
        if system == 'hubspot' and 'company_name' in data:
            hints.append(data['company_name'])
        
        # Store all hints in metadata for inference
        if hints:
            activity_event.metadata['extracted_hints'] = hints
        
        return activity_event
