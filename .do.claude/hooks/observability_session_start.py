#!/usr/bin/env python3
"""
Global Session Start Hook with Observability
Sends session start event to Multi-Agent Observability Dashboard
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
        START = "start"

def main():
    try:
        # Read hook data from stdin
        hook_data = json.loads(sys.stdin.read())
        
        # Extract prompt information
        prompt_text = hook_data.get('prompt', '')
        prompt_preview = prompt_text[:100] + '...' if len(prompt_text) > 100 else prompt_text
        
        # Create enhanced payload
        payload = {
            'prompt_preview': prompt_preview,
            'prompt_length': len(prompt_text),
            'hook_type': 'session_start',
            'timestamp': hook_data.get('timestamp'),
            'enhanced': True,
            'global_integration': True
        }
        
        # Send session start event to observability dashboard
        send_claude_event(
            event_type=EventTypes.START,
            hook_data=payload
        )
        
        # Enhanced session start logic
        project_name = os.path.basename(os.getcwd())
        print(f"🚀 Claude Code session started in: {project_name}")
        
    except json.JSONDecodeError:
        print("❌ Failed to parse hook data JSON")
    except Exception as e:
        # Fail silently to avoid breaking Claude Code
        pass

if __name__ == "__main__":
    main()