#!/usr/bin/env python3

import json
import sys
import os
import threading
import schedule
import time
import configparser
from datetime import datetime


_ = r"""
Workflow Engine for copyparty

usage as global config:
    --pre bin/handlers/workflow-engine.py

This handler provides:
1. Automatic processing after file upload (e.g., compression, conversion)
2. Scheduled tasks (e.g., backup, cleanup)
3. Conditional triggers
4. Workflow visualization and configuration

Configuration:
- Create a config file at ~/.copyparty/workflow-engine.conf
- See example config below

Example config (~/.copyparty/workflow-engine.conf):
[general]
enabled = true

[workflows]
enable_upload_workflows = true
enable_scheduled_workflows = true

[upload]
compress_images = true
convert_documents = true
scan_viruses = true

[scheduled]
backup_interval = daily  # daily, weekly, monthly
cleanup_interval = weekly  # daily, weekly, monthly

[backup]
target_folder = ~/.copyparty/backups

[cleanup]
max_file_age = 30  # days
max_folder_size = 10737418240  # 10GB
"""

# Configuration file path
CONFIG_FILE = os.path.expanduser("~/.copyparty/workflow-engine.conf")

# Workflow status
WORKFLOW_STATUS = {
    "last_run": 0,
    "last_error": None,
    "running": False
}

# Lock for thread safety
WORKFLOW_LOCK = threading.Lock()

# Load configuration
def load_config():
    """Load configuration from file"""
    config = configparser.ConfigParser()
    if os.path.exists(CONFIG_FILE):
        config.read(CONFIG_FILE)
    return config

# Check if workflow engine is enabled
def is_enabled():
    """Check if workflow engine is enabled"""
    config = load_config()
    try:
        return config.getboolean("general", "enabled", fallback=True)
    except:
        return True

# Check if upload workflows are enabled
def is_upload_workflow_enabled():
    """Check if upload workflows are enabled"""
    config = load_config()
    try:
        return config.getboolean("workflows", "enable_upload_workflows", fallback=True)
    except:
        return True

# Check if scheduled workflows are enabled
def is_scheduled_workflow_enabled():
    """Check if scheduled workflows are enabled"""
    config = load_config()
    try:
        return config.getboolean("workflows", "enable_scheduled_workflows", fallback=True)
    except:
        return True

# Process upload workflow
def process_upload_workflow(file_path):
    """Process upload workflow"""
    config = load_config()
    
    # Compress images
    if config.getboolean("upload", "compress_images", fallback=True):
        compress_image(file_path)
    
    # Convert documents
    if config.getboolean("upload", "convert_documents", fallback=True):
        convert_document(file_path)
    
    # Scan for viruses
    if config.getboolean("upload", "scan_viruses", fallback=True):
        scan_virus(file_path)

# Compress image
def compress_image(file_path):
    """Compress image file"""
    # In a real implementation, this would use tools like ImageMagick to compress images
    print(f"Compressing image: {file_path}", file=sys.stderr)

# Convert document
def convert_document(file_path):
    """Convert document file"""
    # In a real implementation, this would use tools like LibreOffice to convert documents
    print(f"Converting document: {file_path}", file=sys.stderr)

# Scan for viruses
def scan_virus(file_path):
    """Scan file for viruses"""
    # In a real implementation, this would use tools like ClamAV to scan for viruses
    print(f"Scanning for viruses: {file_path}", file=sys.stderr)

# Run backup workflow
def run_backup_workflow():
    """Run backup workflow"""
    config = load_config()
    target_folder = config.get("backup", "target_folder", fallback="~/.copyparty/backups")
    target_folder = os.path.expanduser(target_folder)
    
    os.makedirs(target_folder, exist_ok=True)
    print(f"Running backup to: {target_folder}", file=sys.stderr)
    # In a real implementation, this would perform actual backup operations

# Run cleanup workflow
def run_cleanup_workflow():
    """Run cleanup workflow"""
    config = load_config()
    max_file_age = config.getint("cleanup", "max_file_age", fallback=30)
    max_folder_size = config.getint("cleanup", "max_folder_size", fallback=10737418240)  # 10GB
    
    print(f"Running cleanup: max age {max_file_age} days, max size {max_folder_size} bytes", file=sys.stderr)
    # In a real implementation, this would perform actual cleanup operations

# Schedule workflows
def schedule_workflows():
    """Schedule workflows"""
    config = load_config()
    
    # Schedule backup
    backup_interval = config.get("scheduled", "backup_interval", fallback="daily")
    if backup_interval == "daily":
        schedule.every().day.at("00:00").do(run_backup_workflow)
    elif backup_interval == "weekly":
        schedule.every().week.at("00:00").do(run_backup_workflow)
    elif backup_interval == "monthly":
        schedule.every().month.at("00:00").do(run_backup_workflow)
    
    # Schedule cleanup
    cleanup_interval = config.get("scheduled", "cleanup_interval", fallback="weekly")
    if cleanup_interval == "daily":
        schedule.every().day.at("01:00").do(run_cleanup_workflow)
    elif cleanup_interval == "weekly":
        schedule.every().week.at("01:00").do(run_cleanup_workflow)
    elif cleanup_interval == "monthly":
        schedule.every().month.at("01:00").do(run_cleanup_workflow)

# Run scheduled tasks
def run_scheduled_tasks():
    """Run scheduled tasks"""
    while True:
        schedule.run_pending()
        time.sleep(60)

# Generate workflow status page
def generate_workflow_status_page():
    """Generate workflow status page"""
    config = load_config()
    
    # Get scheduled jobs
    scheduled_jobs = []
    for job in schedule.jobs:
        scheduled_jobs.append({
            "name": job.job_func.__name__,
            "next_run": job.next_run.strftime("%Y-%m-%d %H:%M:%S") if job.next_run else "N/A"
        })
    
    # Generate HTML
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Workflow Engine Status</title>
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
            .job {{ 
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
            <h1>Workflow Engine Status</h1>
            
            <div class="status">
                <h2>Configuration</h2>
                <p><strong>Enabled:</strong> {config.getboolean("general", "enabled", fallback=True)}</p>
                <p><strong>Upload Workflows:</strong> {config.getboolean("workflows", "enable_upload_workflows", fallback=True)}</p>
                <p><strong>Scheduled Workflows:</strong> {config.getboolean("workflows", "enable_scheduled_workflows", fallback=True)}</p>
            </div>
            
            <h2>Upload Workflows</h2>
            <div class="status">
                <p><strong>Compress Images:</strong> {config.getboolean("upload", "compress_images", fallback=True)}</p>
                <p><strong>Convert Documents:</strong> {config.getboolean("upload", "convert_documents", fallback=True)}</p>
                <p><strong>Scan Viruses:</strong> {config.getboolean("upload", "scan_viruses", fallback=True)}</p>
            </div>
            
            <h2>Scheduled Workflows</h2>
            <div class="status">
                <p><strong>Backup Interval:</strong> {config.get("scheduled", "backup_interval", fallback="daily")}</p>
                <p><strong>Cleanup Interval:</strong> {config.get("scheduled", "cleanup_interval", fallback="weekly")}</p>
            </div>
            
            <h2>Scheduled Jobs</h2>
            {''.join([f'''
            <div class="job">
                <h3>{job["name"]}</h3>
                <p><strong>Next Run:</strong> {job["next_run"]}</p>
            </div>
            ''' for job in scheduled_jobs])}
            
            {'' if scheduled_jobs else '<p>No scheduled jobs</p>'}
        </div>
    </body>
    </html>
    '''
    
    return html

# Main handler function
def main():
    # Check if workflow engine is enabled
    if not is_enabled():
        print(json.dumps({}))
        return
    
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    method = inf.get("method", "GET")
    
    # Handle workflow status page
    if path == "/workflow-engine/status":
        html = generate_workflow_status_page()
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
        
        # Process upload workflow
        if is_upload_workflow_enabled():
            process_upload_workflow(file_path)
    
    # Return empty response
    print(json.dumps({}))


if __name__ == "__main__":
    # Schedule workflows
    if is_scheduled_workflow_enabled():
        schedule_workflows()
        # Start scheduled tasks thread
        thread = threading.Thread(target=run_scheduled_tasks, daemon=True)
        thread.start()
    
    main()
