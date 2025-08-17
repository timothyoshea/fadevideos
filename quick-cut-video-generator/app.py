import os
import uuid
import json
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, render_template
from moviepy.editor import *
from moviepy.config import change_settings
import tempfile
import logging

# Configure MoviePy to use the correct ImageMagick path with high-quality settings
change_settings({
    "IMAGEMAGICK_BINARY": "/opt/homebrew/bin/magick",
    "FFMPEG_BINARY": "/opt/homebrew/bin/ffmpeg"
})

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

UPLOAD_FOLDER = 'uploads'
STATIC_FOLDER = 'static'
HISTORY_FOLDER = 'history'
AUDIO_LIBRARY_FOLDER = 'audio_library'
AUDIO_METADATA_FILE = os.path.join(AUDIO_LIBRARY_FOLDER, 'metadata.json')
IMAGE_LIBRARY_FOLDER = 'image_library'
IMAGE_METADATA_FILE = os.path.join(IMAGE_LIBRARY_FOLDER, 'metadata.json')
VIDEO_LIBRARY_FOLDER = 'video_library'
VIDEO_METADATA_FILE = os.path.join(VIDEO_LIBRARY_FOLDER, 'metadata.json')
ALLOWED_EXTENSIONS = {'mp3', 'wav'}
ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'mov', 'avi', 'mkv', 'webm'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(STATIC_FOLDER, exist_ok=True)
os.makedirs(HISTORY_FOLDER, exist_ok=True)
os.makedirs(AUDIO_LIBRARY_FOLDER, exist_ok=True)
os.makedirs(IMAGE_LIBRARY_FOLDER, exist_ok=True)
os.makedirs(VIDEO_LIBRARY_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def allowed_image_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS

def generate_history_id():
    """Generate unique ID for history entries"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    unique_id = uuid.uuid4().hex[:8]
    return f"gen_{timestamp}_{unique_id}"

def save_generation_history(generation_data):
    """Save generation parameters to history"""
    try:
        history_id = generate_history_id()
        generation_data['id'] = history_id
        generation_data['timestamp'] = datetime.now().isoformat()
        
        history_file = os.path.join(HISTORY_FOLDER, f"{history_id}.json")
        
        with open(history_file, 'w') as f:
            json.dump(generation_data, f, indent=2)
        
        logger.info(f"Saved generation history: {history_id}")
        return history_id
        
    except Exception as e:
        logger.error(f"Failed to save history: {str(e)}")
        return None

def load_generation_history():
    """Load all generation history entries"""
    try:
        history_entries = []
        
        for filename in os.listdir(HISTORY_FOLDER):
            if filename.endswith('.json') and filename.startswith('gen_'):
                filepath = os.path.join(HISTORY_FOLDER, filename)
                try:
                    with open(filepath, 'r') as f:
                        entry = json.load(f)
                        history_entries.append(entry)
                except Exception as e:
                    logger.warning(f"Failed to load history file {filename}: {str(e)}")
        
        # Sort by timestamp (newest first)
        history_entries.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        return history_entries
        
    except Exception as e:
        logger.error(f"Failed to load history: {str(e)}")
        return []

def load_specific_history(history_id):
    """Load specific generation history by ID"""
    try:
        history_file = os.path.join(HISTORY_FOLDER, f"{history_id}.json")
        
        if os.path.exists(history_file):
            with open(history_file, 'r') as f:
                return json.load(f)
        else:
            return None
            
    except Exception as e:
        logger.error(f"Failed to load specific history {history_id}: {str(e)}")
        return None

def delete_generation_history(history_id):
    """Delete specific generation history"""
    try:
        history_file = os.path.join(HISTORY_FOLDER, f"{history_id}.json")
        
        if os.path.exists(history_file):
            os.remove(history_file)
            logger.info(f"Deleted generation history: {history_id}")
            return True
        else:
            return False
            
    except Exception as e:
        logger.error(f"Failed to delete history {history_id}: {str(e)}")
        return False

def load_audio_library_metadata():
    """Load audio library metadata"""
    try:
        if os.path.exists(AUDIO_METADATA_FILE):
            with open(AUDIO_METADATA_FILE, 'r') as f:
                return json.load(f)
        else:
            return {"library_files": []}
    except Exception as e:
        logger.error(f"Failed to load audio library metadata: {str(e)}")
        return {"library_files": []}

def save_audio_library_metadata(metadata):
    """Save audio library metadata"""
    try:
        with open(AUDIO_METADATA_FILE, 'w') as f:
            json.dump(metadata, f, indent=2)
        return True
    except Exception as e:
        logger.error(f"Failed to save audio library metadata: {str(e)}")
        return False

def generate_audio_id():
    """Generate unique ID for audio library entries"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    unique_id = uuid.uuid4().hex[:8]
    return f"audio_{timestamp}_{unique_id}"

def add_audio_to_library(original_filename, file_data):
    """Add audio file to library"""
    try:
        metadata = load_audio_library_metadata()
        
        # Generate unique ID and stored filename
        audio_id = generate_audio_id()
        file_extension = original_filename.rsplit('.', 1)[1].lower()
        stored_filename = f"{audio_id}.{file_extension}"
        stored_path = os.path.join(AUDIO_LIBRARY_FOLDER, stored_filename)
        
        # Save file to library
        with open(stored_path, 'wb') as f:
            f.write(file_data)
        
        # Add to metadata
        audio_entry = {
            "id": audio_id,
            "original_name": original_filename,
            "stored_name": stored_filename,
            "upload_date": datetime.now().isoformat(),
            "file_size": len(file_data),
            "used_count": 0
        }
        
        metadata["library_files"].append(audio_entry)
        
        if save_audio_library_metadata(metadata):
            logger.info(f"Added audio file to library: {audio_id}")
            return audio_id, stored_path
        else:
            # Clean up file if metadata save failed
            if os.path.exists(stored_path):
                os.remove(stored_path)
            return None, None
            
    except Exception as e:
        logger.error(f"Failed to add audio to library: {str(e)}")
        return None, None

def get_audio_library_file_path(audio_id):
    """Get file path for audio library file by ID"""
    try:
        metadata = load_audio_library_metadata()
        for audio_file in metadata["library_files"]:
            if audio_file["id"] == audio_id:
                stored_path = os.path.join(AUDIO_LIBRARY_FOLDER, audio_file["stored_name"])
                if os.path.exists(stored_path):
                    return stored_path
                else:
                    logger.warning(f"Audio library file not found: {stored_path}")
                    return None
        return None
    except Exception as e:
        logger.error(f"Failed to get audio library file path: {str(e)}")
        return None

def increment_audio_usage(audio_id):
    """Increment usage count for audio library file"""
    try:
        metadata = load_audio_library_metadata()
        for audio_file in metadata["library_files"]:
            if audio_file["id"] == audio_id:
                audio_file["used_count"] = audio_file.get("used_count", 0) + 1
                save_audio_library_metadata(metadata)
                logger.info(f"Incremented usage count for audio: {audio_id}")
                return True
        return False
    except Exception as e:
        logger.error(f"Failed to increment audio usage: {str(e)}")
        return False

def delete_audio_from_library(audio_id):
    """Delete audio file from library"""
    try:
        metadata = load_audio_library_metadata()
        
        # Find and remove the audio entry
        for i, audio_file in enumerate(metadata["library_files"]):
            if audio_file["id"] == audio_id:
                stored_path = os.path.join(AUDIO_LIBRARY_FOLDER, audio_file["stored_name"])
                
                # Remove file
                if os.path.exists(stored_path):
                    os.remove(stored_path)
                
                # Remove from metadata
                metadata["library_files"].pop(i)
                
                if save_audio_library_metadata(metadata):
                    logger.info(f"Deleted audio file from library: {audio_id}")
                    return True
                else:
                    return False
        
        return False
    except Exception as e:
        logger.error(f"Failed to delete audio from library: {str(e)}")
        return False

def load_image_library_metadata():
    """Load image library metadata"""
    try:
        if os.path.exists(IMAGE_METADATA_FILE):
            with open(IMAGE_METADATA_FILE, 'r') as f:
                return json.load(f)
        else:
            return {"library_files": []}
    except Exception as e:
        logger.error(f"Failed to load image library metadata: {str(e)}")
        return {"library_files": []}

def save_image_library_metadata(metadata):
    """Save image library metadata"""
    try:
        with open(IMAGE_METADATA_FILE, 'w') as f:
            json.dump(metadata, f, indent=2)
        return True
    except Exception as e:
        logger.error(f"Failed to save image library metadata: {str(e)}")
        return False

def generate_image_id():
    """Generate unique ID for image library entries"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    unique_id = uuid.uuid4().hex[:8]
    return f"image_{timestamp}_{unique_id}"

def add_image_to_library(original_filename, file_data):
    """Add image file to library"""
    try:
        metadata = load_image_library_metadata()
        
        # Generate unique ID and stored filename
        image_id = generate_image_id()
        file_extension = original_filename.rsplit('.', 1)[1].lower()
        stored_filename = f"{image_id}.{file_extension}"
        stored_path = os.path.join(IMAGE_LIBRARY_FOLDER, stored_filename)
        
        # Ensure library directory exists
        os.makedirs(IMAGE_LIBRARY_FOLDER, exist_ok=True)
        
        # Save file to library
        try:
            with open(stored_path, 'wb') as f:
                f.write(file_data)
            logger.info(f"Successfully wrote image file: {stored_path}")
        except Exception as e:
            logger.error(f"Failed to write image file {stored_path}: {e}")
            return None, None
        
        # Add to metadata
        image_entry = {
            "id": image_id,
            "original_name": original_filename,
            "stored_name": stored_filename,
            "upload_date": datetime.now().isoformat(),
            "file_size": len(file_data),
            "used_count": 0
        }
        
        metadata["library_files"].append(image_entry)
        
        if save_image_library_metadata(metadata):
            logger.info(f"Added image file to library: {image_id}")
            return image_id, stored_path
        else:
            # Clean up file if metadata save failed
            if os.path.exists(stored_path):
                os.remove(stored_path)
            return None, None
            
    except Exception as e:
        logger.error(f"Failed to add image to library: {str(e)}")
        return None, None

def get_image_library_file_path(image_id):
    """Get file path for image library file by ID"""
    try:
        metadata = load_image_library_metadata()
        for image_file in metadata["library_files"]:
            if image_file["id"] == image_id:
                stored_path = os.path.join(IMAGE_LIBRARY_FOLDER, image_file["stored_name"])
                if os.path.exists(stored_path):
                    return stored_path
                else:
                    logger.warning(f"Image library file not found: {stored_path}")
                    return None
        return None
    except Exception as e:
        logger.error(f"Failed to get image library file path: {str(e)}")
        return None

def increment_image_usage_count(image_id):
    """Increment usage count for image library file"""
    try:
        metadata = load_image_library_metadata()
        
        for image_file in metadata["library_files"]:
            if image_file["id"] == image_id:
                image_file["used_count"] = image_file.get("used_count", 0) + 1
                break
        
        save_image_library_metadata(metadata)
        logger.info(f"Incremented usage count for image: {image_id}")
        
    except Exception as e:
        logger.error(f"Failed to increment image usage count: {str(e)}")

def delete_image_from_library(image_id):
    """Delete image file from library"""
    try:
        metadata = load_image_library_metadata()
        
        # Find and remove the image entry
        for i, image_file in enumerate(metadata["library_files"]):
            if image_file["id"] == image_id:
                stored_path = os.path.join(IMAGE_LIBRARY_FOLDER, image_file["stored_name"])
                
                # Remove file
                if os.path.exists(stored_path):
                    os.remove(stored_path)
                
                # Remove from metadata
                metadata["library_files"].pop(i)
                
                if save_image_library_metadata(metadata):
                    logger.info(f"Deleted image file from library: {image_id}")
                    return True
                else:
                    return False
        
        return False
    except Exception as e:
        logger.error(f"Failed to delete image from library: {str(e)}")
        return False

def handle_audio_for_video_generation(request):
    """Handle audio input for video generation - either upload or library selection"""
    try:
        audio_source = request.form.get('audio_source', 'upload')
        audio_path = None
        audio_id = None
        save_to_library = False
        cleanup_audio = True
        
        if audio_source == 'library':
            # Using library file
            audio_id = request.form.get('library_audio_id')
            if audio_id:
                audio_path = get_audio_library_file_path(audio_id)
                if audio_path:
                    increment_audio_usage(audio_id)
                    cleanup_audio = False  # Don't delete library files
                else:
                    return None, None, True, 'Selected audio file not found in library'
                    
        else:
            # Upload new file
            if 'audio_file' in request.files:
                file = request.files['audio_file']
                if file.filename != '' and allowed_file(file.filename):
                    save_to_library = request.form.get('saveToLibrary') == 'on'
                    
                    if save_to_library:
                        # Save to library and use from there
                        file_data = file.read()
                        audio_id, audio_path = add_audio_to_library(file.filename, file_data)
                        if audio_id:
                            increment_audio_usage(audio_id)
                            cleanup_audio = False  # Don't delete library files
                        else:
                            return None, None, True, 'Failed to save audio to library'
                    else:
                        # Traditional upload to temp folder
                        filename = f"{uuid.uuid4().hex[:8]}_{file.filename}"
                        audio_path = os.path.join(UPLOAD_FOLDER, filename)
                        file.save(audio_path)
                        cleanup_audio = True  # Clean up temp files
        
        return audio_path, audio_id, cleanup_audio, None
        
    except Exception as e:
        logger.error(f"Error handling audio for video generation: {str(e)}")
        return None, None, True, f'Audio handling error: {str(e)}'

def create_ultra_crisp_text_pil(text, fontsize, color, font_name, text_width, 
                                stroke_color=None, stroke_width=0, shadow=False, keep_transparency=False, bold=False, opacity=1.0):
    """Create ultra-crisp text using direct PIL rendering - bypasses MoviePy TextClip completely"""
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    
    # Ultra-high resolution supersampling
    SUPERSAMPLE_FACTOR = 4
    
    # Map common font names to system paths - using actual different fonts
    font_paths = {
        'Arial': '/System/Library/Fonts/Supplemental/Arial.ttf',
        'Helvetica': '/System/Library/Fonts/Helvetica.ttc', 
        'Montserrat': '/System/Library/Fonts/HelveticaNeue.ttc',  # Modern sans-serif
        'Lato': '/System/Library/Fonts/Times.ttc',  # Serif alternative for distinction
        'Roboto': '/System/Library/Fonts/Courier.ttc',  # Monospace for uniqueness
        'Oswald': '/System/Library/Fonts/HelveticaNeue.ttc',  # Bold style alternative
        'Open Sans': '/System/Library/Fonts/Supplemental/Arial.ttf'  # Clean fallback
    }
    
    font_path = font_paths.get(font_name, '/System/Library/Fonts/Arial.ttf')
    
    # High-resolution parameters
    high_res_fontsize = fontsize * SUPERSAMPLE_FACTOR
    high_res_width = text_width * SUPERSAMPLE_FACTOR if text_width else 2000 * SUPERSAMPLE_FACTOR
    
    # Load high-quality TrueType font
    try:
        font = ImageFont.truetype(font_path, high_res_fontsize)
        
        # For bold text, try to find bold variant or simulate with stroke
        if bold:
            # Try to load bold version first
            bold_font_path = font_path.replace('.ttf', ' Bold.ttf').replace('.ttc', ' Bold.ttc')
            try:
                font = ImageFont.truetype(bold_font_path, high_res_fontsize)
            except:
                # If no bold variant, we'll simulate with stroke
                if stroke_width == 0:
                    stroke_width = 2  # Add stroke for bold effect
                    stroke_color = color  # Same color as text
                    
    except:
        # Fallback to default font
        font = ImageFont.load_default()
        logger.warning(f"Could not load font {font_path}, using default")
    
    # Calculate precise text dimensions
    temp_img = Image.new('RGBA', (1, 1), (0, 0, 0, 0))
    temp_draw = ImageDraw.Draw(temp_img)
    
    # Get accurate text bounding box
    bbox = temp_draw.textbbox((0, 0), text, font=font)
    text_width_px = bbox[2] - bbox[0]
    text_height_px = bbox[3] - bbox[1]
    
    # Add padding for effects
    padding = 20 * SUPERSAMPLE_FACTOR
    if stroke_width > 0:
        padding += stroke_width * SUPERSAMPLE_FACTOR * 2
    if shadow:
        padding += 10 * SUPERSAMPLE_FACTOR
    
    # Create high-resolution canvas
    canvas_width = min(text_width_px + padding, high_res_width)
    canvas_height = text_height_px + padding
    
    img = Image.new('RGBA', (canvas_width, canvas_height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Calculate centered position
    x = (canvas_width - text_width_px) // 2
    y = (canvas_height - text_height_px) // 2 - bbox[1]  # Adjust for baseline
    
    # Convert color string to RGB tuple with opacity
    alpha = int(255 * opacity)  # Convert opacity (0.0-1.0) to alpha (0-255)
    if isinstance(color, str):
        if color == 'white':
            color_rgb = (255, 255, 255, alpha)
        elif color == 'black':
            color_rgb = (0, 0, 0, alpha)
        else:
            color_rgb = (255, 255, 255, alpha)  # Default to white
    else:
        # If color is already a tuple, preserve RGB but apply new alpha
        if len(color) >= 3:
            color_rgb = (color[0], color[1], color[2], alpha)
        else:
            color_rgb = (255, 255, 255, alpha)
    
    # Convert stroke color
    if stroke_color:
        if isinstance(stroke_color, str):
            if stroke_color == 'black':
                stroke_rgb = (0, 0, 0, 255)
            elif stroke_color == 'gray':
                stroke_rgb = (128, 128, 128, 255)
            else:
                stroke_rgb = (0, 0, 0, 255)
        else:
            stroke_rgb = stroke_color
    else:
        stroke_rgb = None
    
    # Render shadow if requested
    if shadow:
        shadow_offset = 3 * SUPERSAMPLE_FACTOR
        draw.text((x + shadow_offset, y + shadow_offset), text, 
                 font=font, fill=(0, 0, 0, 128))  # Semi-transparent shadow
    
    # Render text with stroke (outline)
    if stroke_width > 0 and stroke_rgb:
        stroke_w = max(1, stroke_width * SUPERSAMPLE_FACTOR)
        draw.text((x, y), text, font=font, fill=color_rgb,
                 stroke_width=stroke_w, stroke_fill=stroke_rgb)
    else:
        # Render text without stroke
        draw.text((x, y), text, font=font, fill=color_rgb)
    
    # High-quality downsampling using LANCZOS (best quality)
    final_width = canvas_width // SUPERSAMPLE_FACTOR
    final_height = canvas_height // SUPERSAMPLE_FACTOR
    img_final = img.resize((final_width, final_height), Image.LANCZOS)
    
    # Convert to numpy array for MoviePy with proper transparency handling
    img_array = np.array(img_final)
    
    # Create MoviePy ImageClip - handle transparency based on use case
    from moviepy.editor import ImageClip
    if img_final.mode == 'RGBA' and not keep_transparency:
        # For white text on black background - composite onto black
        background = Image.new('RGB', img_final.size, (0, 0, 0))
        background.paste(img_final, mask=img_final.split()[3])  # Use alpha channel as mask
        img_final = background
        img_array = np.array(img_final)
    elif img_final.mode == 'RGBA' and keep_transparency:
        # For bar text - keep transparency so white bar shows through
        pass  # Keep RGBA mode and numpy array as-is
    
    image_clip = ImageClip(img_array, duration=1)
    
    return image_clip

def generate_video(texts, font, audio_path, cleanup_audio=True, bold_bar_text=False):
    """Generate video with revolutionary PIL-based text rendering - completely bypassing MoviePy TextClip"""
    try:
        # Video parameters - exact specifications with new timing
        width, height = 1080, 1920
        duration_scene1 = 5.7  # Main content scene
        duration_scene2 = 0.3  # Brief black screen
        
        # Create high-quality black background
        background = ColorClip(size=(width, height), color=(0, 0, 0), duration=duration_scene1)
        clips = [background]
        
        # Revolutionary top headline with fade-in animation (1s-4s)
        if texts['top_headline'].strip():
            top_text = create_ultra_crisp_text_pil(
                text=texts['top_headline'],
                fontsize=52,
                color='white',
                font_name=font,
                text_width=width-80,
                stroke_color='black',
                stroke_width=2,  # Slightly thicker for definition
                shadow=True,  # Add subtle shadow
                opacity=0.75  # 75% opacity
            )
            # Ultra-gradual fade-in with 0.2s delay
            top_text = (top_text
                       .set_position((80, 360))  # Left-aligned 80px from edge, moved down 100px total
                       .set_duration(duration_scene1)
                       .set_start(0.2)  # Start at 0.2 seconds
                       .crossfadein(5.5))  # Ultra-gradual fade over 5.5 seconds (0.2s to 5.7s)
            clips.append(top_text)
        
        # Calculate bar dimensions for later use - 70% taller and full width
        bar_height = int(100 * 1.7)  # 70% taller = 170px
        bar_y_pos = 500
        text_y_center = bar_y_pos + (bar_height // 2) - 24  # Properly center text (half font size offset)
        
        # Ultra-crisp body lines with PIL rendering
        body_start_y = 820  # Moved down 40px more: 780 -> 820
        line_spacing = 95  # Increased spacing: 65 + 30px = 95px
        body_lines = [
            texts['body_line_1'].strip(),
            texts['body_line_2'].strip(), 
            texts['body_line_3'].strip(),
            texts['body_line_4'].strip()
        ]
        
        # Filter and render only non-empty lines with fade-in animation
        active_lines = [line for line in body_lines if line]
        
        for idx, line in enumerate(active_lines):
            body_text = create_ultra_crisp_text_pil(
                text=line,
                fontsize=52,
                color='white',
                font_name=font,
                text_width=width-80,
                stroke_color='black',
                stroke_width=1,  # Subtle stroke for clarity
                shadow=False,  # Clean look for body text
                opacity=0.75  # 75% opacity
            )
            
            y_pos = body_start_y + (idx * line_spacing)
            # Add ultra-gradual fade-in same as headline with 0.2s delay
            body_text = (body_text
                        .set_position((80, y_pos))  # Left-aligned 80px from left edge
                        .set_duration(duration_scene1)
                        .set_start(0.2)  # Start at 0.2 seconds
                        .crossfadein(5.5))  # Ultra-gradual fade over 5.5 seconds (0.2s to 5.7s)
            clips.append(body_text)
        
        # Compose scene 1 with high quality
        scene1 = CompositeVideoClip(clips)
        
        # Create scene 2 - simple black background
        scene2 = ColorClip(size=(width, height), color=(0, 0, 0), duration=duration_scene2)
        
        # Concatenate scenes first with explicit duration control
        concatenated_video = concatenate_videoclips([scene1, scene2]).set_duration(6.0)
        
        # Now add the white bar that spans the ENTIRE video (6 seconds) on top
        if texts['bar_header'].strip():
            # Create white bar that spans full 6-second duration with explicit timing
            full_white_bar = ColorClip(size=(width, bar_height), color=(255, 255, 255), duration=6.0)
            full_white_bar = full_white_bar.set_position((0, bar_y_pos)).set_start(0.0)
            
            # Create bar text that spans full 6-second duration  
            full_bar_text = create_ultra_crisp_text_pil(
                text=texts['bar_header'],
                fontsize=48,
                color='black',
                font_name=font,
                text_width=width-60,
                stroke_color=None,
                stroke_width=0,
                keep_transparency=True,
                bold=bold_bar_text  # Use checkbox setting for bold
            )
            full_bar_text = (full_bar_text
                           .set_position(('center', text_y_center))
                           .set_duration(6.0)
                           .set_start(0.0))
            
            # Composite the white bar and text over the entire video with explicit duration
            final_video = CompositeVideoClip([concatenated_video, full_white_bar, full_bar_text]).set_duration(6.0)
        else:
            final_video = concatenated_video
        
        # Add audio starting at 5.7 seconds (start of black screen)
        if audio_path and os.path.exists(audio_path):
            try:
                audio = AudioFileClip(audio_path)
                
                # Limit audio to max 0.3 seconds to keep video at exactly 6 seconds
                max_audio_duration = 0.3
                original_duration = audio.duration
                
                if audio.duration > max_audio_duration:
                    logger.info(f"Audio truncated from {original_duration:.1f}s to {max_audio_duration}s to maintain 6-second video duration")
                    audio = audio.subclip(0, max_audio_duration)
                
                audio = audio.set_start(5.7)  # Start audio during black screen
                final_video = final_video.set_audio(audio)
                
                # Ensure final video duration is exactly 6.0 seconds
                final_video = final_video.set_duration(6.0)
                
            except Exception as audio_error:
                logger.warning(f"Could not add audio: {audio_error}")
        
        # Generate unique filename
        video_filename = f"video_{uuid.uuid4().hex[:8]}.mp4"
        video_path = os.path.join(STATIC_FOLDER, video_filename)
        
        # Professional text-optimized video encoding
        final_video.write_videofile(
            video_path,
            codec='libx264',
            audio_codec='aac',
            fps=30,
            preset='slow',                  # Maximum quality encoding
            ffmpeg_params=[
                '-pix_fmt', 'yuv420p',      # Standard compatibility
                '-crf', '16',               # Near-lossless quality (reduced from 18)
                '-profile:v', 'high',       # High profile for advanced features
                '-level:v', '4.1',          # Upgraded level support
                '-x264-params', 'deblock=-2:-1:ref=4:no-dct-decimate=1:psy-rd=1.0:psy-rdo=1.0:me=umh:subme=8',
                '-movflags', '+faststart',  # Web streaming optimization
                '-colorspace', 'bt709',     # HD colorspace
                '-color_primaries', 'bt709',
                '-color_trc', 'bt709',
                '-color_range', 'tv'        # Broadcast legal range
            ],
            bitrate='8000k',               # Ultra-high bitrate for text clarity
            verbose=False,
            logger=None,
            threads=4                      # Parallel encoding
        )
        
        # Clean up all clips properly
        for clip in clips:
            if hasattr(clip, 'close'):
                clip.close()
        scene1.close()
        scene2.close()
        final_video.close()
        
        # Clean up audio file (optional for multi-video generation)
        if cleanup_audio and audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except:
                pass
        
        return video_filename
        
    except Exception as e:
        logger.error(f"Revolutionary PIL video generation error: {str(e)}")
        raise e

def generate_video_two_paragraphs(texts, font, audio_path, cleanup_audio=True, bold_bar_text=False):
    """Generate Black Two Paragraphs format video with staggered text fade-ins"""
    try:
        # Video parameters - same as original
        width, height = 1080, 1920
        duration_scene1 = 5.7  # Main content scene  
        duration_scene2 = 0.3  # Brief black screen
        
        # Create high-quality black background
        background = ColorClip(size=(width, height), color=(0, 0, 0), duration=duration_scene1)
        clips = [background]
        
        # All lines together in one cohesive block
        paragraph_start_y = 600  # All four lines start here
        line_spacing = 80  # Consistent spacing between all lines
        
        # Get body lines (main paragraph content)
        body_lines = [
            texts['body_line_1'].strip(),
            texts['body_line_2'].strip(), 
            texts['body_line_3'].strip(),
            texts['body_line_4'].strip()
        ]
        
        # Filter out empty lines and create staggered fade-in for each body line
        active_lines = [(line, idx) for idx, line in enumerate(body_lines) if line]
        
        for line_idx, (line, original_idx) in enumerate(active_lines):
            # Calculate position - all lines together in one block
            y_pos = paragraph_start_y + (line_idx * line_spacing)
                
            body_text = create_ultra_crisp_text_pil(
                text=line,
                fontsize=52,
                color='white',
                font_name=font,
                text_width=width-160,  # More margin for paragraph style
                stroke_color='black',
                stroke_width=1,
                shadow=False,
                opacity=1.0  # Full opacity for clean paragraph look
            )
            
            # Cinematic staggered timing: each line fades in 1 second apart with 1.7-second dynamic fade
            start_time = line_idx * 1.0  # 0s, 1s, 2s, 3s
            fade_duration = 1.7  # Dynamic 1.7-second fade
            
            body_text = (body_text
                        .set_position((80, y_pos))
                        .set_duration(6.0)  # Ensure text lasts for full video duration
                        .set_start(start_time)
                        .crossfadein(fade_duration))
            clips.append(body_text)
        
        # Bottom text (repurposed bar header) fades in last
        if texts['bar_header'].strip():
            bottom_text = create_ultra_crisp_text_pil(
                text=texts['bar_header'],
                fontsize=48,
                color='white',
                font_name=font,
                text_width=width-160,
                stroke_color=None,
                stroke_width=0,
                keep_transparency=False,
                bold=bold_bar_text,
                opacity=1.0
            )
            
            # Bottom text fades in at 4 seconds (after all body lines) - moved up closer
            bottom_text_y = paragraph_start_y + (4 * line_spacing) + 40  # Just below the 4 main lines
            bottom_text = (bottom_text
                          .set_position((80, bottom_text_y))  # Closer to main text block
                          .set_duration(6.0)  # Ensure text lasts for full video duration
                          .set_start(4.0)  # Start after all body lines (5th line)
                          .crossfadein(1.7))  # Consistent 1.7-second fade to match other lines
            clips.append(bottom_text)
        
        # Compose scene 1
        scene1 = CompositeVideoClip(clips)
        
        # Create scene 2 - simple black background
        scene2 = ColorClip(size=(width, height), color=(0, 0, 0), duration=duration_scene2)
        
        # Concatenate scenes
        final_video = concatenate_videoclips([scene1, scene2]).set_duration(6.0)
        
        # Add audio at the end (same as original)
        if audio_path and os.path.exists(audio_path):
            try:
                audio = AudioFileClip(audio_path)
                max_audio_duration = 0.3
                original_duration = audio.duration
                
                if audio.duration > max_audio_duration:
                    logger.info(f"Audio truncated from {original_duration:.1f}s to {max_audio_duration}s to maintain 6-second video duration")
                    audio = audio.subclip(0, max_audio_duration)
                
                audio = audio.set_start(5.7)
                final_video = final_video.set_audio(audio)
                final_video = final_video.set_duration(6.0)
                
            except Exception as audio_error:
                logger.warning(f"Could not add audio: {audio_error}")
        
        # Generate unique filename
        video_filename = f"video_{uuid.uuid4().hex[:8]}.mp4"
        video_path = os.path.join(STATIC_FOLDER, video_filename)
        
        # Professional encoding (same settings as original)
        final_video.write_videofile(
            video_path,
            codec='libx264',
            audio_codec='aac', 
            fps=30,
            preset='slow',
            ffmpeg_params=[
                '-pix_fmt', 'yuv420p',
                '-crf', '16',
                '-profile:v', 'high',
                '-level:v', '4.1',
                '-x264-params', 'deblock=-2:-1:ref=4:no-dct-decimate=1:psy-rd=1.0:psy-rdo=1.0:me=umh:subme=8',
                '-movflags', '+faststart',
                '-colorspace', 'bt709',
                '-color_primaries', 'bt709',
                '-color_trc', 'bt709',
                '-color_range', 'tv'
            ],
            bitrate='8000k',
            verbose=False,
            logger=None,
            threads=4
        )
        
        # Clean up clips
        for clip in clips:
            if hasattr(clip, 'close'):
                clip.close()
        scene1.close()
        scene2.close()
        final_video.close()
        
        # Clean up audio file (optional)
        if cleanup_audio and audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except:
                pass
        
        return video_filename
        
    except Exception as e:
        logger.error(f"Black Two Paragraphs video generation error: {str(e)}")
        raise e

def generate_video_image_fade_in_out(white_bar_text, image_path, font, audio_path, line_spacing=1.4, cleanup_audio=True, cleanup_image=True):
    """Generate Image Fade In Out format video with white bar and seamless image positioning"""
    try:
        # Video parameters
        width, height = 1080, 1920
        total_duration = 6.0  # Total video duration
        duration_scene1 = 5.7  # Main content scene
        duration_scene2 = 0.3  # Brief black screen
        
        # Create high-quality black background
        background = ColorClip(size=(width, height), color=(0, 0, 0), duration=duration_scene1)
        clips = [background]
        
        # White bar at top - increased size for maximum visibility
        bar_height = 420  # Increased to 420px for prominent display
        bar_y_position = 0  # Position at true top of video
        font_size = 96  # Tripled from 32px for enhanced readability
        if white_bar_text.strip():
            # Create white bar background - persists throughout entire video
            white_bar_bg = ColorClip(size=(width, bar_height), color=(255, 255, 255), duration=total_duration)
            white_bar_bg = white_bar_bg.set_position((0, bar_y_position))
            clips.append(white_bar_bg)
            
            # Handle multi-line text with custom line spacing
            text_lines = white_bar_text.split('\n')
            
            if len(text_lines) == 1:
                # Single line - use center positioning
                bar_text = create_ultra_crisp_text_pil(
                    text=white_bar_text,
                    fontsize=font_size,
                    color='black',
                    font_name=font,
                    text_width=width-80,
                    stroke_color=None,
                    stroke_width=0,
                    shadow=False,
                    bold=True,
                    opacity=1.0,
                    keep_transparency=True  # Remove black background, show white bar
                )
                
                # Add 100px white space above first line, then center the remaining space
                text_y_center = bar_y_position + 100 + (bar_height - 100) // 2 - (font_size // 2)
                bar_text = (bar_text
                           .set_position(('center', text_y_center))  # Properly centered mathematically
                           .set_duration(total_duration))  # Persist throughout entire video
                clips.append(bar_text)
            else:
                # Multi-line text with perfect vertical centering
                line_height = font_size * line_spacing  # Use dynamic font size
                total_text_height = (len(text_lines) - 1) * line_height + font_size  # Actual text block height
                
                # Add 100px white space above first line, then center the text block in remaining space
                start_y = bar_y_position + 100 + (bar_height - 100 - total_text_height) // 2
                
                for i, line in enumerate(text_lines):
                    if line.strip():  # Skip empty lines
                        line_text = create_ultra_crisp_text_pil(
                            text=line.strip(),
                            fontsize=font_size,  # Use consistent font size
                            color='black',
                            font_name=font,
                            text_width=width-80,
                            stroke_color=None,
                            stroke_width=0,
                            shadow=False,
                            bold=True,
                            opacity=1.0,
                            keep_transparency=True  # Remove black background, show white bar
                        )
                        
                        y_pos = start_y + (i * line_height)
                        line_text = (line_text
                                   .set_position(('center', y_pos))
                                   .set_duration(total_duration))  # Persist throughout entire video
                        clips.append(line_text)
        
        # Image directly below bar (seamless positioning - touching the bar)
        if image_path and os.path.exists(image_path):
            try:
                # Load and process image
                image_clip = ImageClip(image_path)
                
                # Calculate image dimensions and positioning with different padding
                padding_horizontal = 70  # 20px original + 50px additional = 70px left/right
                padding_vertical = 20    # Keep original 20px top/bottom
                available_height = height - bar_height - (2 * padding_vertical)  # Height below bar minus top/bottom padding
                available_width = width - (2 * padding_horizontal)  # Width minus left/right padding
                
                # Auto-scale image to fit available space while maintaining aspect ratio
                img_width, img_height = image_clip.size
                
                # Calculate scale factors for both dimensions
                scale_width = available_width / img_width
                scale_height = available_height / img_height
                
                # Use the smaller scale factor to ensure image fits completely
                scale_factor = min(scale_width, scale_height)
                
                # Apply scaling
                new_width = int(img_width * scale_factor)
                new_height = int(img_height * scale_factor)
                
                image_clip = image_clip.resize((new_width, new_height))
                
                # Position image - centered horizontally, below bar with vertical padding
                x_pos = (width - new_width) // 2  # Center horizontally
                y_pos = bar_y_position + bar_height + padding_vertical  # Start below bar with vertical padding
                
                # Apply fade in/out animation: fade in (2.1s) + fade out (2.1s) = 4.2s total fade, 1.8s full visibility
                image_clip = (image_clip
                             .set_position((x_pos, y_pos))
                             .set_duration(6.0)  # 6 seconds total
                             .crossfadein(2.1)   # Fade in for 2.1 seconds (30% faster)
                             .crossfadeout(2.1)) # Fade out for 2.1 seconds (30% faster)
                
                clips.append(image_clip)
                
            except Exception as img_error:
                logger.warning(f"Could not process image: {img_error}")
        
        # Create full video as single composite - no scene concatenation needed
        # Background for entire duration
        full_background = ColorClip(size=(width, height), color=(0, 0, 0), duration=total_duration)
        clips.insert(0, full_background)  # Insert at beginning so it's the bottom layer
        
        # Compose final video with all clips lasting full duration
        final_video = CompositeVideoClip(clips).set_duration(total_duration)
        
        # Add audio (same pattern as other formats)
        if audio_path and os.path.exists(audio_path):
            try:
                audio = AudioFileClip(audio_path)
                max_audio_duration = 0.3
                original_duration = audio.duration
                
                if audio.duration > max_audio_duration:
                    logger.info(f"Audio truncated from {original_duration:.1f}s to {max_audio_duration}s to maintain 6-second video duration")
                    audio = audio.subclip(0, max_audio_duration)
                
                audio = audio.set_start(5.7)
                final_video = final_video.set_audio(audio)
                final_video = final_video.set_duration(6.0)
                
            except Exception as audio_error:
                logger.warning(f"Could not add audio: {audio_error}")
        
        # Generate unique filename
        video_filename = f"video_{uuid.uuid4().hex[:8]}.mp4"
        video_path = os.path.join(STATIC_FOLDER, video_filename)
        
        # Professional encoding (same settings as other formats)
        final_video.write_videofile(
            video_path,
            codec='libx264',
            audio_codec='aac',
            fps=30,
            preset='slow',
            ffmpeg_params=[
                '-pix_fmt', 'yuv420p',
                '-crf', '16',
                '-profile:v', 'high',
                '-level:v', '4.1',
                '-x264-params', 'deblock=-2:-1:ref=4:no-dct-decimate=1:psy-rd=1.0:psy-rdo=1.0:me=umh:subme=8',
                '-movflags', '+faststart',
                '-colorspace', 'bt709',
                '-color_primaries', 'bt709',
                '-color_trc', 'bt709',
                '-color_range', 'tv'
            ],
            bitrate='8000k',
            verbose=False,
            logger=None,
            threads=4
        )
        
        # Clean up clips
        for clip in clips:
            if hasattr(clip, 'close'):
                clip.close()
        final_video.close()
        
        # Clean up files (optional)
        if cleanup_audio and audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except:
                pass
                
        if cleanup_image and image_path and os.path.exists(image_path):
            try:
                os.remove(image_path)
            except:
                pass
        
        return video_filename
        
    except Exception as e:
        logger.error(f"Image Fade In Out video generation error: {str(e)}")
        raise e

def generate_video_background_video_safe_area(text_overlay, background_video_path, font, audio_path, 
                                            flash_in_duration=1.0, display_duration=3.0, flash_out_duration=1.0, 
                                            cleanup_audio=True, cleanup_video=True):
    """Generate Background Video Safe Area format video with auto-sizing text overlay"""
    try:
        # Video parameters
        width, height = 1080, 1920
        total_duration = 6.0
        
        # Safe area coordinates (centered rectangle with padding)
        SAFE_AREA_X = 150  # Left margin
        SAFE_AREA_Y = 600  # Top margin (below potential status bars)
        SAFE_AREA_WIDTH = 780  # Available width (1080 - 2*150)
        SAFE_AREA_HEIGHT = 720  # Available height for text
        
        clips = []
        
        # Load and prepare background video
        if background_video_path and os.path.exists(background_video_path):
            try:
                # Remove audio from background video to ensure only MP3 overlay plays
                background_video = VideoFileClip(background_video_path).without_audio()
                
                # Resize background video to fit screen while maintaining aspect ratio
                # Scale to cover entire screen (crop if necessary)
                video_aspect = background_video.w / background_video.h
                screen_aspect = width / height
                
                if video_aspect > screen_aspect:
                    # Video is wider than screen - scale by height and crop width
                    new_height = height
                    new_width = int(height * video_aspect)
                    x_offset = (new_width - width) // 2
                    background_video = background_video.resize((new_width, new_height)).crop(x1=x_offset, x2=x_offset + width)
                else:
                    # Video is taller than screen - scale by width and crop height
                    new_width = width
                    new_height = int(width / video_aspect)
                    y_offset = (new_height - height) // 2
                    background_video = background_video.resize((new_width, new_height)).crop(y1=y_offset, y2=y_offset + height)
                
                # Set duration and loop if necessary
                if background_video.duration < total_duration:
                    # Loop the video to fill 6 seconds
                    loops_needed = int(total_duration / background_video.duration) + 1
                    background_video = concatenate_videoclips([background_video] * loops_needed)
                
                background_video = background_video.subclip(0, total_duration)
                clips.append(background_video)
                
            except Exception as video_error:
                logger.warning(f"Could not process background video: {video_error}")
                # Fallback to black background
                background_video = ColorClip(size=(width, height), color=(0, 0, 0), duration=total_duration)
                clips.append(background_video)
        else:
            # Default black background if no video provided
            background_video = ColorClip(size=(width, height), color=(0, 0, 0), duration=total_duration)
            clips.append(background_video)
        
        # Create text overlay with auto-sizing
        if text_overlay and text_overlay.strip():
            # Auto-size text to fit safe area
            def calculate_text_size(text, max_width, max_height, font_name, max_lines=2):
                """Calculate optimal font size to fit text in safe area"""
                # Start with a reasonable font size and work down
                font_size = 120
                min_font_size = 20
                
                while font_size >= min_font_size:
                    try:
                        # Create temporary text clip to measure
                        temp_text = create_ultra_crisp_text_pil(
                            text=text,
                            fontsize=font_size,
                            color='white',
                            font_name=font_name,
                            text_width=max_width,
                            stroke_color='black',
                            stroke_width=2,
                            bold=True,
                            opacity=1.0,
                            keep_transparency=True
                        )
                        
                        # Check if text fits within safe area
                        if temp_text.h <= max_height:
                            return font_size
                        
                        # Clean up temporary clip
                        if hasattr(temp_text, 'close'):
                            temp_text.close()
                            
                    except Exception as e:
                        logger.warning(f"Error measuring text at size {font_size}: {e}")
                        
                    font_size -= 5  # Reduce font size and try again
                
                return min_font_size  # Return minimum if nothing fits
            
            # Calculate optimal font size
            optimal_font_size = calculate_text_size(
                text_overlay, 
                SAFE_AREA_WIDTH, 
                SAFE_AREA_HEIGHT, 
                font,
                max_lines=2
            )
            
            # Create the final text clip with optimal size and transparent background
            text_clip = create_ultra_crisp_text_pil(
                text=text_overlay,
                fontsize=optimal_font_size,
                color='white',
                font_name=font,
                text_width=SAFE_AREA_WIDTH,
                stroke_color='black',
                stroke_width=2,
                bold=True,
                opacity=1.0,
                keep_transparency=True  # Ensure transparency is preserved
            )
            
            # Position text in center of safe area
            text_x = SAFE_AREA_X + (SAFE_AREA_WIDTH - text_clip.w) // 2
            text_y = SAFE_AREA_Y + (SAFE_AREA_HEIGHT - text_clip.h) // 2
            
            # Calculate timing
            total_text_duration = flash_in_duration + display_duration + flash_out_duration
            text_start_time = (total_duration - total_text_duration) / 2  # Center the text timing in video
            
            # Apply flash timing effects
            text_clip = (text_clip
                        .set_position((text_x, text_y))
                        .set_start(text_start_time)
                        .set_duration(total_text_duration)
                        .crossfadein(flash_in_duration)
                        .crossfadeout(flash_out_duration))
            
            clips.append(text_clip)
        
        # Compose final video with transparent overlay support
        final_video = CompositeVideoClip(clips, use_bgclip=True)
        
        # Add audio if provided
        if audio_path and os.path.exists(audio_path):
            try:
                audio = AudioFileClip(audio_path)
                max_audio_duration = 0.3
                original_duration = audio.duration
                
                if audio.duration > max_audio_duration:
                    logger.info(f"Audio truncated from {original_duration:.1f}s to {max_audio_duration}s")
                    audio = audio.subclip(0, max_audio_duration)
                
                audio = audio.set_start(5.7)
                final_video = final_video.set_audio(audio)
                final_video = final_video.set_duration(6.0)  # Ensure 6-second total duration
                
            except Exception as audio_error:
                logger.warning(f"Could not add audio: {audio_error}")
        
        # Generate unique filename
        video_filename = f"video_{uuid.uuid4().hex[:8]}.mp4"
        video_path = os.path.join(STATIC_FOLDER, video_filename)
        
        # Professional encoding
        final_video.write_videofile(
            video_path,
            codec='libx264',
            audio_codec='aac',
            fps=30,
            preset='slow',
            ffmpeg_params=[
                '-pix_fmt', 'yuv420p',
                '-crf', '16',
                '-profile:v', 'high',
                '-level:v', '4.1',
                '-x264-params', 'deblock=-2:-1:ref=4:no-dct-decimate=1:psy-rd=1.0:psy-rdo=1.0:me=umh:subme=8',
                '-movflags', '+faststart',
                '-colorspace', 'bt709',
                '-color_primaries', 'bt709',
                '-color_trc', 'bt709',
                '-color_range', 'tv'
            ],
            bitrate='8000k',
            verbose=False,
            logger=None,
            threads=4
        )
        
        # Clean up clips
        for clip in clips:
            if hasattr(clip, 'close'):
                clip.close()
        
        final_video.close()
        
        # Clean up files
        if cleanup_audio and audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except:
                pass
                
        if cleanup_video and background_video_path and os.path.exists(background_video_path):
            try:
                os.remove(background_video_path)
            except:
                pass
        
        return video_filename
        
    except Exception as e:
        logger.error(f"Background Video Safe Area generation error: {str(e)}")
        raise e

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/black-fade')
def black_fade():
    return render_template('black-fade.html')

@app.route('/black-two-paragraphs')
def black_two_paragraphs():
    return render_template('black-two-paragraphs.html')

@app.route('/image-fade-in-out')
def image_fade_in_out():
    return render_template('image-fade-in-out.html')

@app.route('/background-video-safe-area')
def background_video_safe_area():
    return render_template('background-video-safe-area.html')

@app.route('/create-videos', methods=['POST'])
def create_videos():
    try:
        # Extract multiple headlines and bar headers
        headlines = [
            request.form.get('headline_1', '').strip(),
            request.form.get('headline_2', '').strip(),
            request.form.get('headline_3', '').strip()
        ]
        headlines = [h for h in headlines if h]  # Remove empty
        
        bar_headers = [
            request.form.get('bar_header_1', '').strip(),
            request.form.get('bar_header_2', '').strip()
        ]
        bar_headers = [b for b in bar_headers if b]  # Remove empty
        
        # Get shared body text
        body_texts = {
            'body_line_1': request.form.get('body_line_1', ''),
            'body_line_2': request.form.get('body_line_2', ''),
            'body_line_3': request.form.get('body_line_3', ''),
            'body_line_4': request.form.get('body_line_4', '')
        }
        
        font = request.form.get('font', 'Arial')
        bold_bar_text = request.form.get('boldBarText') == 'on'  # Checkbox value
        
        # Handle audio input (upload or library selection)
        audio_path, audio_id, cleanup_audio, audio_error = handle_audio_for_video_generation(request)
        if audio_error:
            return jsonify({'status': 'error', 'message': audio_error}), 400
        
        # Validate required fields
        if not headlines:
            return jsonify({'status': 'error', 'message': 'At least one headline is required'})
        
        # Generate all combinations
        video_files = []
        
        for headline in headlines:
            # If no bar headers, create video with empty bar header
            if not bar_headers:
                bar_headers_to_use = ['']
            else:
                bar_headers_to_use = bar_headers
                
            for bar_header in bar_headers_to_use:
                # Create text combination for this video
                video_texts = {
                    'top_headline': headline,
                    'bar_header': bar_header,
                    **body_texts
                }
                
                # Generate individual video (use shared cleanup setting)
                video_filename = generate_video(video_texts, font, audio_path, cleanup_audio=(cleanup_audio and bar_header == bar_headers_to_use[-1] and headline == headlines[-1]), bold_bar_text=bold_bar_text)
                
                video_files.append({
                    'headline': headline,
                    'bar_header': bar_header,
                    'filename': video_filename,
                    'url': f'/static/{video_filename}'
                })
        
        # Clean up shared audio file after all videos are generated (only for temp uploads)
        if cleanup_audio and audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
                logger.info(f"Cleaned up temporary audio file: {audio_path}")
            except Exception as e:
                logger.warning(f"Failed to clean up audio file: {e}")
        
        logger.info(f"Generated {len(video_files)} videos successfully")
        
        # Save to history after successful generation
        history_data = {
            'headlines': headlines,
            'bar_headers': bar_headers,
            'body_lines': [
                body_texts['body_line_1'],
                body_texts['body_line_2'], 
                body_texts['body_line_3'],
                body_texts['body_line_4']
            ],
            'font': font,
            'audio_filename': os.path.basename(audio_path) if audio_path else None,
            'audio_library_id': audio_id,
            'videos_generated': len(video_files),
            'video_combinations': video_files
        }
        
        history_id = save_generation_history(history_data)
        
        return jsonify({
            'status': 'success',
            'videos': video_files,
            'count': len(video_files),
            'history_id': history_id
        })
        
    except Exception as e:
        logger.error(f"Error in create_videos: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Video generation failed: {str(e)}'
        }), 500

# Keep original single video route for backward compatibility
@app.route('/create-video', methods=['POST'])
def create_video():
    try:
        # Get form data
        texts = {
            'top_headline': request.form.get('top_headline', ''),
            'bar_header': request.form.get('bar_header', ''),
            'body_line_1': request.form.get('body_line_1', ''),
            'body_line_2': request.form.get('body_line_2', ''),
            'body_line_3': request.form.get('body_line_3', ''),
            'body_line_4': request.form.get('body_line_4', '')
        }
        
        font = request.form.get('font', 'Arial')
        bold_bar_text = request.form.get('boldBarText') == 'on'  # Checkbox value
        
        # Handle file upload
        audio_path = None
        if 'audio_file' in request.files:
            file = request.files['audio_file']
            if file.filename != '' and allowed_file(file.filename):
                filename = f"{uuid.uuid4().hex[:8]}_{file.filename}"
                audio_path = os.path.join(UPLOAD_FOLDER, filename)
                file.save(audio_path)
        
        # Validate required fields
        if not any(texts.values()):
            return jsonify({'status': 'error', 'message': 'At least one text field is required'})
        
        # Generate video
        video_filename = generate_video(texts, font, audio_path, cleanup_audio=True, bold_bar_text=bold_bar_text)
        
        return jsonify({
            'status': 'success',
            'url': f'/static/{video_filename}'
        })
        
    except Exception as e:
        logger.error(f"Error in create_video: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Video generation failed: {str(e)}'
        }), 500

@app.route('/create-videos-two-paragraphs', methods=['POST'])
def create_videos_two_paragraphs():
    try:
        # Extract multiple headlines and bar headers (same as original)
        headlines = [
            request.form.get('headline_1', '').strip(),
            request.form.get('headline_2', '').strip(),
            request.form.get('headline_3', '').strip()
        ]
        headlines = [h for h in headlines if h]  # Remove empty
        
        bar_headers = [
            request.form.get('bar_header_1', '').strip(),
            request.form.get('bar_header_2', '').strip()
        ]
        bar_headers = [b for b in bar_headers if b]  # Remove empty
        
        # Get shared body text
        body_texts = {
            'body_line_1': request.form.get('body_line_1', ''),
            'body_line_2': request.form.get('body_line_2', ''),
            'body_line_3': request.form.get('body_line_3', ''),
            'body_line_4': request.form.get('body_line_4', '')
        }
        
        font = request.form.get('font', 'Arial')
        bold_bar_text = request.form.get('boldBarText') == 'on'  # Checkbox value
        
        # Handle audio input (upload or library selection)
        audio_path, audio_id, cleanup_audio, audio_error = handle_audio_for_video_generation(request)
        if audio_error:
            return jsonify({'status': 'error', 'message': audio_error}), 400
        
        # Validate required fields
        if not headlines:
            return jsonify({'status': 'error', 'message': 'At least one headline is required'})
        
        # Generate all combinations using Two Paragraphs format
        video_files = []
        
        for headline in headlines:
            # If no bar headers, create video with empty bar header
            if not bar_headers:
                bar_headers_to_use = ['']
            else:
                bar_headers_to_use = bar_headers
                
            for bar_header in bar_headers_to_use:
                # Create text combination for this video
                video_texts = {
                    'top_headline': headline,  # Used for naming only (not displayed)
                    'bar_header': bar_header,  # Repurposed as bottom text
                    **body_texts
                }
                
                # Generate individual video using Two Paragraphs format (use shared cleanup setting)
                video_filename = generate_video_two_paragraphs(video_texts, font, audio_path, cleanup_audio=(cleanup_audio and bar_header == bar_headers_to_use[-1] and headline == headlines[-1]), bold_bar_text=bold_bar_text)
                
                video_files.append({
                    'headline': headline,
                    'bar_header': bar_header,
                    'filename': video_filename,
                    'url': f'/static/{video_filename}'
                })
        
        # Clean up shared audio file after all videos are generated (only for temp uploads)
        if cleanup_audio and audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
                logger.info(f"Cleaned up temporary audio file: {audio_path}")
            except Exception as e:
                logger.warning(f"Failed to clean up audio file: {e}")
        
        logger.info(f"Generated {len(video_files)} Two Paragraphs videos successfully")
        
        # Save to history after successful generation (same format for compatibility)
        history_data = {
            'headlines': headlines,
            'bar_headers': bar_headers,
            'body_lines': [
                body_texts['body_line_1'],
                body_texts['body_line_2'], 
                body_texts['body_line_3'],
                body_texts['body_line_4']
            ],
            'font': font,
            'format': 'black-two-paragraphs',  # Track which format was used
            'audio_filename': os.path.basename(audio_path) if audio_path else None,
            'audio_library_id': audio_id,
            'videos_generated': len(video_files),
            'video_combinations': video_files
        }
        
        history_id = save_generation_history(history_data)
        
        return jsonify({
            'status': 'success',
            'videos': video_files,
            'count': len(video_files),
            'history_id': history_id
        })
        
    except Exception as e:
        logger.error(f"Error in create_videos_two_paragraphs: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Two Paragraphs video generation failed: {str(e)}'
        }), 500

@app.route('/create-videos-image-fade-in-out', methods=['POST'])
def create_videos_image_fade_in_out():
    try:
        # Extract white bar texts (3 variations)
        white_bar_texts = [
            request.form.get('white_bar_text_1', '').strip(),
            request.form.get('white_bar_text_2', '').strip(),
            request.form.get('white_bar_text_3', '').strip()
        ]
        white_bar_texts = [text for text in white_bar_texts if text]  # Remove empty
        
        font = request.form.get('font', 'Arial')
        line_spacing = float(request.form.get('line_spacing', 1.4))
        
        # Handle audio input (upload or library selection)
        audio_path, audio_id, cleanup_audio, audio_error = handle_audio_for_video_generation(request)
        if audio_error:
            return jsonify({'status': 'error', 'message': audio_error}), 400
        
        # Handle image input (upload or library selection)
        image_paths = []
        selected_image_ids = []
        temp_upload_paths = []  # Track temporary uploads separately for cleanup
        
        # Check if using library images
        image_source = request.form.get('image_source', 'upload')
        
        if image_source == 'library':
            # Get selected library images
            for i in range(1, 4):  # Support up to 3 image selections
                image_id = request.form.get(f'selected_image_{i}')
                if image_id:
                    image_path = get_image_library_file_path(image_id)
                    if image_path:
                        image_paths.append(image_path)
                        selected_image_ids.append(image_id)
                        # Increment usage count
                        increment_image_usage_count(image_id)
        else:
            # Handle uploaded images
            for i in range(1, 4):  # Support up to 3 image uploads
                image_key = f'image_file_{i}'
                if image_key in request.files:
                    file = request.files[image_key]
                    if file.filename and allowed_image_file(file.filename):
                        # Automatically save ALL uploaded images to library for history tracking
                        file.seek(0)  # Reset file pointer to beginning
                        file_data = file.read()
                        image_id, stored_path = add_image_to_library(file.filename, file_data)
                        
                        if image_id and stored_path:
                            # Use library image path for video generation
                            image_paths.append(stored_path)
                            selected_image_ids.append(image_id)
                            logger.info(f"Successfully saved uploaded image to library: {image_id}")
                        else:
                            # Fallback to temporary upload if library save fails
                            file_extension = file.filename.rsplit('.', 1)[1].lower()
                            temp_filename = f"{uuid.uuid4().hex[:8]}.{file_extension}"
                            temp_path = os.path.join(UPLOAD_FOLDER, temp_filename)
                            file.seek(0)  # Reset file pointer again
                            file.save(temp_path)
                            image_paths.append(temp_path)
                            temp_upload_paths.append(temp_path)  # Track for cleanup
                            logger.warning(f"Failed to save to library, using temporary upload: {temp_path}")
        
        # Validate required fields
        if not white_bar_texts:
            return jsonify({'status': 'error', 'message': 'At least one white bar text is required'})
        
        if not image_paths:
            return jsonify({'status': 'error', 'message': 'At least one image is required'})
        
        # Generate all combinations (3x3 matrix)
        video_files = []
        
        for white_bar_text in white_bar_texts:
            for i, image_path in enumerate(image_paths):
                # Determine cleanup flags - only cleanup on last video
                is_last_video = (white_bar_text == white_bar_texts[-1] and i == len(image_paths) - 1)
                cleanup_audio_flag = cleanup_audio and is_last_video
                # Never cleanup individual images during video generation - handle cleanup after all videos
                cleanup_image_flag = False
                
                # Generate video
                video_filename = generate_video_image_fade_in_out(
                    white_bar_text, 
                    image_path, 
                    font, 
                    audio_path, 
                    line_spacing=line_spacing,
                    cleanup_audio=cleanup_audio_flag,
                    cleanup_image=cleanup_image_flag
                )
                
                video_files.append({
                    'white_bar_text': white_bar_text,
                    'image_index': i + 1,
                    'filename': video_filename,
                    'url': f'/static/{video_filename}'
                })
        
        # Clean up temporary uploaded images after all videos are generated (only temp files, not library files)
        if image_source == 'upload' and temp_upload_paths:
            for temp_path in temp_upload_paths:
                if os.path.exists(temp_path):
                    try:
                        os.remove(temp_path)
                        logger.info(f"Cleaned up temporary upload file: {temp_path}")
                    except Exception as e:
                        logger.warning(f"Failed to clean up temporary file {temp_path}: {e}")
        
        # Clean up audio file after all videos are generated (only for temp uploads)
        if cleanup_audio and audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
                logger.info(f"Cleaned up temporary audio file: {audio_path}")
            except Exception as e:
                logger.warning(f"Failed to clean up audio file: {e}")
        
        logger.info(f"Generated {len(video_files)} Image Fade In Out videos successfully")
        
        # Collect detailed image information for history
        image_references = []
        metadata = load_image_library_metadata() if selected_image_ids else None
        
        for image_id in selected_image_ids:
            if metadata:
                for lib_file in metadata["library_files"]:
                    if lib_file["id"] == image_id:
                        image_references.append({
                            "image_id": image_id,
                            "original_name": lib_file["original_name"],
                            "thumbnail_url": f"/api/image-library/{image_id}/download?thumbnail=true",
                            "source": "library"
                        })
                        break
        
        # Save to history after successful generation
        history_data = {
            'white_bar_texts': white_bar_texts,
            'image_source': image_source,
            'selected_image_ids': selected_image_ids,
            'image_references': image_references,  # Enhanced image data
            'font': font,
            'line_spacing': line_spacing,
            'format': 'image-fade-in-out',
            'audio_filename': os.path.basename(audio_path) if audio_path else None,
            'audio_library_id': audio_id,
            'videos_generated': len(video_files),
            'video_combinations': video_files
        }
        
        history_id = save_generation_history(history_data)
        
        return jsonify({
            'status': 'success',
            'videos': video_files,
            'count': len(video_files),
            'history_id': history_id
        })
        
    except Exception as e:
        logger.error(f"Error in create_videos_image_fade_in_out: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Image Fade In Out video generation failed: {str(e)}'
        }), 500

@app.route('/create-videos-background-video-safe-area', methods=['POST'])
def create_videos_background_video_safe_area():
    try:
        # Extract text overlays (multiple variations)
        text_overlays = [
            request.form.get('text_overlay_1', '').strip(),
            request.form.get('text_overlay_2', '').strip(),
            request.form.get('text_overlay_3', '').strip()
        ]
        text_overlays = [text for text in text_overlays if text]  # Remove empty
        
        if not text_overlays:
            return jsonify({
                'status': 'error',
                'message': 'At least one text overlay is required'
            }), 400
        
        # Extract timing parameters
        flash_in_duration = float(request.form.get('flash_in_duration', 1.0))
        display_duration = float(request.form.get('display_duration', 3.0))
        flash_out_duration = float(request.form.get('flash_out_duration', 1.0))
        
        # Validate timing
        total_text_time = flash_in_duration + display_duration + flash_out_duration
        if total_text_time > 6.0:
            return jsonify({
                'status': 'error',
                'message': f'Total text timing ({total_text_time}s) cannot exceed 6 seconds'
            }), 400
        
        font = request.form.get('font', 'Arial')
        
        # Handle background video source
        video_source = request.form.get('video_source', 'upload')
        background_video_path = None
        
        if video_source == 'upload':
            # Handle video file upload
            if 'background_video' in request.files:
                video_file = request.files['background_video']
                if video_file and video_file.filename:
                    # Validate video file
                    allowed_video_extensions = {'mp4', 'mov', 'avi', 'mkv', 'webm'}
                    file_ext = video_file.filename.rsplit('.', 1)[1].lower() if '.' in video_file.filename else ''
                    
                    if file_ext not in allowed_video_extensions:
                        return jsonify({
                            'status': 'error',
                            'message': f'Invalid video format. Allowed: {", ".join(allowed_video_extensions)}'
                        }), 400
                    
                    # Save uploaded video
                    video_filename = f"{uuid.uuid4().hex[:8]}_{video_file.filename}"
                    background_video_path = os.path.join(UPLOAD_FOLDER, video_filename)
                    video_file.save(background_video_path)
            
            if not background_video_path:
                return jsonify({
                    'status': 'error',
                    'message': 'Background video is required'
                }), 400
        
        # Handle audio input (reuse existing audio handling)
        audio_path, audio_id, cleanup_audio, audio_error = handle_audio_for_video_generation(request)
        if audio_error:
            return jsonify({'status': 'error', 'message': audio_error}), 400
        
        # Generate videos for each text overlay
        video_files = []
        total_videos = len(text_overlays)
        
        for index, text_overlay in enumerate(text_overlays):
            is_last_video = (index == total_videos - 1)
            cleanup_audio_flag = cleanup_audio and is_last_video
            cleanup_video_flag = False  # Don't cleanup during generation
            
            # Generate video
            video_filename = generate_video_background_video_safe_area(
                text_overlay=text_overlay,
                background_video_path=background_video_path,
                font=font,
                audio_path=audio_path,
                flash_in_duration=flash_in_duration,
                display_duration=display_duration,
                flash_out_duration=flash_out_duration,
                cleanup_audio=cleanup_audio_flag,
                cleanup_video=cleanup_video_flag
            )
            
            video_files.append({
                'filename': video_filename,
                'url': f'/static/{video_filename}',
                'text_overlay': text_overlay,
                'video_index': index + 1
            })
        
        # Cleanup background video after all videos are generated
        if background_video_path and os.path.exists(background_video_path):
            try:
                os.remove(background_video_path)
            except:
                pass
        
        # Save to history
        history_id = generate_history_id()
        history_entry = {
            'id': history_id,
            'timestamp': datetime.now().isoformat(),
            'text_overlays': text_overlays,
            'font': font,
            'flash_in_duration': flash_in_duration,
            'display_duration': display_duration,
            'flash_out_duration': flash_out_duration,
            'format': 'background-video-safe-area',
            'audio_filename': os.path.basename(audio_path) if audio_path else None,
            'audio_library_id': audio_id,
            'videos_generated': len(video_files),
            'video_combinations': video_files
        }
        
        save_generation_history(history_entry)
        
        return jsonify({
            'status': 'success',
            'videos': video_files,
            'count': len(video_files),
            'history_id': history_id
        })
        
    except Exception as e:
        logger.error(f"Error in create_videos_background_video_safe_area: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Background Video Safe Area generation failed: {str(e)}'
        }), 500

# History API Routes
@app.route('/api/history', methods=['GET'])
def get_history():
    """Get all generation history"""
    try:
        history_entries = load_generation_history()
        return jsonify({
            'status': 'success',
            'history': history_entries,
            'count': len(history_entries)
        })
    except Exception as e:
        logger.error(f"Error getting history: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Failed to load history: {str(e)}'
        }), 500

@app.route('/api/history/<history_id>', methods=['GET'])
def get_specific_history(history_id):
    """Get specific generation history by ID"""
    try:
        history_entry = load_specific_history(history_id)
        
        if history_entry:
            return jsonify({
                'status': 'success',
                'history': history_entry
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'History entry not found'
            }), 404
            
    except Exception as e:
        logger.error(f"Error getting specific history {history_id}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Failed to load history: {str(e)}'
        }), 500

@app.route('/api/history', methods=['POST'])
def save_history():
    """Save generation history"""
    try:
        history_data = request.get_json()
        
        if not history_data:
            return jsonify({
                'status': 'error',
                'message': 'No history data provided'
            }), 400
        
        history_id = save_generation_history(history_data)
        
        if history_id:
            return jsonify({
                'status': 'success',
                'history_id': history_id,
                'message': 'History saved successfully'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Failed to save history'
            }), 500
            
    except Exception as e:
        logger.error(f"Error saving history: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Failed to save history: {str(e)}'
        }), 500

@app.route('/api/history/<history_id>', methods=['DELETE'])
def delete_history(history_id):
    """Delete specific generation history"""
    try:
        success = delete_generation_history(history_id)
        
        if success:
            return jsonify({
                'status': 'success',
                'message': 'History deleted successfully'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'History entry not found'
            }), 404
            
    except Exception as e:
        logger.error(f"Error deleting history {history_id}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Failed to delete history: {str(e)}'
        }), 500

# Audio Library API Routes
@app.route('/api/audio-library', methods=['GET'])
def get_audio_library():
    """Get all audio library files"""
    try:
        metadata = load_audio_library_metadata()
        return jsonify({
            'status': 'success',
            'library_files': metadata["library_files"],
            'count': len(metadata["library_files"])
        })
    except Exception as e:
        logger.error(f"Error getting audio library: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Failed to load audio library: {str(e)}'
        }), 500

@app.route('/api/audio-library', methods=['POST'])
def upload_to_audio_library():
    """Upload new audio file to library"""
    try:
        if 'audio_file' not in request.files:
            return jsonify({
                'status': 'error',
                'message': 'No audio file provided'
            }), 400
        
        file = request.files['audio_file']
        if file.filename == '' or not allowed_file(file.filename):
            return jsonify({
                'status': 'error',
                'message': 'Invalid audio file'
            }), 400
        
        # Read file data
        file_data = file.read()
        
        # Check for duplicate files (simple size check for now)
        metadata = load_audio_library_metadata()
        for existing_file in metadata["library_files"]:
            if (existing_file["original_name"] == file.filename and 
                existing_file["file_size"] == len(file_data)):
                return jsonify({
                    'status': 'error',
                    'message': f'File "{file.filename}" already exists in library'
                }), 400
        
        audio_id, stored_path = add_audio_to_library(file.filename, file_data)
        
        if audio_id:
            return jsonify({
                'status': 'success',
                'audio_id': audio_id,
                'message': f'Audio file "{file.filename}" added to library'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Failed to add audio file to library'
            }), 500
            
    except Exception as e:
        logger.error(f"Error uploading to audio library: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Upload failed: {str(e)}'
        }), 500

@app.route('/api/audio-library/<audio_id>', methods=['DELETE'])
def delete_from_audio_library(audio_id):
    """Delete audio file from library"""
    try:
        success = delete_audio_from_library(audio_id)
        
        if success:
            return jsonify({
                'status': 'success',
                'message': 'Audio file deleted from library'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Audio file not found in library'
            }), 404
            
    except Exception as e:
        logger.error(f"Error deleting from audio library {audio_id}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Failed to delete audio file: {str(e)}'
        }), 500

@app.route('/api/audio-library/<audio_id>/download')
def download_from_audio_library(audio_id):
    """Download audio file from library"""
    try:
        metadata = load_audio_library_metadata()
        
        for audio_file in metadata["library_files"]:
            if audio_file["id"] == audio_id:
                stored_path = os.path.join(AUDIO_LIBRARY_FOLDER, audio_file["stored_name"])
                if os.path.exists(stored_path):
                    return send_from_directory(
                        AUDIO_LIBRARY_FOLDER, 
                        audio_file["stored_name"],
                        as_attachment=True,
                        download_name=audio_file["original_name"]
                    )
                else:
                    return jsonify({
                        'status': 'error',
                        'message': 'Audio file not found'
                    }), 404
        
        return jsonify({
            'status': 'error',
            'message': 'Audio file not found in library'
        }), 404
        
    except Exception as e:
        logger.error(f"Error downloading from audio library {audio_id}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Download failed: {str(e)}'
        }), 500

@app.route('/api/image-library', methods=['GET'])
def get_image_library():
    """Get all image library files"""
    try:
        metadata = load_image_library_metadata()
        
        # Check for missing files and clean up metadata
        valid_files = []
        files_removed = 0
        
        for image_file in metadata["library_files"]:
            stored_path = os.path.join(IMAGE_LIBRARY_FOLDER, image_file["stored_name"])
            if os.path.exists(stored_path):
                valid_files.append(image_file)
            else:
                files_removed += 1
                logger.warning(f"Removing missing image from metadata: {image_file['stored_name']}")
        
        # Update metadata if files were removed
        if files_removed > 0:
            metadata["library_files"] = valid_files
            save_image_library_metadata(metadata)
            logger.info(f"Cleaned up {files_removed} missing files from image library metadata")
        
        return jsonify({
            'status': 'success',
            'library_files': valid_files,
            'count': len(valid_files)
        })
    except Exception as e:
        logger.error(f"Error getting image library: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Failed to load image library: {str(e)}'
        }), 500

@app.route('/api/image-library', methods=['POST'])
def upload_to_image_library():
    """Upload new image file to library"""
    try:
        if 'image_file' not in request.files:
            return jsonify({
                'status': 'error',
                'message': 'No image file provided'
            }), 400
        
        file = request.files['image_file']
        if file.filename == '' or not allowed_image_file(file.filename):
            return jsonify({
                'status': 'error',
                'message': 'Invalid image file'
            }), 400
        
        # Read file data
        file_data = file.read()
        
        # Check for duplicate files (simple size check for now)
        metadata = load_image_library_metadata()
        for existing_file in metadata["library_files"]:
            if (existing_file["original_name"] == file.filename and 
                existing_file["file_size"] == len(file_data)):
                return jsonify({
                    'status': 'error',
                    'message': f'File "{file.filename}" already exists in library'
                }), 400
        
        image_id, stored_path = add_image_to_library(file.filename, file_data)
        
        if image_id:
            return jsonify({
                'status': 'success',
                'image_id': image_id,
                'message': f'Image file "{file.filename}" added to library'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Failed to add image file to library'
            }), 500
            
    except Exception as e:
        logger.error(f"Error uploading to image library: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Upload failed: {str(e)}'
        }), 500

@app.route('/api/image-library/<image_id>', methods=['DELETE'])
def delete_from_image_library(image_id):
    """Delete image file from library"""
    try:
        success = delete_image_from_library(image_id)
        
        if success:
            return jsonify({
                'status': 'success',
                'message': 'Image file deleted from library'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Image file not found in library'
            }), 404
            
    except Exception as e:
        logger.error(f"Error deleting from image library {image_id}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Failed to delete image file: {str(e)}'
        }), 500

@app.route('/api/image-library/<image_id>/download')
def download_from_image_library(image_id):
    """Download image file from library"""
    try:
        metadata = load_image_library_metadata()
        
        for image_file in metadata["library_files"]:
            if image_file["id"] == image_id:
                stored_path = os.path.join(IMAGE_LIBRARY_FOLDER, image_file["stored_name"])
                if os.path.exists(stored_path):
                    # Check if this is a thumbnail request (for inline display)
                    is_thumbnail = request.args.get('thumbnail') == 'true'
                    
                    if is_thumbnail:
                        return send_from_directory(
                            IMAGE_LIBRARY_FOLDER, 
                            image_file["stored_name"],
                            as_attachment=False  # Display inline for thumbnails
                        )
                    else:
                        return send_from_directory(
                            IMAGE_LIBRARY_FOLDER, 
                            image_file["stored_name"],
                            as_attachment=True,
                            download_name=image_file["original_name"]
                        )
                else:
                    return jsonify({
                        'status': 'error',
                        'message': 'Image file not found'
                    }), 404
        
        return jsonify({
            'status': 'error',
            'message': 'Image file not found in library'
        }), 404
        
    except Exception as e:
        logger.error(f"Error downloading from image library {image_id}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Download failed: {str(e)}'
        }), 500

@app.route('/static/<filename>')
def serve_static(filename):
    return send_from_directory(STATIC_FOLDER, filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5010, debug=True)