# Quick-Cut Video Generator

A professional web application for creating ultra-crisp vertical videos with custom text overlays and audio. Built with Flask and MoviePy, featuring revolutionary PIL-based text rendering for broadcast-quality results.

## Features

- ✨ **Ultra-Crisp Text Rendering**: Revolutionary 4x supersampling with PIL/Pillow for broadcast-quality text
- 📱 **Vertical Video Format**: Perfect 9:16 aspect ratio (1080x1920) for social media
- 🎨 **Professional Typography**: Direct TrueType font loading with advanced anti-aliasing
- 🎵 **Audio Integration**: Upload MP3/WAV audio that plays during the final second
- 🖥️ **Modern Web Interface**: Responsive design with drag-and-drop file upload
- ⚡ **High Performance**: Optimized rendering pipeline with proper memory management

## Video Specifications

- **Duration**: 6 seconds (5s text + 1s silent)
- **Resolution**: 1080x1920 pixels (9:16 aspect ratio)
- **Frame Rate**: 30 fps
- **Quality**: Near-lossless (CRF 16) with 8000k bitrate
- **Audio**: AAC encoding, starts at 5-second mark

## Text Layout

1. **Top Headline**: Large white text at the top (72px)
2. **White Bar Section**: Prominent white bar with centered black text (48px)  
3. **Body Lines**: Up to 3 lines of white text with optimized spacing (52px)

## Requirements

- Python 3.8+
- ImageMagick 7.x
- FFmpeg
- macOS/Linux (tested on macOS)

## Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/quick-cut-video-generator.git
   cd quick-cut-video-generator
   ```

2. **Install system dependencies**:
   ```bash
   # macOS with Homebrew
   brew install imagemagick ffmpeg
   
   # Ubuntu/Debian
   sudo apt-get install imagemagick ffmpeg
   ```

3. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**:
   ```bash
   python app.py
   ```

5. **Open in browser**:
   - Local: http://127.0.0.1:5010
   - Network: http://your-ip:5010

## Usage

1. **Fill in text fields**:
   - Top Headline (optional)
   - Bar Header Text (optional) 
   - Main Body Lines 1-3 (optional)

2. **Select font** from the dropdown menu

3. **Upload audio file** (MP3 or WAV) using drag-and-drop or file picker

4. **Click "Create Video"** and wait for processing

5. **Preview and download** your generated video

## Technical Architecture

### Revolutionary Text Rendering
- **PIL-based Engine**: Completely bypasses MoviePy's ImageMagick TextClip
- **4x Supersampling**: Ultra-high resolution rendering with LANCZOS downscaling
- **Professional Typography**: Direct TrueType font loading with full hinting support
- **Advanced Effects**: Shadows, strokes, and precision positioning

### Video Encoding Optimization
- **Text-Optimized Settings**: Custom FFmpeg parameters for crisp text
- **Professional Quality**: CRF 16 (near-lossless) encoding
- **High Bitrate**: 8000k for maximum text clarity
- **Broadcast Standards**: bt709 colorspace with legal range

### Performance Features
- **Memory Management**: Proper cleanup of video clips and resources
- **Parallel Processing**: Multi-threaded encoding for faster generation
- **Error Handling**: Robust fallback systems and validation

## Development

### Project Structure
```
quick-cut-video-generator/
├── app.py                 # Main Flask application
├── templates/
│   └── index.html        # Web interface
├── static/               # Generated videos (gitignored)
├── uploads/              # Temporary audio files (gitignored)
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

### Key Functions
- `create_ultra_crisp_text_pil()`: Revolutionary PIL text rendering
- `generate_video()`: Main video composition pipeline
- Advanced FFmpeg parameter optimization for text content

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with [MoviePy](https://github.com/Zulko/moviepy) for video processing
- Uses [PIL/Pillow](https://pillow.readthedocs.io/) for revolutionary text rendering
- [Flask](https://flask.palletsprojects.com/) for the web framework
- [FFmpeg](https://ffmpeg.org/) for professional video encoding

## Changelog

### v1.0.0 - Revolutionary Text Rendering
- Complete replacement of MoviePy TextClip with custom PIL engine
- 4x supersampling pipeline for ultra-crisp text
- Professional video encoding optimization
- Modern responsive web interface
- Comprehensive error handling and validation

---

**Generate professional-quality vertical videos with ultra-crisp text in seconds!** 🎬✨