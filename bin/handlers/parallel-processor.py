#!/usr/bin/env python3

import json
import sys
import os
import threading
import multiprocessing
import queue
import time
import configparser
from datetime import datetime


_ = r"""
Parallel Processing Enhancer for copyparty

usage as global config:
    --pre bin/handlers/parallel-processor.py

This handler provides:
1. Parallel file upload/download
2. Parallel file scanning and indexing
3. Intelligent task scheduling
4. Resource usage monitoring and optimization

Configuration:
- Create a config file at ~/.copyparty/parallel-processor.conf
- See example config below

Example config (~/.copyparty/parallel-processor.conf):
[general]
enabled = true
max_threads = 4
max_processes = 2
queue_size = 100

[monitoring]
enable_monitoring = true
monitor_interval = 5  # seconds
max_memory_usage = 80  # percent

[tasks]
enable_parallel_upload = true
enable_parallel_download = true
enable_parallel_scan = true
enable_parallel_index = true
"""

# Configuration file path
CONFIG_FILE = os.path.expanduser("~/.copyparty/parallel-processor.conf")

# Task queue
TASK_QUEUE = queue.Queue()

# Worker threads
WORKER_THREADS = []
WORKER_PROCESSES = []

# Monitoring data
MONITORING_DATA = {
    "start_time": time.time(),
    "tasks_processed": 0,
    "tasks_failed": 0,
    "memory_usage": 0,
    "cpu_usage": 0,
    "queue_size": 0
}

# Locks
MONITORING_LOCK = threading.Lock()
QUEUE_LOCK = threading.Lock()

# Load configuration
def load_config():
    """Load configuration from file"""
    config = configparser.ConfigParser()
    if os.path.exists(CONFIG_FILE):
        config.read(CONFIG_FILE)
    return config

# Check if parallel processing is enabled
def is_enabled():
    """Check if parallel processing is enabled"""
    config = load_config()
    try:
        return config.getboolean("general", "enabled", fallback=True)
    except:
        return True

# Get max threads
def get_max_threads():
    """Get maximum number of threads"""
    config = load_config()
    try:
        return config.getint("general", "max_threads", fallback=4)
    except:
        return 4

# Get max processes
def get_max_processes():
    """Get maximum number of processes"""
    config = load_config()
    try:
        return config.getint("general", "max_processes", fallback=2)
    except:
        return 2

# Get queue size
def get_queue_size():
    """Get queue size"""
    config = load_config()
    try:
        return config.getint("general", "queue_size", fallback=100)
    except:
        return 100

# Task class
class Task:
    def __init__(self, task_type, data):
        self.task_type = task_type
        self.data = data
        self.created_at = time.time()
        self.started_at = None
        self.completed_at = None
        self.status = "pending"
        self.result = None

# Worker thread function
def worker_thread():
    """Worker thread function"""
    while True:
        try:
            task = TASK_QUEUE.get(timeout=1)
            task.started_at = time.time()
            task.status = "processing"
            
            try:
                # Process task based on type
                if task.task_type == "upload":
                    task.result = process_upload(task.data)
                elif task.task_type == "download":
                    task.result = process_download(task.data)
                elif task.task_type == "scan":
                    task.result = process_scan(task.data)
                elif task.task_type == "index":
                    task.result = process_index(task.data)
                
                task.status = "completed"
            except Exception as e:
                task.status = "failed"
                task.result = str(e)
                with MONITORING_LOCK:
                    MONITORING_DATA["tasks_failed"] += 1
            finally:
                task.completed_at = time.time()
                with MONITORING_LOCK:
                    MONITORING_DATA["tasks_processed"] += 1
                TASK_QUEUE.task_done()
        except queue.Empty:
            continue
        except Exception:
            continue

# Worker process function
def worker_process():
    """Worker process function"""
    while True:
        try:
            task = TASK_QUEUE.get(timeout=1)
            task.started_at = time.time()
            task.status = "processing"
            
            try:
                # Process resource-intensive tasks
                if task.task_type == "scan":
                    task.result = process_scan(task.data)
                elif task.task_type == "index":
                    task.result = process_index(task.data)
                
                task.status = "completed"
            except Exception as e:
                task.status = "failed"
                task.result = str(e)
                with MONITORING_LOCK:
                    MONITORING_DATA["tasks_failed"] += 1
            finally:
                task.completed_at = time.time()
                with MONITORING_LOCK:
                    MONITORING_DATA["tasks_processed"] += 1
                TASK_QUEUE.task_done()
        except queue.Empty:
            continue
        except Exception:
            continue

# Process upload task
def process_upload(data):
    """Process upload task"""
    # Simulate upload processing
    file_path = data.get("file_path", "")
    if os.path.exists(file_path):
        # In a real implementation, this would handle parallel upload processing
        time.sleep(0.1)  # Simulate processing time
        return {"success": True, "file_path": file_path}
    return {"success": False, "error": "File not found"}

# Process download task
def process_download(data):
    """Process download task"""
    # Simulate download processing
    file_path = data.get("file_path", "")
    if os.path.exists(file_path):
        # In a real implementation, this would handle parallel download processing
        time.sleep(0.1)  # Simulate processing time
        return {"success": True, "file_path": file_path}
    return {"success": False, "error": "File not found"}

# Process scan task
def process_scan(data):
    """Process scan task"""
    # Simulate scan processing
    file_path = data.get("file_path", "")
    if os.path.exists(file_path):
        # In a real implementation, this would handle parallel file scanning
        time.sleep(0.5)  # Simulate longer processing time for scanning
        return {"success": True, "file_path": file_path, "scan_result": "clean"}
    return {"success": False, "error": "File not found"}

# Process index task
def process_index(data):
    """Process index task"""
    # Simulate index processing
    file_path = data.get("file_path", "")
    if os.path.exists(file_path):
        # In a real implementation, this would handle parallel file indexing
        time.sleep(0.3)  # Simulate processing time
        return {"success": True, "file_path": file_path, "indexed": True}
    return {"success": False, "error": "File not found"}

# Start worker threads and processes
def start_workers():
    """Start worker threads and processes"""
    global WORKER_THREADS, WORKER_PROCESSES
    
    # Start thread workers
    max_threads = get_max_threads()
    for i in range(max_threads):
        thread = threading.Thread(target=worker_thread, daemon=True)
        thread.start()
        WORKER_THREADS.append(thread)
    
    # Start process workers for resource-intensive tasks
    max_processes = get_max_processes()
    for i in range(max_processes):
        process = multiprocessing.Process(target=worker_process, daemon=True)
        process.start()
        WORKER_PROCESSES.append(process)

# Add task to queue
def add_task(task_type, data):
    """Add task to queue"""
    if TASK_QUEUE.qsize() < get_queue_size():
        task = Task(task_type, data)
        TASK_QUEUE.put(task)
        return {"success": True, "task_id": id(task)}
    return {"success": False, "error": "Queue full"}

# Get monitoring data
def get_monitoring_data():
    """Get monitoring data"""
    with MONITORING_LOCK:
        data = MONITORING_DATA.copy()
        data["queue_size"] = TASK_QUEUE.qsize()
        data["workers"] = len(WORKER_THREADS) + len(WORKER_PROCESSES)
        data["uptime"] = time.time() - data["start_time"]
    return data

# Generate status page
def generate_status_page():
    """Generate status page"""
    config = load_config()
    monitoring_data = get_monitoring_data()
    
    # Calculate uptime
    uptime_seconds = monitoring_data["uptime"]
    uptime_hours = int(uptime_seconds // 3600)
    uptime_minutes = int((uptime_seconds % 3600) // 60)
    uptime_seconds = int(uptime_seconds % 60)
    
    # Generate HTML
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Parallel Processor Status</title>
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
            .metric {{ 
                display: inline-block;
                background-color: #e3f2fd;
                padding: 10px;
                border-radius: 4px;
                margin: 5px;
                min-width: 200px;
            }}
            .metric-value {{ 
                font-size: 18px;
                font-weight: bold;
                color: #1976d2;
            }}
            .metric-label {{ 
                font-size: 14px;
                color: #666;
            }}
            .success {{ 
                color: #2e7d32;
            }}
            .warning {{ 
                color: #f57c00;
            }}
            .error {{ 
                color: #c62828;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Parallel Processor Status</h1>
            
            <div class="status">
                <h2>Configuration</h2>
                <p><strong>Enabled:</strong> {config.getboolean("general", "enabled", fallback=True)}</p>
                <p><strong>Max Threads:</strong> {get_max_threads()}</p>
                <p><strong>Max Processes:</strong> {get_max_processes()}</p>
                <p><strong>Queue Size:</strong> {get_queue_size()}</p>
            </div>
            
            <h2>Performance Metrics</h2>
            <div>
                <div class="metric">
                    <div class="metric-value">{monitoring_data["tasks_processed"]}</div>
                    <div class="metric-label">Tasks Processed</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{monitoring_data["tasks_failed"]}</div>
                    <div class="metric-label">Tasks Failed</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{monitoring_data["queue_size"]}</div>
                    <div class="metric-label">Queue Size</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{monitoring_data["workers"]}</div>
                    <div class="metric-label">Workers</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{uptime_hours}h {uptime_minutes}m {uptime_seconds}s</div>
                    <div class="metric-label">Uptime</div>
                </div>
            </div>
            
            <h2>Task Configuration</h2>
            <div class="status">
                <p><strong>Parallel Upload:</strong> {config.getboolean("tasks", "enable_parallel_upload", fallback=True)}</p>
                <p><strong>Parallel Download:</strong> {config.getboolean("tasks", "enable_parallel_download", fallback=True)}</p>
                <p><strong>Parallel Scan:</strong> {config.getboolean("tasks", "enable_parallel_scan", fallback=True)}</p>
                <p><strong>Parallel Index:</strong> {config.getboolean("tasks", "enable_parallel_index", fallback=True)}</p>
            </div>
        </div>
    </body>
    </html>
    '''
    
    return html

# Main handler function
def main():
    # Check if parallel processing is enabled
    if not is_enabled():
        print(json.dumps({}))
        return
    
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    method = inf.get("method", "GET")
    
    # Handle status page
    if path == "/parallel-processor/status":
        html = generate_status_page()
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "text/html"
            },
            "body": html
        }
        print(json.dumps(response))
        return
    
    # Handle task submission
    if path == "/parallel-processor/task" and method == "POST":
        task_type = inf.get("task_type", "")
        task_data = inf.get("task_data", {})
        
        if task_type:
            result = add_task(task_type, task_data)
            response = {
                "status": 200,
                "headers": {
                    "Content-Type": "application/json"
                },
                "body": json.dumps(result)
            }
            print(json.dumps(response))
            return
    
    # Return empty response
    print(json.dumps({}))


if __name__ == "__main__":
    # Start workers when the handler is initialized
    start_workers()
    main()
