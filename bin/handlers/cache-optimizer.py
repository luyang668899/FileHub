#!/usr/bin/env python3

import json
import sys
import os
import time
import hashlib
import shutil
from collections import OrderedDict


_ = r"""
Cache optimizer handler for copyparty

usage as global config:
    --handlers cache-optimizer=bin/handlers/cache-optimizer.py

usage as a volflag (per-volume config):
    -v srv/files:files:r:rw,ed:c,handlers=cache-optimizer=bin/handlers/cache-optimizer.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

This handler provides:
1. Smart pre-caching of frequently accessed files
2. Cache priority based on access patterns
3. Cache size limit and automatic cleanup
4. Cache status monitoring

Configuration:
- CACHE_DIR: Directory for cached files
- MAX_CACHE_SIZE: Maximum cache size in bytes
- CACHE_TTL: Cache time-to-live in seconds
- PRECACHE_THRESHOLD: Number of accesses before pre-caching
"""

# Cache configuration
CACHE_DIR = "/tmp/copyparty_cache"
MAX_CACHE_SIZE = 1024 * 1024 * 1024  # 1GB
CACHE_TTL = 86400  # 24 hours
PRECACHE_THRESHOLD = 3  # Number of accesses before pre-caching

# Access history for pre-caching
access_history = OrderedDict()

# Cache metadata
cache_metadata = {}

# Initialize cache directory
def init_cache():
    """Initialize cache directory"""
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)

# Calculate cache key for a file
def get_cache_key(file_path):
    """Calculate cache key for a file"""
    return hashlib.md5(file_path.encode('utf-8')).hexdigest()

# Get cache file path
def get_cache_file(file_path):
    """Get cache file path for a file"""
    cache_key = get_cache_key(file_path)
    return os.path.join(CACHE_DIR, cache_key)

# Check if file is in cache
def is_cached(file_path):
    """Check if file is in cache"""
    cache_file = get_cache_file(file_path)
    return os.path.exists(cache_file)

# Get cache size
def get_cache_size():
    """Get current cache size"""
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(CACHE_DIR):
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            total_size += os.path.getsize(filepath)
    return total_size

# Cleanup cache
def cleanup_cache():
    """Cleanup cache to stay within size limit"""
    current_size = get_cache_size()
    
    if current_size <= MAX_CACHE_SIZE:
        return
    
    # Get cache files with modification times
    cache_files = []
    for dirpath, dirnames, filenames in os.walk(CACHE_DIR):
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            mtime = os.path.getmtime(filepath)
            size = os.path.getsize(filepath)
            cache_files.append((mtime, size, filepath))
    
    # Sort by modification time (oldest first)
    cache_files.sort()
    
    # Delete oldest files until within limit
    while current_size > MAX_CACHE_SIZE and cache_files:
        mtime, size, filepath = cache_files.pop(0)
        try:
            os.unlink(filepath)
            current_size -= size
            # Remove from metadata
            for key, value in cache_metadata.items():
                if value == filepath:
                    del cache_metadata[key]
                    break
        except Exception as e:
            print(f"Error deleting cache file {filepath}: {e}", file=sys.stderr)

# Update access history
def update_access_history(file_path):
    """Update access history for pre-caching"""
    if file_path in access_history:
        # Move to end (most recently accessed)
        del access_history[file_path]
    
    # Add to end
    access_history[file_path] = access_history.get(file_path, 0) + 1
    
    # Limit history size
    if len(access_history) > 1000:
        # Remove oldest
        access_history.popitem(last=False)

# Check if file should be pre-cached
def should_precache(file_path):
    """Check if file should be pre-cached"""
    return access_history.get(file_path, 0) >= PRECACHE_THRESHOLD

# Pre-cache file
def precache_file(file_path):
    """Pre-cache a file"""
    if not os.path.exists(file_path):
        return
    
    cache_file = get_cache_file(file_path)
    if not os.path.exists(cache_file):
        try:
            shutil.copy2(file_path, cache_file)
            cache_metadata[file_path] = cache_file
            print(f"Pre-cached file: {file_path}", file=sys.stderr)
        except Exception as e:
            print(f"Error pre-caching file {file_path}: {e}", file=sys.stderr)

# Serve file from cache
def serve_from_cache(file_path):
    """Serve file from cache"""
    cache_file = get_cache_file(file_path)
    if os.path.exists(cache_file):
        # Check TTL
        mtime = os.path.getmtime(cache_file)
        if time.time() - mtime < CACHE_TTL:
            # Serve from cache
            with open(cache_file, 'rb') as f:
                content = f.read()
            return content
    return None

# Generate cache status page
def generate_cache_status_page():
    """Generate cache status page"""
    current_size = get_cache_size()
    cache_files = []
    
    for dirpath, dirnames, filenames in os.walk(CACHE_DIR):
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            mtime = os.path.getmtime(filepath)
            size = os.path.getsize(filepath)
            # Find original file path
            original_path = None
            for path, cache_path in cache_metadata.items():
                if cache_path == filepath:
                    original_path = path
                    break
            cache_files.append({
                'cache_file': filepath,
                'original_path': original_path,
                'size': size,
                'mtime': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(mtime))
            })
    
    # Generate HTML
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Cache Status</title>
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
            h1, h2 {{ 
                color: #333;
            }}
            .stats {{ 
                background-color: #f9f9f9;
                padding: 15px;
                border-radius: 4px;
                margin: 20px 0;
            }}
            table {{ 
                width: 100%;
                border-collapse: collapse;
                margin-top: 20px;
            }}
            th, td {{ 
                padding: 8px;
                text-align: left;
                border-bottom: 1px solid #ddd;
            }}
            th {{ 
                background-color: #f2f2f2;
            }}
            .size {{ 
                text-align: right;
            }}
            .purge-btn {{ 
                background-color: #dc3545;
                color: white;
                padding: 5px 10px;
                border: none;
                border-radius: 4px;
                cursor: pointer;
            }}
            .purge-btn:hover {{ 
                background-color: #c82333;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Cache Status</h1>
            
            <div class="stats">
                <h2>Cache Statistics</h2>
                <p>Current cache size: {current_size / (1024 * 1024):.2f} MB</p>
                <p>Maximum cache size: {MAX_CACHE_SIZE / (1024 * 1024):.2f} MB</p>
                <p>Cache directory: {CACHE_DIR}</p>
                <p>Number of cached files: {len(cache_files)}</p>
                <form action="/cache/purge" method="post">
                    <button type="submit" class="purge-btn">Purge Cache</button>
                </form>
            </div>
            
            <h2>Cached Files</h2>
            <table>
                <tr>
                    <th>Original Path</th>
                    <th>Cache File</th>
                    <th class="size">Size (KB)</th>
                    <th>Modified</th>
                </tr>
                {''.join([f'<tr><td>{file["original_path"] or "Unknown"}</td><td>{file["cache_file"]}</td><td class="size">{file["size"] / 1024:.2f}</td><td>{file["mtime"]}</td></tr>' for file in cache_files])}
            </table>
        </div>
    </body>
    </html>
    '''
    
    return html

# Main handler function
def main():
    # Initialize cache
    init_cache()
    
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    method = inf.get("method", "GET")
    
    # Handle cache status request
    if path == "/cache/status":
        status_page = generate_cache_status_page()
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "text/html"
            },
            "body": status_page
        }
        print(json.dumps(response))
        return
    
    # Handle cache purge request
    if path == "/cache/purge" and method == "POST":
        # Purge cache
        try:
            for root, dirs, files in os.walk(CACHE_DIR):
                for file in files:
                    os.unlink(os.path.join(root, file))
            # Clear metadata
            cache_metadata.clear()
            access_history.clear()
            response = {
                "status": 200,
                "headers": {
                    "Content-Type": "text/html"
                },
                "body": "<h1>Cache Purged</h1><p>All cached files have been deleted.</p>"
            }
        except Exception as e:
            response = {
                "status": 500,
                "headers": {
                    "Content-Type": "text/html"
                },
                "body": f"<h1>Error</h1><p>Failed to purge cache: {e}</p>"
            }
        print(json.dumps(response))
        return
    
    # Handle file requests
    if method == "GET" and not path.startswith("/cache/"):
        # Get file path from request
        file_path = inf.get("path", "")
        
        # Update access history
        update_access_history(file_path)
        
        # Check if file should be pre-cached
        if should_precache(file_path):
            precache_file(file_path)
        
        # Try to serve from cache
        cached_content = serve_from_cache(file_path)
        if cached_content:
            # Serve from cache
            response = {
                "status": 200,
                "headers": {
                    "Content-Type": "application/octet-stream",
                    "X-Cache": "HIT"
                },
                "body": cached_content.decode('latin1')  # Binary data as latin1
            }
            print(json.dumps(response))
            return
        
        # Cleanup cache if needed
        cleanup_cache()
    
    # Return empty response for other requests
    print(json.dumps({}))


if __name__ == "__main__":
    main()
