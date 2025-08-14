import os
import uuid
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
ALLOWED_EXTENSIONS = {'mp3', 'wav'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(STATIC_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def create_ultra_crisp_text_pil(text, fontsize, color, font_name, text_width, 
                                stroke_color=None, stroke_width=0, shadow=False):
    """Create ultra-crisp text using direct PIL rendering - bypasses MoviePy TextClip completely"""
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    
    # Ultra-high resolution supersampling
    SUPERSAMPLE_FACTOR = 4
    
    # Map common font names to system paths
    font_paths = {
        'Arial': '/System/Library/Fonts/Arial.ttf',
        'Helvetica': '/System/Library/Fonts/Helvetica.ttf', 
        'Montserrat': '/System/Library/Fonts/Arial.ttf',  # Fallback
        'Lato': '/System/Library/Fonts/Arial.ttf',  # Fallback
        'Roboto': '/System/Library/Fonts/Arial.ttf',  # Fallback
        'Oswald': '/System/Library/Fonts/Arial.ttf',  # Fallback
        'Open Sans': '/System/Library/Fonts/Arial.ttf'  # Fallback
    }
    
    font_path = font_paths.get(font_name, '/System/Library/Fonts/Arial.ttf')
    
    # High-resolution parameters
    high_res_fontsize = fontsize * SUPERSAMPLE_FACTOR
    high_res_width = text_width * SUPERSAMPLE_FACTOR if text_width else 2000 * SUPERSAMPLE_FACTOR
    
    # Load high-quality TrueType font
    try:
        font = ImageFont.truetype(font_path, high_res_fontsize)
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
    
    # Convert color string to RGB tuple
    if isinstance(color, str):
        if color == 'white':
            color_rgb = (255, 255, 255, 255)
        elif color == 'black':
            color_rgb = (0, 0, 0, 255)
        else:
            color_rgb = (255, 255, 255, 255)  # Default to white
    else:
        color_rgb = color
    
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
    
    # Convert to RGB if needed (MoviePy prefers RGB)
    if img.mode == 'RGBA':
        # Create RGB version with black background
        rgb_img = Image.new('RGB', img.size, (0, 0, 0))
        rgb_img.paste(img, mask=img.split()[3])  # Use alpha as mask
        img = rgb_img
    
    # High-quality downsampling using LANCZOS (best quality)
    final_width = canvas_width // SUPERSAMPLE_FACTOR
    final_height = canvas_height // SUPERSAMPLE_FACTOR
    img_final = img.resize((final_width, final_height), Image.LANCZOS)
    
    # Convert to numpy array for MoviePy
    img_array = np.array(img_final)
    
    # Create MoviePy ImageClip instead of TextClip
    from moviepy.editor import ImageClip
    image_clip = ImageClip(img_array, duration=1)  # Duration will be set later
    
    return image_clip

def generate_video(texts, font, audio_path):
    """Generate video with revolutionary PIL-based text rendering - completely bypassing MoviePy TextClip"""
    try:
        # Video parameters - exact specifications
        width, height = 1080, 1920
        duration_scene1 = 5.0
        duration_scene2 = 1.0
        
        # Create high-quality black background
        background = ColorClip(size=(width, height), color=(0, 0, 0), duration=duration_scene1)
        clips = [background]
        
        # Revolutionary top headline - ultra-crisp PIL rendering
        if texts['top_headline'].strip():
            top_text = create_ultra_crisp_text_pil(
                text=texts['top_headline'],
                fontsize=72,
                color='white',
                font_name=font,
                text_width=width-80,
                stroke_color='black',
                stroke_width=2,  # Slightly thicker for definition
                shadow=True  # Add subtle shadow
            )
            top_text = top_text.set_position(('center', 150)).set_duration(duration_scene1)
            clips.append(top_text)
        
        # Enhanced white bar with PIL-rendered text
        if texts['bar_header'].strip():
            # Calculate bar dimensions
            bar_height = 100  # Fixed height for consistency
            bar_y_pos = 500
            
            # Create white bar background
            white_bar = ColorClip(size=(width-40, bar_height), color=(255, 255, 255), duration=duration_scene1)
            white_bar = white_bar.set_position(('center', bar_y_pos))
            clips.append(white_bar)
            
            # Ultra-crisp bar text with PIL
            bar_text = create_ultra_crisp_text_pil(
                text=texts['bar_header'],
                fontsize=48,
                color='black',
                font_name=font,
                text_width=width-100,
                stroke_color=None,  # No stroke needed on white background
                stroke_width=0
            )
            
            # Center the text within the bar
            text_y_center = bar_y_pos + (bar_height - 48) // 2  # Approximate centering
            bar_text = bar_text.set_position(('center', text_y_center)).set_duration(duration_scene1)
            clips.append(bar_text)
        
        # Ultra-crisp body lines with PIL rendering
        body_start_y = 720
        line_spacing = 85
        body_lines = [
            texts['body_line_1'].strip(),
            texts['body_line_2'].strip(), 
            texts['body_line_3'].strip()
        ]
        
        # Filter and render only non-empty lines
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
                shadow=False  # Clean look for body text
            )
            
            y_pos = body_start_y + (idx * line_spacing)
            body_text = body_text.set_position(('center', y_pos)).set_duration(duration_scene1)
            clips.append(body_text)
        
        # Compose scene 1 with high quality
        scene1 = CompositeVideoClip(clips)
        
        # Create scene 2 (pure black screen)
        scene2 = ColorClip(size=(width, height), color=(0, 0, 0), duration=duration_scene2)
        
        # Concatenate scenes
        final_video = concatenate_videoclips([scene1, scene2])
        
        # Add audio starting at 5 seconds with high quality
        if audio_path and os.path.exists(audio_path):
            try:
                audio = AudioFileClip(audio_path)
                audio = audio.set_start(5.0)
                final_video = final_video.set_audio(audio)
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
        
        # Clean up audio file
        if audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except:
                pass
        
        return video_filename
        
    except Exception as e:
        logger.error(f"Revolutionary PIL video generation error: {str(e)}")
        raise e

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/create-video', methods=['POST'])
def create_video():
    try:
        # Get form data
        texts = {
            'top_headline': request.form.get('top_headline', ''),
            'bar_header': request.form.get('bar_header', ''),
            'body_line_1': request.form.get('body_line_1', ''),
            'body_line_2': request.form.get('body_line_2', ''),
            'body_line_3': request.form.get('body_line_3', '')
        }
        
        font = request.form.get('font', 'Arial')
        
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
        video_filename = generate_video(texts, font, audio_path)
        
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

@app.route('/static/<filename>')
def serve_static(filename):
    return send_from_directory(STATIC_FOLDER, filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5010, debug=True)