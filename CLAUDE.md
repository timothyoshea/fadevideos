# fadevideos - Quick-Cut Video Generator

## 🎬 Project Overview
A Flask-based video generation tool that creates short-form social media videos with various formats. Each "tool" is a distinct video format with its own generation logic, templates, and routes.

## 🛡️ CRITICAL: Tool Isolation Rules

### ⚠️ NEVER MODIFY EXISTING TOOLS WITHOUT EXPLICIT PERMISSION
When working on this repository, you MUST follow these rules:

1. **Always specify which tool you're working on**: "I want to work on [TOOL_NAME]"
2. **Only modify code related to that specific tool**
3. **Never touch other tools' functions, routes, or templates**
4. **For new tools, create new functions following naming patterns**

## 📊 Existing Protected Tools

### 🔴 BLACK FADE (Protected - Do Not Modify)
- **Function**: `generate_video()`
- **Route**: `/create-videos` and `/create-video`
- **Template**: `black-fade.html`
- **Format**: Simple text overlays on black background
- **Status**: ✅ Working - Hands Off

### 📝 BLACK TWO PARAGRAPHS (Protected - Do Not Modify)  
- **Function**: `generate_video_two_paragraphs()`
- **Route**: `/create-videos-two-paragraphs`
- **Template**: `black-two-paragraphs.html`
- **Format**: Two-paragraph text layout with staggered timing
- **Status**: ✅ Working - Hands Off

### 🖼️ IMAGE FADE IN OUT (Protected - Do Not Modify)
- **Function**: `generate_video_image_fade_in_out()`
- **Route**: `/create-videos-image-fade-in-out`  
- **Template**: `image-fade-in-out.html`
- **Format**: White bar text + image with fade transitions
- **Status**: ✅ Working - Hands Off

### 🎬 BACKGROUND VIDEO SAFE AREA (New Tool - Safe to Modify)
- **Function**: `generate_video_background_video_safe_area()`
- **Route**: `/create-videos-background-video-safe-area`
- **Template**: `background-video-safe-area.html`
- **Format**: Background video + auto-sizing text overlay in safe area
- **Status**: 🆕 New - Can be modified/improved

## 🔧 Working on Existing Tools

When user says "work on [TOOL_NAME]", only modify:

### For BLACK FADE:
- Function: `generate_video()` (lines ~581-762)
- Route: `/create-videos` and `/create-video` handlers
- Template: `templates/black-fade.html`

### For BLACK TWO PARAGRAPHS:
- Function: `generate_video_two_paragraphs()` (lines ~763-917)
- Route: `/create-videos-two-paragraphs` handler
- Template: `templates/black-two-paragraphs.html`

### For IMAGE FADE IN OUT:
- Function: `generate_video_image_fade_in_out()` (lines ~918-1130)
- Route: `/create-videos-image-fade-in-out` handler
- Template: `templates/image-fade-in-out.html`

### For BACKGROUND VIDEO SAFE AREA:
- Function: `generate_video_background_video_safe_area()` (lines ~1120-1331)
- Route: `/create-videos-background-video-safe-area` handler
- Template: `templates/background-video-safe-area.html`

## 🆕 Creating New Tools

### Naming Pattern:
- **Function**: `generate_video_{tool_name}()`
- **Route**: `/create-videos-{tool-name}`
- **Template**: `templates/{tool-name}.html`
- **Home Link**: Add to `templates/home.html` format grid

### Required Components:
1. Video generation function in `app.py`
2. Flask route handler
3. HTML template with preview
4. Add to home page navigation

## 🏗️ Architecture Guidelines

### Shared Infrastructure (Safe to Modify):
- Audio library system (`/api/audio-library`)
- Image library system (`/api/image-library`) 
- History system (`/api/history`)
- Utility functions (file handling, metadata)
- Static file serving

### Tool-Specific Areas (Isolate Changes):
- Individual video generation functions
- Individual route handlers  
- Individual templates
- Tool-specific JavaScript/CSS

## 🚨 Emergency Procedures

### Before Major Changes:
1. Run `git add . && git commit -m "Backup before changes"`
2. Specify exactly which tool you're working on
3. Test only that tool's functionality

### If Something Breaks:
1. Check which tool was being modified
2. Revert only changes to that tool
3. Other tools should remain unaffected

## 💡 Development Workflow

### ✅ Correct Approach:
```
User: "I want to work on image-fade-in-out tool"
Claude: "Working on IMAGE FADE IN OUT tool only. Will modify:
- generate_video_image_fade_in_out() function
- /create-videos-image-fade-in-out route  
- templates/image-fade-in-out.html
Will NOT touch other tools."
```

### ❌ Wrong Approach:
```
User: "Make videos faster"  
Claude: *modifies multiple tools at once*
```

## Claude Code Ultra Configuration

### Features Enabled
- ✅ Ultra Thinking: Extended reasoning for complex problems
- ✅ YOLO Mode: Minimal interruption automation  
- ✅ Multi-Agent MCP: Specialized servers for different domains
- ✅ Smart Notifications: Real-time alerts and updates
- ✅ Auto-Checkpointing: Git commits after major changes
- ✅ Session Analytics: Productivity scoring and insights

### Tool-Specific Commands
```bash
# Work on specific tool
"work on black-fade tool"
"modify image-fade-in-out timing" 
"create new tool called parallax-zoom"

# Safe general commands  
"add new utility function"
"update shared CSS"
"fix audio library bug"
```

## 🎯 Project Context
This project uses logical isolation instead of physical directory separation. Each tool is a self-contained video generation system sharing common infrastructure. The key is respecting boundaries and never cross-contaminating tools.

