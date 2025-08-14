#!/usr/bin/env python3
"""
Global User Input Required Hook with Observability
Sends user input required event to Multi-Agent Observability Dashboard (triggers TTS)
"""

import sys
import json
import os

# Import the global observability integration
try:
    from observability_integration import send_claude_event, EventTypes
except ImportError:
    # Fallback if observability integration is not available
    def send_claude_event(*args, **kwargs):
        return False
    class EventTypes:
        USER_INPUT_REQUIRED = "user_input_required"

def main():
    try:
        # Read hook data from stdin
        hook_data = json.loads(sys.stdin.read())
        
        # Extract prompt requirement information
        context = hook_data.get('context', 'general')
        reason = hook_data.get('reason', 'user_input_needed')
        
        # Create enhanced payload
        payload = {
            'context': context,
            'reason': reason,
            'hook_type': 'user_input_required',
            'timestamp': hook_data.get('timestamp'),
            'requires_attention': True,
            'enhanced': True,
            'global_integration': True
        }
        
        # Send user input required event to dashboard (triggers TTS notification)
        send_claude_event(
            event_type=EventTypes.USER_INPUT_REQUIRED,
            hook_data=payload
        )
        
        # Enhanced user input required logic
        project_name = os.path.basename(os.getcwd())
        print(f"⚠️ [{project_name}] Claude Code requires user input: {reason}")
        
        # macOS notification (optional)
        if os.environ.get('CLAUDE_NOTIFICATIONS', '').lower() == 'true':
            try:
                os.system(f'osascript -e \'display notification "Claude Code requires input in {project_name}" with title "Attention Required" sound name "Glass"\'')
            except:
                pass
        
    except json.JSONDecodeError:
        print("❌ Failed to parse hook data JSON")
    except Exception as e:
        # Fail silently to avoid breaking Claude Code
        pass

if __name__ == "__main__":
    main()