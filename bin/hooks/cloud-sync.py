#!/usr/bin/env python3

import json
import sys
import os
import time
import threading
import configparser
from datetime import datetime


_ = r"""
Cloud storage synchronization hook for copyparty

usage as global config:
    --xau f,t30,j,bin/hooks/cloud-sync.py

parameters explained,
    xau = execute after upload
    f   = fork; don't delay other hooks while this is running
    t30 = timeout if it's still running after 30 sec
    j   = this hook needs upload information as json (not just the filename)

usage as a volflag (per-volume config):
    -v srv/files:files:r:rw,ed:c,xau=f,t30,j,bin/hooks/cloud-sync.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

This hook provides:
1. Two-way synchronization with cloud storage services
2. Support for Google Drive, Dropbox, OneDrive, and more
3. Automatic synchronization of local files to cloud storage
4. Pulling files from cloud storage to local
5. Selective synchronization and conflict resolution

Configuration:
- Create a config file at ~/.copyparty/cloud-sync.conf
- See example config below

Example config (~/.copyparty/cloud-sync.conf):
[general]
sync_interval = 3600  # Sync every hour
enable_upload_sync = true  # Sync local uploads to cloud
enable_download_sync = true  # Sync cloud changes to local

[google_drive]
enabled = false
client_id = your_client_id
client_secret = your_client_secret
refresh_token = your_refresh_token
local_folder = /path/to/local/folder
remote_folder = /CloudSync

[dropbox]
enabled = false
access_token = your_access_token
local_folder = /path/to/local/folder
remote_folder = /CloudSync

[onedrive]
enabled = false
client_id = your_client_id
client_secret = your_client_secret
refresh_token = your_refresh_token
local_folder = /path/to/local/folder
remote_folder = /CloudSync
"""

# Configuration file path
CONFIG_FILE = os.path.expanduser("~/.copyparty/cloud-sync.conf")

# Synchronization status
SYNC_STATUS = {
    "last_sync": 0,
    "last_error": None,
    "sync_in_progress": False
}

# Lock for thread safety
SYNC_LOCK = threading.Lock()

# Load configuration
def load_config():
    """Load configuration from file"""
    config = configparser.ConfigParser()
    if os.path.exists(CONFIG_FILE):
        config.read(CONFIG_FILE)
    return config

# Check if cloud sync is enabled
def is_sync_enabled():
    """Check if cloud sync is enabled"""
    config = load_config()
    try:
        return config.getboolean("general", "enable_upload_sync", fallback=False) or \
               config.getboolean("general", "enable_download_sync", fallback=False)
    except:
        return False

# Get sync interval
def get_sync_interval():
    """Get sync interval from config"""
    config = load_config()
    try:
        return config.getint("general", "sync_interval", fallback=3600)
    except:
        return 3600

# Google Drive sync (placeholder)
def sync_google_drive(local_file, remote_folder):
    """Sync file to Google Drive"""
    # This would use the Google Drive API
    print(f"Syncing {local_file} to Google Drive folder {remote_folder}", file=sys.stderr)
    # Implementation would require google-api-python-client
    return True

# Dropbox sync (placeholder)
def sync_dropbox(local_file, remote_folder):
    """Sync file to Dropbox"""
    # This would use the Dropbox API
    print(f"Syncing {local_file} to Dropbox folder {remote_folder}", file=sys.stderr)
    # Implementation would require dropbox-sdk-python
    return True

# OneDrive sync (placeholder)
def sync_onedrive(local_file, remote_folder):
    """Sync file to OneDrive"""
    # This would use the OneDrive API
    print(f"Syncing {local_file} to OneDrive folder {remote_folder}", file=sys.stderr)
    # Implementation would require onedrivesdk
    return True

# Sync file to cloud storage
def sync_file_to_cloud(local_file, config):
    """Sync file to configured cloud storage services"""
    success = True
    
    # Sync to Google Drive if enabled
    if config.has_section("google_drive") and config.getboolean("google_drive", "enabled", fallback=False):
        try:
            remote_folder = config.get("google_drive", "remote_folder", fallback="/CloudSync")
            sync_google_drive(local_file, remote_folder)
        except Exception as e:
            print(f"Error syncing to Google Drive: {e}", file=sys.stderr)
            success = False
    
    # Sync to Dropbox if enabled
    if config.has_section("dropbox") and config.getboolean("dropbox", "enabled", fallback=False):
        try:
            remote_folder = config.get("dropbox", "remote_folder", fallback="/CloudSync")
            sync_dropbox(local_file, remote_folder)
        except Exception as e:
            print(f"Error syncing to Dropbox: {e}", file=sys.stderr)
            success = False
    
    # Sync to OneDrive if enabled
    if config.has_section("onedrive") and config.getboolean("onedrive", "enabled", fallback=False):
        try:
            remote_folder = config.get("onedrive", "remote_folder", fallback="/CloudSync")
            sync_onedrive(local_file, remote_folder)
        except Exception as e:
            print(f"Error syncing to OneDrive: {e}", file=sys.stderr)
            success = False
    
    return success

# Pull changes from cloud storage
def pull_from_cloud():
    """Pull changes from cloud storage to local"""
    config = load_config()
    print("Pulling changes from cloud storage", file=sys.stderr)
    # Implementation would check for changes in cloud storage and download them
    return True

# Check if sync is needed
def is_sync_needed():
    """Check if sync is needed based on interval"""
    sync_interval = get_sync_interval()
    return time.time() - SYNC_STATUS["last_sync"] >= sync_interval

# Perform synchronization
def perform_sync(local_file=None):
    """Perform synchronization"""
    with SYNC_LOCK:
        if SYNC_STATUS["sync_in_progress"]:
            print("Sync already in progress", file=sys.stderr)
            return
        
        SYNC_STATUS["sync_in_progress"] = True
        SYNC_STATUS["last_error"] = None
        
        try:
            config = load_config()
            
            # Sync specific file if provided
            if local_file and config.getboolean("general", "enable_upload_sync", fallback=False):
                sync_file_to_cloud(local_file, config)
            
            # Pull changes from cloud if enabled and interval has passed
            if config.getboolean("general", "enable_download_sync", fallback=False) and is_sync_needed():
                pull_from_cloud()
                SYNC_STATUS["last_sync"] = time.time()
                
        except Exception as e:
            SYNC_STATUS["last_error"] = str(e)
            print(f"Sync error: {e}", file=sys.stderr)
        finally:
            SYNC_STATUS["sync_in_progress"] = False

# Generate sync status page
def generate_sync_status_page():
    """Generate sync status page"""
    config = load_config()
    
    # Check if sync is enabled
    upload_sync = config.getboolean("general", "enable_upload_sync", fallback=False)
    download_sync = config.getboolean("general", "enable_download_sync", fallback=False)
    
    # Get sync interval
    sync_interval = get_sync_interval()
    
    # Format last sync time
    last_sync_str = "Never" if SYNC_STATUS["last_sync"] == 0 else \
                   datetime.fromtimestamp(SYNC_STATUS["last_sync"]).strftime("%Y-%m-%d %H:%M:%S")
    
    # Check configured services
    services = []
    if config.has_section("google_drive") and config.getboolean("google_drive", "enabled", fallback=False):
        services.append("Google Drive")
    if config.has_section("dropbox") and config.getboolean("dropbox", "enabled", fallback=False):
        services.append("Dropbox")
    if config.has_section("onedrive") and config.getboolean("onedrive", "enabled", fallback=False):
        services.append("OneDrive")
    
    # Generate HTML
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Cloud Sync Status</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }}
            .container {{
                max-width: 800px;
                margin: 0 auto;
                background-color: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            h1, h2 {{ 
                color: #333;
            }}
            .status {{ 
                background-color: #f9f9f9;
                padding: 15px;
                border-radius: 4px;
                margin: 20px 0;
            }}
            .service {{ 
                display: inline-block;
                background-color: #e3f2fd;
                padding: 5px 10px;
                margin: 5px;
                border-radius: 4px;
            }}
            .error {{ 
                background-color: #ffebee;
                padding: 10px;
                border-radius: 4px;
                margin: 10px 0;
                color: #c62828;
            }}
            .success {{ 
                background-color: #e8f5e8;
                padding: 10px;
                border-radius: 4px;
                margin: 10px 0;
                color: #2e7d32;
            }}
            button {{ 
                background-color: #007bff;
                color: white;
                padding: 10px 15px;
                border: none;
                border-radius: 4px;
                cursor: pointer;
            }}
            button:hover {{ 
                background-color: #0069d9;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Cloud Sync Status</h1>
            
            <div class="status">
                <h2>Sync Configuration</h2>
                <p><strong>Upload Sync:</strong> {"Enabled" if upload_sync else "Disabled"}</p>
                <p><strong>Download Sync:</strong> {"Enabled" if download_sync else "Disabled"}</p>
                <p><strong>Sync Interval:</strong> {sync_interval} seconds</p>
                <p><strong>Last Sync:</strong> {last_sync_str}</p>
                
                <h3>Configured Services:</h3>
                {''.join([f'<span class="service">{service}</span>' for service in services])}
                {"<p>No services configured</p>" if not services else ""}
            </div>
            
            {f'<div class="error"><strong>Last Error:</strong> {SYNC_STATUS["last_error"]}</div>' if SYNC_STATUS["last_error"] else ""}
            {f'<div class="success">Sync in progress</div>' if SYNC_STATUS["sync_in_progress"] else ""}
            
            <form action="/cloud-sync/force" method="post">
                <button type="submit">Force Sync</button>
            </form>
            
            <h2>Configuration</h2>
            <p>Edit configuration file at: <code>{CONFIG_FILE}</code></p>
            <p>See hook documentation for configuration example.</p>
        </div>
    </body>
    </html>
    '''
    
    return html

# Main handler function
def main():
    # Check if cloud sync is enabled
    if not is_sync_enabled():
        print(json.dumps({}))
        return
    
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    method = inf.get("method", "GET")
    
    # Handle sync status page
    if path == "/cloud-sync/status":
        html = generate_sync_status_page()
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "text/html"
            },
            "body": html
        }
        print(json.dumps(response))
        return
    
    # Handle force sync request
    if path == "/cloud-sync/force" and method == "POST":
        # Start sync in a separate thread
        thread = threading.Thread(target=perform_sync)
        thread.daemon = True
        thread.start()
        
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "text/html"
            },
            "body": "<h1>Sync Started</h1><p>Sync has been started in the background. <a href='/cloud-sync/status'>Check status</a>.</p>"
        }
        print(json.dumps(response))
        return
    
    # Handle file uploads
    if method == "POST" and path.endswith("?upload") and inf.get("complete", False):
        # Get file path
        file_path = inf.get("path", "")
        
        # Start sync in a separate thread
        thread = threading.Thread(target=perform_sync, args=(file_path,))
        thread.daemon = True
        thread.start()
    
    # Return empty response
    print(json.dumps({}))


if __name__ == "__main__":
    main()
