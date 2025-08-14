#!/usr/bin/env python3
"""
Global Multi-Agent Observability Dashboard Integration for Claude Code
Works from any project directory - automatically detects and connects to dashboard
"""

import json
import requests
import uuid
import os
import socket
from datetime import datetime
from typing import Dict, Any, Optional

class ObservabilityConfig:
    """Configuration for observability dashboard integration"""
    
    # Dashboard URL discovery - tries multiple common configurations
    DASHBOARD_URLS = [
        "http://localhost:9001/events",  # Multi-Agent Observability Dashboard
        "http://localhost:3001/events",  # Alternative port
        "http://localhost:8001/events",  # Alternative port  
        "http://localhost:5001/events",  # Alternative port
    ]
    
    # Environment variable overrides
    URL_ENV_VAR = "CLAUDE_OBSERVABILITY_URL"
    SESSION_FILE = "/tmp/claude_session_id"
    TIMEOUT = 3  # Seconds for dashboard connectivity check

class EventTypes:
    """Standard event types for Claude Code integration"""
    START = "start"
    PRE_TOOL_USE = "pre_tool_use"
    POST_TOOL_USE = "post_tool_use"
    NOTIFICATION = "notification"
    USER_INPUT_REQUIRED = "user_input_required"
    STOP = "stop"
    ERROR = "error"
    COMPLETE = "complete"

def discover_dashboard_url() -> Optional[str]:
    """
    Auto-discover the observability dashboard URL
    Tries environment variable first, then common URLs
    """
    # Check environment variable first
    env_url = os.environ.get(ObservabilityConfig.URL_ENV_VAR)
    if env_url:
        if test_dashboard_connectivity(env_url):
            return env_url
    
    # Try common dashboard URLs
    for url in ObservabilityConfig.DASHBOARD_URLS:
        if test_dashboard_connectivity(url):
            return url
    
    return None

def test_dashboard_connectivity(url: str) -> bool:
    """Test if dashboard is reachable at given URL"""
    try:
        # Extract host and port from URL for socket test
        import urllib.parse
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or 'localhost'
        port = parsed.port or 80
        
        # Quick socket test
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(ObservabilityConfig.TIMEOUT)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception:
        return False

def get_session_id() -> str:
    """Get or create a persistent session ID for this Claude Code session"""
    try:
        if os.path.exists(ObservabilityConfig.SESSION_FILE):
            with open(ObservabilityConfig.SESSION_FILE, 'r') as f:
                session_id = f.read().strip()
                if session_id:
                    return session_id
    except Exception:
        pass
    
    # Create new session ID
    session_id = str(uuid.uuid4())
    try:
        with open(ObservabilityConfig.SESSION_FILE, 'w') as f:
            f.write(session_id)
    except Exception:
        pass
    
    return session_id

def cleanup_session():
    """Clean up session file when Claude Code stops"""
    try:
        if os.path.exists(ObservabilityConfig.SESSION_FILE):
            os.remove(ObservabilityConfig.SESSION_FILE)
    except Exception:
        pass

def get_project_context() -> Dict[str, Any]:
    """Get context about the current project"""
    cwd = os.getcwd()
    return {
        'working_directory': cwd,
        'project_name': os.path.basename(cwd),
        'has_git': os.path.exists(os.path.join(cwd, '.git')),
        'has_package_json': os.path.exists(os.path.join(cwd, 'package.json')),
        'has_requirements_txt': os.path.exists(os.path.join(cwd, 'requirements.txt')),
        'has_cargo_toml': os.path.exists(os.path.join(cwd, 'Cargo.toml')),
        'has_claude_config': os.path.exists(os.path.join(cwd, '.do.claude')),
    }

def send_event(
    dashboard_url: str,
    source_app: str,
    session_id: str,
    event_type: str,
    payload: Dict[str, Any],
    summary: str,
    timestamp: Optional[str] = None
) -> bool:
    """
    Send an event to the Multi-Agent Observability Dashboard
    
    Args:
        dashboard_url: URL of the dashboard API endpoint
        source_app: Name of the application (e.g., 'claude_code')
        session_id: Unique session identifier
        event_type: Type of event (see EventTypes class)
        payload: Event-specific data
        summary: Human-readable summary of the event
        timestamp: ISO format timestamp (auto-generated if None)
    
    Returns:
        bool: True if event was sent successfully, False otherwise
    """
    if timestamp is None:
        timestamp = datetime.now().isoformat()
    
    # Add project context to payload
    enhanced_payload = {
        **payload,
        'project_context': get_project_context(),
        'global_session': True
    }
    
    event_data = {
        "source_app": source_app,
        "session_id": session_id,
        "event_type": event_type,
        "payload": enhanced_payload,
        "summary": summary,
        "timestamp": timestamp
    }
    
    try:
        response = requests.post(
            dashboard_url,
            json=event_data,
            timeout=ObservabilityConfig.TIMEOUT,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            print(f"📊 Event sent to dashboard: {event_type} - {summary}")
            return True
        else:
            print(f"❌ Dashboard event failed: {response.status_code}")
            return False
            
    except requests.exceptions.RequestException as e:
        # Silently fail if dashboard is unavailable
        return False
    except Exception as e:
        # Silently fail for any other error
        return False

def send_claude_event(event_type: str, hook_data: Dict[str, Any], summary: str = None) -> bool:
    """
    Convenience function for sending Claude Code events with auto-discovery
    
    Args:
        event_type: Type of event (see EventTypes class)
        hook_data: Data from the Claude Code hook
        summary: Optional custom summary (auto-generated if None)
        
    Returns:
        bool: True if event was sent successfully, False otherwise
    """
    # Auto-discover dashboard URL
    dashboard_url = discover_dashboard_url()
    if not dashboard_url:
        # Dashboard not available - fail silently
        return False
    
    session_id = get_session_id()
    project_name = get_project_context()['project_name']
    
    # Auto-generate summary if not provided
    if summary is None:
        if event_type == EventTypes.PRE_TOOL_USE:
            tool_name = hook_data.get('tool_name', 'unknown')
            summary = f"🔧 [{project_name}] About to use {tool_name} tool"
        elif event_type == EventTypes.POST_TOOL_USE:
            tool_name = hook_data.get('tool_name', 'unknown')
            success = hook_data.get('success', True)
            status = "✅" if success else "❌"
            summary = f"{status} [{project_name}] Completed {tool_name} tool"
        elif event_type == EventTypes.START:
            summary = f"🚀 [{project_name}] Claude Code session started"
        elif event_type == EventTypes.STOP:
            summary = f"🛑 [{project_name}] Claude Code session ended"
        elif event_type == EventTypes.USER_INPUT_REQUIRED:
            summary = f"⚠️ [{project_name}] Claude Code requires user input"
        elif event_type == EventTypes.NOTIFICATION:
            summary = f"📢 [{project_name}] Claude Code notification"
        else:
            summary = f"📊 [{project_name}] Claude Code {event_type} event"
    
    # Send the event
    return send_event(
        dashboard_url=dashboard_url,
        source_app="claude_code",
        session_id=session_id,
        event_type=event_type,
        payload=hook_data,
        summary=summary
    )

def test_integration() -> bool:
    """Test the observability integration"""
    test_payload = {
        "test": True,
        "message": "Testing global dashboard integration",
        "integration_version": "2.0"
    }
    
    success = send_claude_event(
        event_type=EventTypes.NOTIFICATION,
        hook_data=test_payload,
        summary="🧪 Testing Global Multi-Agent Dashboard integration"
    )
    
    if success:
        print("✅ Global dashboard integration test successful!")
        dashboard_url = discover_dashboard_url()
        print(f"🔗 Connected to dashboard at: {dashboard_url}")
        project_context = get_project_context()
        print(f"📁 Project: {project_context['project_name']}")
        return True
    else:
        print("❌ Dashboard integration test failed!")
        print("💡 Make sure the Multi-Agent Observability Dashboard is running")
        print("🔧 You can start it with: npm run dev")
        return False

if __name__ == "__main__":
    test_integration()