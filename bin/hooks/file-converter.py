#!/usr/bin/env python3

import json
import sys
import os
import subprocess
import configparser
from datetime import datetime


_ = r"""
File Converter hook for copyparty

usage as global config:
    --xau f,t60,j,bin/hooks/file-converter.py

parameters explained,
    xau = execute after upload
    f   = fork; don't delay other hooks while this is running
    t60 = timeout if it's still running after 60 sec
    j   = this hook needs upload information as json (not just the filename)

usage as a volflag (per-volume config):
    -v srv/files:files:r:rw,ed:c,xau=f,t60,j,bin/hooks/file-converter.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

This hook provides:
1. Image format conversion (e.g., PNG to JPEG)
2. Document format conversion (e.g., DOCX to PDF)
3. Video format conversion and compression
4. Audio format conversion

Configuration:
- Create a config file at ~/.copyparty/file-converter.conf
- See example config below

Example config (~/.copyparty/file-converter.conf):
[general]
enabled = true
output_folder = ~/.copyparty/converted

[image]
enabled = true
convert_to = jpeg
quality = 85

[document]
enabled = true
convert_to = pdf

[video]
enabled = false
convert_to = mp4
quality = medium

[audio]
enabled = false
convert_to = mp3
quality = 128k
"""

# Configuration file path
CONFIG_FILE = os.path.expanduser("~/.copyparty/file-converter.conf")

# Supported image extensions
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}

# Supported document extensions
DOCUMENT_EXTENSIONS = {".docx", ".doc", ".odt", ".txt", ".rtf"}

# Supported video extensions
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"}

# Supported audio extensions
AUDIO_EXTENSIONS = {".mp3", ".wav", ".flac", ".ogg", ".aac", ".m4a"}

# Load configuration
def load_config():
    """Load configuration from file"""
    config = configparser.ConfigParser()
    if os.path.exists(CONFIG_FILE):
        config.read(CONFIG_FILE)
    return config

# Check if file converter is enabled
def is_enabled():
    """Check if file converter is enabled"""
    config = load_config()
    try:
        return config.getboolean("general", "enabled", fallback=True)
    except:
        return True

# Get output folder
def get_output_folder():
    """Get output folder from config"""
    config = load_config()
    try:
        return os.path.expanduser(config.get("general", "output_folder", fallback="~/.copyparty/converted"))
    except:
        return os.path.expanduser("~/.copyparty/converted")

# Ensure output folder exists
def ensure_output_folder():
    """Ensure output folder exists"""
    output_folder = get_output_folder()
    os.makedirs(output_folder, exist_ok=True)

# Check if file is an image
def is_image_file(file_path):
    """Check if file is an image"""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in IMAGE_EXTENSIONS

# Check if file is a document
def is_document_file(file_path):
    """Check if file is a document"""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in DOCUMENT_EXTENSIONS

# Check if file is a video
def is_video_file(file_path):
    """Check if file is a video"""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in VIDEO_EXTENSIONS

# Check if file is an audio
def is_audio_file(file_path):
    """Check if file is an audio"""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in AUDIO_EXTENSIONS

# Convert image file
def convert_image(file_path):
    """Convert image file"""
    config = load_config()
    if not config.getboolean("image", "enabled", fallback=True):
        return None
    
    output_format = config.get("image", "convert_to", fallback="jpeg")
    quality = config.get("image", "quality", fallback="85")
    
    try:
        ensure_output_folder()
        output_folder = get_output_folder()
        file_name = os.path.basename(file_path)
        output_name = f"{os.path.splitext(file_name)[0]}.{output_format}"
        output_path = os.path.join(output_folder, output_name)
        
        # Use ImageMagick convert command
        result = subprocess.run(
            ["convert", file_path, "-quality", quality, output_path],
            capture_output=True, text=True, timeout=60
        )
        
        if result.returncode == 0:
            return output_path
        else:
            print(f"Error converting image: {result.stderr}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"Error converting image: {e}", file=sys.stderr)
        return None

# Convert document file
def convert_document(file_path):
    """Convert document file"""
    config = load_config()
    if not config.getboolean("document", "enabled", fallback=True):
        return None
    
    output_format = config.get("document", "convert_to", fallback="pdf")
    
    try:
        ensure_output_folder()
        output_folder = get_output_folder()
        file_name = os.path.basename(file_path)
        output_name = f"{os.path.splitext(file_name)[0]}.{output_format}"
        output_path = os.path.join(output_folder, output_name)
        
        # Use LibreOffice to convert documents
        result = subprocess.run(
            ["soffice", "--headless", "--convert-to", output_format, "--outdir", output_folder, file_path],
            capture_output=True, text=True, timeout=120
        )
        
        if result.returncode == 0:
            return output_path
        else:
            print(f"Error converting document: {result.stderr}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"Error converting document: {e}", file=sys.stderr)
        return None

# Convert video file
def convert_video(file_path):
    """Convert video file"""
    config = load_config()
    if not config.getboolean("video", "enabled", fallback=False):
        return None
    
    output_format = config.get("video", "convert_to", fallback="mp4")
    quality = config.get("video", "quality", fallback="medium")
    
    # Map quality to encoding parameters
    quality_map = {
        "low": "-crf 30 -preset slow",
        "medium": "-crf 23 -preset medium",
        "high": "-crf 18 -preset fast"
    }
    
    encode_params = quality_map.get(quality, quality_map["medium"])
    
    try:
        ensure_output_folder()
        output_folder = get_output_folder()
        file_name = os.path.basename(file_path)
        output_name = f"{os.path.splitext(file_name)[0]}.{output_format}"
        output_path = os.path.join(output_folder, output_name)
        
        # Use ffmpeg to convert video
        result = subprocess.run(
            ["ffmpeg", "-i", file_path, "-c:v", "libx264", "-c:a", "aac", 
             "-crf", "23", "-preset", "medium", "-y", output_path],
            capture_output=True, text=True, timeout=300
        )
        
        if result.returncode == 0:
            return output_path
        else:
            print(f"Error converting video: {result.stderr}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"Error converting video: {e}", file=sys.stderr)
        return None

# Convert audio file
def convert_audio(file_path):
    """Convert audio file"""
    config = load_config()
    if not config.getboolean("audio", "enabled", fallback=False):
        return None
    
    output_format = config.get("audio", "convert_to", fallback="mp3")
    quality = config.get("audio", "quality", fallback="128k")
    
    try:
        ensure_output_folder()
        output_folder = get_output_folder()
        file_name = os.path.basename(file_path)
        output_name = f"{os.path.splitext(file_name)[0]}.{output_format}"
        output_path = os.path.join(output_folder, output_name)
        
        # Use ffmpeg to convert audio
        result = subprocess.run(
            ["ffmpeg", "-i", file_path, "-b:a", quality, "-y", output_path],
            capture_output=True, text=True, timeout=120
        )
        
        if result.returncode == 0:
            return output_path
        else:
            print(f"Error converting audio: {result.stderr}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"Error converting audio: {e}", file=sys.stderr)
        return None

# Process file conversion
def process_conversion(file_path):
    """Process file conversion based on file type"""
    converted_paths = []
    
    if is_image_file(file_path):
        converted_path = convert_image(file_path)
        if converted_path:
            converted_paths.append(converted_path)
    elif is_document_file(file_path):
        converted_path = convert_document(file_path)
        if converted_path:
            converted_paths.append(converted_path)
    elif is_video_file(file_path):
        converted_path = convert_video(file_path)
        if converted_path:
            converted_paths.append(converted_path)
    elif is_audio_file(file_path):
        converted_path = convert_audio(file_path)
        if converted_path:
            converted_paths.append(converted_path)
    
    return converted_paths

# Generate conversion status page
def generate_conversion_status_page():
    """Generate conversion status page"""
    config = load_config()
    output_folder = get_output_folder()
    
    # Get recent conversions
    recent_conversions = []
    if os.path.exists(output_folder):
        converted_files = [f for f in os.listdir(output_folder) if os.path.isfile(os.path.join(output_folder, f))]
        converted_files.sort(key=lambda x: os.path.getmtime(os.path.join(output_folder, x)), reverse=True)[:10]
        
        for file_name in converted_files[:10]:
            file_path = os.path.join(output_folder, file_name)
            mtime = os.path.getmtime(file_path)
            mtime_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
            size = os.path.getsize(file_path)
            size_str = f"{size / 1024:.2f} KB" if size < 1024 * 1024 else f"{size / (1024 * 1024):.2f} MB"
            
            recent_conversions.append({
                "name": file_name,
                "modified": mtime_str,
                "size": size_str
            })
    
    # Generate HTML
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>File Converter Status</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }}
            .container {{
                max-width: 1000px;
                margin: 0 auto;
                background-color: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            h1, h2, h3 {{ 
                color: #333;
            }}
            .status {{ 
                background-color: #f9f9f9;
                padding: 15px;
                border-radius: 4px;
                margin: 20px 0;
            }}
            .conversion {{ 
                background-color: #e3f2fd;
                padding: 10px;
                border-radius: 4px;
                margin: 10px 0;
            }}
            .success {{ 
                color: #2e7d32;
            }}
            .error {{ 
                color: #c62828;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>File Converter Status</h1>
            
            <div class="status">
                <h2>Configuration</h2>
                <p><strong>Enabled:</strong> {config.getboolean("general", "enabled", fallback=True)}</p>
                <p><strong>Output Folder:</strong> {output_folder}</p>
                <p><strong>Image Conversion:</strong> {config.getboolean("image", "enabled", fallback=True)} → {config.get("image", "convert_to", fallback="jpeg")}</p>
                <p><strong>Document Conversion:</strong> {config.getboolean("document", "enabled", fallback=True)} → {config.get("document", "convert_to", fallback="pdf")}</p>
                <p><strong>Video Conversion:</strong> {config.getboolean("video", "enabled", fallback=False)} → {config.get("video", "convert_to", fallback="mp4")}</p>
                <p><strong>Audio Conversion:</strong> {config.getboolean("audio", "enabled", fallback=False)} → {config.get("audio", "convert_to", fallback="mp3")}</p>
            </div>
            
            <h2>Recent Conversions</h2>
            {''.join([f'''
            <div class="conversion">
                <h3>{conv["name"]}</h3>
                <p><strong>Modified:</strong> {conv["modified"]}</p>
                <p><strong>Size:</strong> {conv["size"]}</p>
            </div>
            ''' for conv in recent_conversions])}
            
            {'' if recent_conversions else '<p>No recent conversions</p>'}
        </div>
    </body>
    </html>
    '''
    
    return html

# Main handler function
def main():
    # Check if file converter is enabled
    if not is_enabled():
        print(json.dumps({}))
        return
    
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    method = inf.get("method", "GET")
    
    # Handle conversion status page
    if path == "/file-converter/status":
        html = generate_conversion_status_page()
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "text/html"
            },
            "body": html
        }
        print(json.dumps(response))
        return
    
    # Handle file uploads
    if method == "POST" and path.endswith("?upload") and inf.get("complete", False):
        # Get file path
        file_path = inf.get("path", "")
        
        if not os.path.exists(file_path):
            print(json.dumps({}))
            return
        
        # Process conversion
        converted_paths = process_conversion(file_path)
        
        if converted_paths:
            print(f"Converted file to: {', '.join(converted_paths)}", file=sys.stderr)
        else:
            print("No conversion performed", file=sys.stderr)
    
    # Return empty response
    print(json.dumps({}))


if __name__ == "__main__":
    main()
