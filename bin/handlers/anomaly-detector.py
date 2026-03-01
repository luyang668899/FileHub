#!/usr/bin/env python3

import json
import sys
import os
import threading
import time
import configparser
from datetime import datetime


_ = r"""
Anomaly Detector for copyparty

usage as global config:
    --pre bin/handlers/anomaly-detector.py

This handler provides:
1. IP and user-based behavior analysis
2. Anomaly access pattern detection
3. Automatic blocking of suspicious activities
4. Security event notification

Configuration:
- Create a config file at ~/.copyparty/anomaly-detector.conf
- See example config below

Example config (~/.copyparty/anomaly-detector.conf):
[general]
enabled = true

[monitoring]
enable_ip_monitoring = true
enable_user_monitoring = true

[thresholds]
max_requests_per_minute = 60
max_uploads_per_minute = 10
max_failures_per_minute = 5

[blocking]
enable_auto_block = true
block_duration = 3600  # seconds

[notification]
enable_notification = true
notification_email = admin@example.com
"""

# Configuration file path
CONFIG_FILE = os.path.expanduser("~/.copyparty/anomaly-detector.conf")

# Access data store
ACCESS_DATA = {
    "ips": {},
    "users": {}
}

# Blocked IPs
BLOCKED_IPS = {}

# Locks
ACCESS_LOCK = threading.Lock()
BLOCK_LOCK = threading.Lock()

# Load configuration
def load_config():
    """Load configuration from file"""
    config = configparser.ConfigParser()
    if os.path.exists(CONFIG_FILE):
        config.read(CONFIG_FILE)
    return config

# Check if anomaly detector is enabled
def is_enabled():
    """Check if anomaly detector is enabled"""
    config = load_config()
    try:
        return config.getboolean("general", "enabled", fallback=True)
    except:
        return True

# Check if IP monitoring is enabled
def is_ip_monitoring_enabled():
    """Check if IP monitoring is enabled"""
    config = load_config()
    try:
        return config.getboolean("monitoring", "enable_ip_monitoring", fallback=True)
    except:
        return True

# Check if user monitoring is enabled
def is_user_monitoring_enabled():
    """Check if user monitoring is enabled"""
    config = load_config()
    try:
        return config.getboolean("monitoring", "enable_user_monitoring", fallback=True)
    except:
        return True

# Get max requests per minute
def get_max_requests_per_minute():
    """Get max requests per minute"""
    config = load_config()
    try:
        return config.getint("thresholds", "max_requests_per_minute", fallback=60)
    except:
        return 60

# Get max uploads per minute
def get_max_uploads_per_minute():
    """Get max uploads per minute"""
    config = load_config()
    try:
        return config.getint("thresholds", "max_uploads_per_minute", fallback=10)
    except:
        return 10

# Get max failures per minute
def get_max_failures_per_minute():
    """Get max failures per minute"""
    config = load_config()
    try:
        return config.getint("thresholds", "max_failures_per_minute", fallback=5)
    except:
        return 5

# Check if auto block is enabled
def is_auto_block_enabled():
    """Check if auto block is enabled"""
    config = load_config()
    try:
        return config.getboolean("blocking", "enable_auto_block", fallback=True)
    except:
        return True

# Get block duration
def get_block_duration():
    """Get block duration"""
    config = load_config()
    try:
        return config.getint("blocking", "block_duration", fallback=3600)
    except:
        return 3600

# Check if notification is enabled
def is_notification_enabled():
    """Check if notification is enabled"""
    config = load_config()
    try:
        return config.getboolean("notification", "enable_notification", fallback=True)
    except:
        return True

# Get notification email
def get_notification_email():
    """Get notification email"""
    config = load_config()
    try:
        return config.get("notification", "notification_email", fallback="admin@example.com")
    except:
        return "admin@example.com"

# Record access
def record_access(ip, user, request_type, success=True):
    """Record access"""
    current_time = time.time()
    
    with ACCESS_LOCK:
        # Record IP access
        if is_ip_monitoring_enabled():
            if ip not in ACCESS_DATA["ips"]:
                ACCESS_DATA["ips"][ip] = {
                    "requests": [],
                    "uploads": [],
                    "failures": [],
                    "last_activity": current_time
                }
            
            ACCESS_DATA["ips"][ip]["last_activity"] = current_time
            
            if request_type == "request":
                ACCESS_DATA["ips"][ip]["requests"].append(current_time)
            elif request_type == "upload":
                ACCESS_DATA["ips"][ip]["uploads"].append(current_time)
            elif request_type == "failure":
                ACCESS_DATA["ips"][ip]["failures"].append(current_time)
        
        # Record user access
        if is_user_monitoring_enabled() and user:
            if user not in ACCESS_DATA["users"]:
                ACCESS_DATA["users"][user] = {
                    "requests": [],
                    "uploads": [],
                    "failures": [],
                    "last_activity": current_time
                }
            
            ACCESS_DATA["users"][user]["last_activity"] = current_time
            
            if request_type == "request":
                ACCESS_DATA["users"][user]["requests"].append(current_time)
            elif request_type == "upload":
                ACCESS_DATA["users"][user]["uploads"].append(current_time)
            elif request_type == "failure":
                ACCESS_DATA["users"][user]["failures"].append(current_time)

# Clean up old access data
def cleanup_access_data():
    """Clean up old access data"""
    current_time = time.time()
    cutoff_time = current_time - 3600  # 1 hour
    
    with ACCESS_LOCK:
        # Clean up IP data
        for ip in list(ACCESS_DATA["ips"].keys()):
            # Remove old entries
            ACCESS_DATA["ips"][ip]["requests"] = [t for t in ACCESS_DATA["ips"][ip]["requests"] if t > cutoff_time]
            ACCESS_DATA["ips"][ip]["uploads"] = [t for t in ACCESS_DATA["ips"][ip]["uploads"] if t > cutoff_time]
            ACCESS_DATA["ips"][ip]["failures"] = [t for t in ACCESS_DATA["ips"][ip]["failures"] if t > cutoff_time]
            
            # Remove IPs with no recent activity
            if ACCESS_DATA["ips"][ip]["last_activity"] < cutoff_time:
                del ACCESS_DATA["ips"][ip]
        
        # Clean up user data
        for user in list(ACCESS_DATA["users"].keys()):
            # Remove old entries
            ACCESS_DATA["users"][user]["requests"] = [t for t in ACCESS_DATA["users"][user]["requests"] if t > cutoff_time]
            ACCESS_DATA["users"][user]["uploads"] = [t for t in ACCESS_DATA["users"][user]["uploads"] if t > cutoff_time]
            ACCESS_DATA["users"][user]["failures"] = [t for t in ACCESS_DATA["users"][user]["failures"] if t > cutoff_time]
            
            # Remove users with no recent activity
            if ACCESS_DATA["users"][user]["last_activity"] < cutoff_time:
                del ACCESS_DATA["users"][user]

# Check if IP is blocked
def is_ip_blocked(ip):
    """Check if IP is blocked"""
    with BLOCK_LOCK:
        if ip in BLOCKED_IPS:
            block_time, block_end = BLOCKED_IPS[ip]
            if time.time() < block_end:
                return True
            else:
                # Remove expired block
                del BLOCKED_IPS[ip]
        return False

# Block IP
def block_ip(ip, reason):
    """Block IP"""
    if is_auto_block_enabled():
        block_duration = get_block_duration()
        block_end = time.time() + block_duration
        
        with BLOCK_LOCK:
            BLOCKED_IPS[ip] = (time.time(), block_end)
        
        print(f"Blocked IP {ip} for {block_duration} seconds: {reason}", file=sys.stderr)
        
        # Send notification
        if is_notification_enabled():
            send_notification(f"IP Blocked: {ip} - {reason}")

# Check for anomalies
def check_for_anomalies(ip, user):
    """Check for anomalies"""
    current_time = time.time()
    cutoff_time = current_time - 60  # 1 minute
    
    with ACCESS_LOCK:
        # Check IP anomalies
        if is_ip_monitoring_enabled() and ip in ACCESS_DATA["ips"]:
            ip_data = ACCESS_DATA["ips"][ip]
            
            # Check request rate
            recent_requests = [t for t in ip_data["requests"] if t > cutoff_time]
            if len(recent_requests) > get_max_requests_per_minute():
                block_ip(ip, f"Excessive requests: {len(recent_requests)} per minute")
                return True
            
            # Check upload rate
            recent_uploads = [t for t in ip_data["uploads"] if t > cutoff_time]
            if len(recent_uploads) > get_max_uploads_per_minute():
                block_ip(ip, f"Excessive uploads: {len(recent_uploads)} per minute")
                return True
            
            # Check failure rate
            recent_failures = [t for t in ip_data["failures"] if t > cutoff_time]
            if len(recent_failures) > get_max_failures_per_minute():
                block_ip(ip, f"Excessive failures: {len(recent_failures)} per minute")
                return True
        
        # Check user anomalies
        if is_user_monitoring_enabled() and user and user in ACCESS_DATA["users"]:
            user_data = ACCESS_DATA["users"][user]
            
            # Check request rate
            recent_requests = [t for t in user_data["requests"] if t > cutoff_time]
            if len(recent_requests) > get_max_requests_per_minute():
                # Note: We don't block users, just log
                print(f"Anomaly detected for user {user}: Excessive requests - {len(recent_requests)} per minute", file=sys.stderr)
                return True
    
    return False

# Send notification
def send_notification(message):
    """Send notification"""
    email = get_notification_email()
    print(f"Notification to {email}: {message}", file=sys.stderr)
    # In a real implementation, this would send an actual email

# Generate anomaly status page
def generate_anomaly_status_page():
    """Generate anomaly status page"""
    config = load_config()
    
    # Get current blocked IPs
    current_blocked_ips = []
    current_time = time.time()
    
    with BLOCK_LOCK:
        for ip, (block_time, block_end) in BLOCKED_IPS.items():
            if current_time < block_end:
                remaining_time = int(block_end - current_time)
                current_blocked_ips.append({
                    "ip": ip,
                    "blocked_at": datetime.fromtimestamp(block_time).strftime("%Y-%m-%d %H:%M:%S"),
                    "remaining_time": f"{remaining_time // 60}m {remaining_time % 60}s"
                })
    
    # Get recent access data
    recent_ips = []
    with ACCESS_LOCK:
        for ip, data in ACCESS_DATA["ips"].items():
            recent_ips.append({
                "ip": ip,
                "requests": len(data["requests"]),
                "uploads": len(data["uploads"]),
                "failures": len(data["failures"]),
                "last_activity": datetime.fromtimestamp(data["last_activity"]).strftime("%Y-%m-%d %H:%M:%S")
            })
    
    # Generate HTML
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Anomaly Detector Status</title>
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
            .blocked-ip {{ 
                background-color: #ffebee;
                padding: 10px;
                border-radius: 4px;
                margin: 10px 0;
            }}
            .access-ip {{ 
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
            <h1>Anomaly Detector Status</h1>
            
            <div class="status">
                <h2>Configuration</h2>
                <p><strong>Enabled:</strong> {config.getboolean("general", "enabled", fallback=True)}</p>
                <p><strong>IP Monitoring:</strong> {config.getboolean("monitoring", "enable_ip_monitoring", fallback=True)}</p>
                <p><strong>User Monitoring:</strong> {config.getboolean("monitoring", "enable_user_monitoring", fallback=True)}</p>
                <p><strong>Auto Block:</strong> {config.getboolean("blocking", "enable_auto_block", fallback=True)}</p>
                <p><strong>Block Duration:</strong> {get_block_duration()} seconds</p>
                <p><strong>Notification:</strong> {config.getboolean("notification", "enable_notification", fallback=True)}</p>
            </div>
            
            <h2>Thresholds</h2>
            <div class="status">
                <p><strong>Max Requests per Minute:</strong> {get_max_requests_per_minute()}</p>
                <p><strong>Max Uploads per Minute:</strong> {get_max_uploads_per_minute()}</p>
                <p><strong>Max Failures per Minute:</strong> {get_max_failures_per_minute()}</p>
            </div>
            
            <h2>Blocked IPs</h2>
            {''.join([f'''
            <div class="blocked-ip">
                <h3>{ip["ip"]}</h3>
                <p><strong>Blocked At:</strong> {ip["blocked_at"]}</p>
                <p><strong>Remaining Time:</strong> {ip["remaining_time"]}</p>
            </div>
            ''' for ip in current_blocked_ips])}
            
            {'' if current_blocked_ips else '<p>No blocked IPs</p>'}
            
            <h2>Recent Access</h2>
            {''.join([f'''
            <div class="access-ip">
                <h3>{ip["ip"]}</h3>
                <p><strong>Requests:</strong> {ip["requests"]}</p>
                <p><strong>Uploads:</strong> {ip["uploads"]}</p>
                <p><strong>Failures:</strong> {ip["failures"]}</p>
                <p><strong>Last Activity:</strong> {ip["last_activity"]}</p>
            </div>
            ''' for ip in recent_ips[:10]])}
            
            {'' if recent_ips else '<p>No recent access data</p>'}
        </div>
    </body>
    </html>
    '''
    
    return html

# Main handler function
def main():
    # Check if anomaly detector is enabled
    if not is_enabled():
        print(json.dumps({}))
        return
    
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    method = inf.get("method", "GET")
    ip = inf.get("ip", "")
    user = inf.get("user", "")
    
    # Handle anomaly status page
    if path == "/anomaly-detector/status":
        html = generate_anomaly_status_page()
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "text/html"
            },
            "body": html
        }
        print(json.dumps(response))
        return
    
    # Check if IP is blocked
    if ip and is_ip_blocked(ip):
        response = {
            "status": 403,
            "headers": {
                "Content-Type": "text/plain"
            },
            "body": "Access denied: IP is blocked for suspicious activity"
        }
        print(json.dumps(response))
        return
    
    # Record access
    record_access(ip, user, "request")
    
    # Check for anomalies
    check_for_anomalies(ip, user)
    
    # Clean up old access data periodically
    if time.time() % 60 < 1:  # Run every minute
        cleanup_access_data()
    
    # Return empty response
    print(json.dumps({}))


if __name__ == "__main__":
    main()
