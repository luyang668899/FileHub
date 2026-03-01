#!/usr/bin/env python3

import json
import os
import sys
from datetime import datetime


_ = r"""
automatically classify uploaded files based on type, size, and date

usage as global config:
    --xbu j,c1,bin/hooks/auto-classify.py

parameters explained,
    xbu = execute before upload
    j   = this hook needs upload information as json (not just the filename)
    c1  = this hook returns json on stdout, so tell copyparty to read that

usage as a volflag (per-volume config):
    -v srv/inc:inc:r:rw,ed:c,xbu=j,c1,bin/hooks/auto-classify.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

    (share filesystem-path srv/inc as volume /inc,
     readable by everyone, read-write for user 'ed',
     running this plugin on all uploads with the params explained above)

usage as a volflag in a copyparty config file:
    [/inc]
      srv/inc
      accs:
        r: *
        rw: ed
      flags:
        xbu: j,c1,bin/hooks/auto-classify.py

note: this works best as an xbu hook (before-upload) since that's safer / less buggy,
      and only xbu works with up2k (dragdrop into browser)
"""


# Define file categories
FILE_CATEGORIES = {
    "images": ["avif", "bmp", "gif", "heic", "heif", "jpeg", "jpg", "jxl", "png", "psd", "qoi", "tga", "tif", "tiff", "webp"],
    "videos": ["3gp", "asf", "avi", "flv", "mkv", "mov", "mp4", "mpeg", "mpeg2", "mpegts", "mpg", "mpg2", "nut", "ogm", "ogv", "rm", "ts", "vob", "webm", "wmv"],
    "audio": ["aac", "aif", "aiff", "alac", "amr", "ape", "dfpwm", "flac", "m4a", "mp3", "ogg", "opus", "ra", "tak", "tta", "wav", "wma", "wv"],
    "documents": ["doc", "docx", "pdf", "ppt", "pptx", "xls", "xlsx", "txt", "md", "rtf", "odt", "ods", "odp"],
    "archives": ["zip", "rar", "7z", "tar", "gz", "bz2", "xz"],
    "code": ["py", "js", "html", "css", "java", "c", "cpp", "h", "hpp", "cs", "go", "rb", "php", "swift", "kotlin"],
    "executables": ["exe", "dll", "so", "dylib", "bin", "sh", "bat", "cmd"],
    "other": []
}

# Size thresholds (in bytes)
SIZE_THRESHOLDS = {
    "small": 1024 * 1024,  # 1MB
    "medium": 1024 * 1024 * 10,  # 10MB
    "large": 1024 * 1024 * 100,  # 100MB
    "huge": 1024 * 1024 * 1000  # 1GB
}

def get_file_category(ext):
    """Determine file category based on extension"""
    ext = ext.lower()
    for category, extensions in FILE_CATEGORIES.items():
        if ext in extensions:
            return category
    return "other"

def get_size_category(size):
    """Determine size category based on file size"""
    if size < SIZE_THRESHOLDS["small"]:
        return "small"
    elif size < SIZE_THRESHOLDS["medium"]:
        return "medium"
    elif size < SIZE_THRESHOLDS["large"]:
        return "large"
    elif size < SIZE_THRESHOLDS["huge"]:
        return "huge"
    else:
        return "massive"

def get_date_category():
    """Get current date category (year/month)"""
    now = datetime.now()
    return f"{now.year}/{now.month:02d}"

def main():
    # Read upload information from copyparty
    inf = json.loads(sys.argv[1])
    vdir, fn = os.path.split(inf["vp"])
    size = inf.get("sz", 0)
    
    # Extract file extension
    try:
        fn_without_ext, ext = fn.rsplit(".", 1)
    except:
        # No file extension
        ext = ""
    
    # Determine categories
    file_category = get_file_category(ext)
    size_category = get_size_category(size)
    date_category = get_date_category()
    
    # Build the target path
    # Format: /{file_category}/{date_category}/{size_category}
    target_path = f"/{file_category}/{date_category}/{size_category}"
    
    # Create the effect
    effect = {"vp": target_path}
    
    # Print the effect for copyparty to process
    print(json.dumps({"reloc": effect}))


if __name__ == "__main__":
    main()
