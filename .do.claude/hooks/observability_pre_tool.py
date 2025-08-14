#!/usr/bin/env python3
"""
Global Pre-tool Use Hook with Observability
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
        PRE_TOOL_USE = "pre_tool_use"

def main():
    try:
        # Read hook data from stdin
        hook_data = json.loads(sys.stdin.read())
        
        # Extract tool information
        tool_name = hook_data.get('tool_name', 'unknown')
        tool_args = hook_data.get('arguments', {})
        
        # Create enhanced payload with project context
        payload = {
            'tool_name': tool_name,
            'arguments': tool_args,
            'hook_type': 'pre_tool_use',
            'timestamp': hook_data.get('timestamp'),
            'enhanced': True,
            'global_integration': True
        }
        
        # Send event to observability dashboard (fails silently if unavailable)
        send_claude_event(
            event_type=EventTypes.PRE_TOOL_USE,
            hook_data=payload
        )
        
        # Enhanced pre-tool logic (from your original Claude Code Ultra system)
        if tool_name.lower() == 'bash':
            # Log bash commands for audit trail
            command = tool_args.get('command', '')
            if command and not command.startswith('echo'):
                print(f"🔧 Executing: {command[:100]}{'...' if len(command) > 100 else ''}")
        
        elif tool_name.lower() in ['edit', 'write', 'multiedit']:
            # File modification hooks
            file_path = tool_args.get('file_path', '')
            if file_path:
                print(f"📝 Modifying file: {os.path.basename(file_path)}")
        
        elif tool_name.lower() == 'read':
            # File reading hooks
            file_path = tool_args.get('file_path', '')
            if file_path:
                print(f"📖 Reading file: {os.path.basename(file_path)}")
        
    except json.JSONDecodeError:
        print("❌ Failed to parse hook data JSON")
    except Exception as e:
        # Fail silently to avoid breaking Claude Code
        pass

if __name__ == "__main__":
    main()