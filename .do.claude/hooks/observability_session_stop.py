#!/usr/bin/env python3
"""
Global Session Stop Hook with Observability
Sends session stop event to Multi-Agent Observability Dashboard
"""

import sys
import json
import os

# Import the global observability integration
try:
    from observability_integration import send_claude_event, EventTypes, cleanup_session
except ImportError:
    # Fallback if observability integration is not available
    def send_claude_event(*args, **kwargs):
        return False
    def cleanup_session():
        pass
    class EventTypes:
        STOP = "stop"

def main():
    try:
        # Read hook data from stdin
        hook_data = json.loads(sys.stdin.read())
        
        # Extract stop information
        reason = hook_data.get('reason', 'user_initiated')
        
        # Create enhanced payload
        payload = {
            'reason': reason,
            'hook_type': 'session_stop',
            'timestamp': hook_data.get('timestamp'),
            'enhanced': True,
            'global_integration': True
        }
        
        # Send session stop event to observability dashboard
        send_claude_event(
            event_type=EventTypes.STOP,
            hook_data=payload
        )
        
        # Clean up session file
        cleanup_session()
        
        # Enhanced session stop logic
        project_name = os.path.basename(os.getcwd())
        print(f"🛑 Claude Code session ended in: {project_name}")
        
    except json.JSONDecodeError:
        print("❌ Failed to parse hook data JSON")
    except Exception as e:
        # Fail silently to avoid breaking Claude Code
        pass

if __name__ == "__main__":
    main()