#!/usr/bin/env python3
"""
Global Post-tool Use Hook with Observability
Enhanced version that sends events to Multi-Agent Observability Dashboard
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
        POST_TOOL_USE = "post_tool_use"

def main():
    try:
        # Read hook data from stdin
        hook_data = json.loads(sys.stdin.read())
        
        # Extract tool information
        tool_name = hook_data.get('tool_name', 'unknown')
        result = hook_data.get('result', {})
        success = hook_data.get('success', True)
        
        # Create enhanced payload
        payload = {
            'tool_name': tool_name,
            'success': success,
            'result_summary': str(result)[:200] + '...' if len(str(result)) > 200 else str(result),
            'hook_type': 'post_tool_use',
            'timestamp': hook_data.get('timestamp'),
            'enhanced': True,
            'global_integration': True
        }
        
        # Send event to observability dashboard (fails silently if unavailable)
        send_claude_event(
            event_type=EventTypes.POST_TOOL_USE,
            hook_data=payload
        )
        
        # Enhanced post-tool logic (from your original Claude Code Ultra system)
        if tool_name.lower() == 'bash':
            # Check bash command results
            if success:
                print(f"✅ Command completed successfully")
            else:
                print(f"❌ Command failed")
        
        elif tool_name.lower() in ['edit', 'write', 'multiedit']:
            # File modification results
            if success:
                print(f"✅ File modification completed")
            else:
                print(f"❌ File modification failed")
        
        elif tool_name.lower() == 'read':
            # File reading results
            if success:
                print(f"✅ File read successfully")
            else:
                print(f"❌ File reading failed")
        
    except json.JSONDecodeError:
        print("❌ Failed to parse hook data JSON")
    except Exception as e:
        # Fail silently to avoid breaking Claude Code
        pass

if __name__ == "__main__":
    main()