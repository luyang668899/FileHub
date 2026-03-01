#!/usr/bin/env python3

import json
import sys
import os
import subprocess
import configparser
from datetime import datetime


_ = r"""
Video Metadata Parser for copyparty

usage:
    --mp bin/mtag/video-parser.py

This plugin provides:
1. Parsing video encoding, resolution, duration, etc.
2. Extracting subtitle and audio track information
3. Generating video thumbnails
4. Supporting video metadata search

Configuration:
- Create a config file at ~/.copyparty/video-parser.conf
- See example config below

Example config (~/.copyparty/video-parser.conf):
[general]
enabled = true
thumbnail_folder = ~/.copyparty/thumbnails
thumbnail_size = 320x240

[extraction]
extract_encoding = true
extract_resolution = true
extract_duration = true
extract_subtitles = true
extract_audio = true
generate_thumbnails = true

[ffmpeg]
ffmpeg_path = ffmpeg
ffprobe_path = ffprobe
"""

# Configuration file path
CONFIG_FILE = os.path.expanduser("~/.copyparty/video-parser.conf")

# Supported video extensions
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v"}

# Load configuration
def load_config():
    """Load configuration from file"""
    config = configparser.ConfigParser()
    if os.path.exists(CONFIG_FILE):
        config.read(CONFIG_FILE)
    return config

# Check if video parser is enabled
def is_enabled():
    """Check if video parser is enabled"""
    config = load_config()
    try:
        return config.getboolean("general", "enabled", fallback=True)
    except:
        return True

# Get thumbnail folder
def get_thumbnail_folder():
    """Get thumbnail folder from config"""
    config = load_config()
    try:
        return os.path.expanduser(config.get("general", "thumbnail_folder", fallback="~/.copyparty/thumbnails"))
    except:
        return os.path.expanduser("~/.copyparty/thumbnails")

# Get thumbnail size
def get_thumbnail_size():
    """Get thumbnail size from config"""
    config = load_config()
    try:
        return config.get("general", "thumbnail_size", fallback="320x240")
    except:
        return "320x240"

# Get ffmpeg path
def get_ffmpeg_path():
    """Get ffmpeg path from config"""
    config = load_config()
    try:
        return config.get("ffmpeg", "ffmpeg_path", fallback="ffmpeg")
    except:
        return "ffmpeg"

# Get ffprobe path
def get_ffprobe_path():
    """Get ffprobe path from config"""
    config = load_config()
    try:
        return config.get("ffmpeg", "ffprobe_path", fallback="ffprobe")
    except:
        return "ffprobe"

# Ensure thumbnail folder exists
def ensure_thumbnail_folder():
    """Ensure thumbnail folder exists"""
    thumbnail_folder = get_thumbnail_folder()
    os.makedirs(thumbnail_folder, exist_ok=True)

# Check if file is a video
def is_video_file(file_path):
    """Check if file is a video"""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in VIDEO_EXTENSIONS

# Extract video metadata using ffprobe
def extract_metadata(file_path):
    """Extract video metadata using ffprobe"""
    metadata = {}
    ffprobe_path = get_ffprobe_path()
    
    try:
        # Run ffprobe to get metadata
        result = subprocess.run(
            [ffprobe_path, "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", file_path],
            capture_output=True, text=True, timeout=30
        )
        
        if result.returncode == 0:
            data = json.loads(result.stdout)
            
            # Extract format information
            if "format" in data:
                format_data = data["format"]
                metadata["format"] = format_data.get("format_name", "")
                metadata["duration"] = format_data.get("duration", "")
                metadata["size"] = format_data.get("size", "")
                metadata["bit_rate"] = format_data.get("bit_rate", "")
            
            # Extract streams information
            streams = []
            video_streams = []
            audio_streams = []
            subtitle_streams = []
            
            if "streams" in data:
                for stream in data["streams"]:
                    stream_info = {}
                    
                    if stream.get("codec_type") == "video":
                        stream_info["type"] = "video"
                        stream_info["codec"] = stream.get("codec_name", "")
                        stream_info["resolution"] = f"{stream.get('width', '')}x{stream.get('height', '')}"
                        stream_info["frame_rate"] = stream.get("r_frame_rate", "")
                        stream_info["bit_rate"] = stream.get("bit_rate", "")
                        video_streams.append(stream_info)
                    
                    elif stream.get("codec_type") == "audio":
                        stream_info["type"] = "audio"
                        stream_info["codec"] = stream.get("codec_name", "")
                        stream_info["channels"] = stream.get("channels", "")
                        stream_info["sample_rate"] = stream.get("sample_rate", "")
                        stream_info["bit_rate"] = stream.get("bit_rate", "")
                        audio_streams.append(stream_info)
                    
                    elif stream.get("codec_type") == "subtitle":
                        stream_info["type"] = "subtitle"
                        stream_info["codec"] = stream.get("codec_name", "")
                        stream_info["language"] = stream.get("tags", {}).get("language", "")
                        subtitle_streams.append(stream_info)
                    
                    streams.append(stream_info)
            
            metadata["streams"] = streams
            metadata["video_streams"] = video_streams
            metadata["audio_streams"] = audio_streams
            metadata["subtitle_streams"] = subtitle_streams
            
    except Exception as e:
        print(f"Error extracting metadata: {e}", file=sys.stderr)
    
    return metadata

# Generate video thumbnail
def generate_thumbnail(file_path):
    """Generate video thumbnail"""
    thumbnail_path = None
    ffmpeg_path = get_ffmpeg_path()
    thumbnail_folder = get_thumbnail_folder()
    thumbnail_size = get_thumbnail_size()
    
    try:
        # Ensure thumbnail folder exists
        ensure_thumbnail_folder()
        
        # Generate thumbnail filename
        file_name = os.path.basename(file_path)
        thumbnail_name = f"{os.path.splitext(file_name)[0]}_thumb.jpg"
        thumbnail_path = os.path.join(thumbnail_folder, thumbnail_name)
        
        # Run ffmpeg to generate thumbnail
        result = subprocess.run(
            [ffmpeg_path, "-i", file_path, "-ss", "00:00:01", "-vframes", "1", 
             "-s", thumbnail_size, "-y", thumbnail_path],
            capture_output=True, text=True, timeout=30
        )
        
        if result.returncode != 0:
            print(f"Error generating thumbnail: {result.stderr}", file=sys.stderr)
            thumbnail_path = None
    except Exception as e:
        print(f"Error generating thumbnail: {e}", file=sys.stderr)
    
    return thumbnail_path

# Process video file
def process_video(file_path):
    """Process video file and extract metadata"""
    metadata = {}
    
    # Extract metadata
    config = load_config()
    
    if config.getboolean("extraction", "extract_encoding", fallback=True) or \
       config.getboolean("extraction", "extract_resolution", fallback=True) or \
       config.getboolean("extraction", "extract_duration", fallback=True) or \
       config.getboolean("extraction", "extract_subtitles", fallback=True) or \
       config.getboolean("extraction", "extract_audio", fallback=True):
        metadata = extract_metadata(file_path)
    
    # Generate thumbnail
    if config.getboolean("extraction", "generate_thumbnails", fallback=True):
        thumbnail_path = generate_thumbnail(file_path)
        if thumbnail_path:
            metadata["thumbnail"] = thumbnail_path
    
    return metadata

# Main function
def main():
    # Check if video parser is enabled
    if not is_enabled():
        print(json.dumps({}))
        return
    
    # Read input
    if len(sys.argv) < 2:
        print(json.dumps({}))
        return
    
    try:
        inf = json.loads(sys.argv[1])
        paths = inf.get("paths", [])
        
        results = {}
        
        for path in paths:
            if is_video_file(path):
                metadata = process_video(path)
                if metadata:
                    results[path] = metadata
        
        print(json.dumps(results))
    except Exception as e:
        print(f"Error processing videos: {e}", file=sys.stderr)
        print(json.dumps({}))


if __name__ == "__main__":
    main()
