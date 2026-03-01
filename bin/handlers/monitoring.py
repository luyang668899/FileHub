#!/usr/bin/env python3

import json
import sys
import time
import psutil
import os
import sqlite3


_ = r"""
Monitoring and statistics handler for copyparty

usage as global config:
    --handlers monitoring=bin/handlers/monitoring.py

usage as a volflag (per-volume config):
    -v srv/files:files:r:rw,ed:c,handlers=monitoring=bin/handlers/monitoring.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

This handler provides:
1. Real-time system resource monitoring
2. File upload/download statistics
3. User activity tracking
4. Popular files analysis
5. Usage reports and charts

Requirements:
- psutil library: pip install psutil
"""

# Database file for storing statistics
DB_FILE = "copyparty_monitoring.db"

# Initialize database
def init_db():
    """Initialize the monitoring database"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # Create tables
    c.execute('''CREATE TABLE IF NOT EXISTS system_stats
                 (timestamp INTEGER, cpu REAL, memory REAL, disk REAL, network_sent INTEGER, network_recv INTEGER)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS file_operations
                 (timestamp INTEGER, operation TEXT, filename TEXT, size INTEGER, user TEXT, ip TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS user_activity
                 (timestamp INTEGER, user TEXT, ip TEXT, action TEXT, path TEXT)''')
    
    conn.commit()
    conn.close()

# Get system statistics
def get_system_stats():
    """Get current system statistics"""
    try:
        cpu = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory().percent
        disk = psutil.disk_usage('/').percent
        
        # Network stats
        net_io = psutil.net_io_counters()
        network_sent = net_io.bytes_sent
        network_recv = net_io.bytes_recv
        
        return {
            'cpu': cpu,
            'memory': memory,
            'disk': disk,
            'network_sent': network_sent,
            'network_recv': network_recv
        }
    except Exception as e:
        print(f"Error getting system stats: {e}", file=sys.stderr)
        return {
            'cpu': 0,
            'memory': 0,
            'disk': 0,
            'network_sent': 0,
            'network_recv': 0
        }

# Log system statistics
def log_system_stats():
    """Log current system statistics to database"""
    stats = get_system_stats()
    timestamp = int(time.time())
    
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''INSERT INTO system_stats VALUES (?, ?, ?, ?, ?, ?)''',
                  (timestamp, stats['cpu'], stats['memory'], stats['disk'],
                   stats['network_sent'], stats['network_recv']))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error logging system stats: {e}", file=sys.stderr)

# Log file operation
def log_file_operation(operation, filename, size, user, ip):
    """Log file operation to database"""
    timestamp = int(time.time())
    
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''INSERT INTO file_operations VALUES (?, ?, ?, ?, ?, ?)''',
                  (timestamp, operation, filename, size, user, ip))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error logging file operation: {e}", file=sys.stderr)

# Log user activity
def log_user_activity(user, ip, action, path):
    """Log user activity to database"""
    timestamp = int(time.time())
    
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''INSERT INTO user_activity VALUES (?, ?, ?, ?, ?)''',
                  (timestamp, user, ip, action, path))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error logging user activity: {e}", file=sys.stderr)

# Get recent system stats
def get_recent_system_stats(seconds=3600):
    """Get system stats from the last N seconds"""
    timestamp = int(time.time()) - seconds
    
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''SELECT timestamp, cpu, memory, disk FROM system_stats WHERE timestamp >= ? ORDER BY timestamp''',
                  (timestamp,))
        rows = c.fetchall()
        conn.close()
        
        return [{
            'timestamp': row[0],
            'cpu': row[1],
            'memory': row[2],
            'disk': row[3]
        } for row in rows]
    except Exception as e:
        print(f"Error getting recent system stats: {e}", file=sys.stderr)
        return []

# Get file operation statistics
def get_file_operation_stats(seconds=86400):
    """Get file operation statistics from the last N seconds"""
    timestamp = int(time.time()) - seconds
    
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        
        # Count operations by type
        c.execute('''SELECT operation, COUNT(*), SUM(size) FROM file_operations WHERE timestamp >= ? GROUP BY operation''',
                  (timestamp,))
        operations = c.fetchall()
        
        # Get total size
        c.execute('''SELECT SUM(size) FROM file_operations WHERE timestamp >= ?''',
                  (timestamp,))
        total_size = c.fetchone()[0] or 0
        
        conn.close()
        
        return {
            'operations': [{
                'type': op[0],
                'count': op[1],
                'size': op[2] or 0
            } for op in operations],
            'total_size': total_size
        }
    except Exception as e:
        print(f"Error getting file operation stats: {e}", file=sys.stderr)
        return {
            'operations': [],
            'total_size': 0
        }

# Get user activity statistics
def get_user_activity_stats(seconds=86400):
    """Get user activity statistics from the last N seconds"""
    timestamp = int(time.time()) - seconds
    
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        
        # Count activities by user
        c.execute('''SELECT user, COUNT(*) FROM user_activity WHERE timestamp >= ? GROUP BY user ORDER BY COUNT(*) DESC''',
                  (timestamp,))
        users = c.fetchall()
        
        # Count activities by action
        c.execute('''SELECT action, COUNT(*) FROM user_activity WHERE timestamp >= ? GROUP BY action''',
                  (timestamp,))
        actions = c.fetchall()
        
        conn.close()
        
        return {
            'users': [{
                'user': user[0],
                'count': user[1]
            } for user in users],
            'actions': [{
                'action': action[0],
                'count': action[1]
            } for action in actions]
        }
    except Exception as e:
        print(f"Error getting user activity stats: {e}", file=sys.stderr)
        return {
            'users': [],
            'actions': []
        }

# Generate monitoring dashboard HTML
def generate_dashboard():
    """Generate monitoring dashboard HTML"""
    # Get statistics
    system_stats = get_recent_system_stats()
    file_stats = get_file_operation_stats()
    user_stats = get_user_activity_stats()
    current_stats = get_system_stats()
    
    # Generate HTML
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Copyparty Monitoring Dashboard</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }}
            .dashboard {{
                max-width: 1200px;
                margin: 0 auto;
            }}
            .card {{
                background-color: white;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                padding: 20px;
                margin-bottom: 20px;
            }}
            h1, h2, h3 {{
                color: #333;
            }}
            .stats-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-bottom: 20px;
            }}
            .stat-card {{
                background-color: #f9f9f9;
                border-radius: 8px;
                padding: 15px;
                text-align: center;
            }}
            .stat-value {{
                font-size: 24px;
                font-weight: bold;
                margin: 10px 0;
            }}
            .stat-label {{
                color: #666;
                font-size: 14px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 10px;
            }}
            th, td {{
                padding: 8px;
                text-align: left;
                border-bottom: 1px solid #ddd;
            }}
            th {{
                background-color: #f2f2f2;
            }}
            .chart-container {{
                height: 300px;
                margin-top: 20px;
            }}
        </style>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    </head>
    <body>
        <div class="dashboard">
            <h1>Copyparty Monitoring Dashboard</h1>
            
            <div class="card">
                <h2>Current System Status</h2>
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-label">CPU Usage</div>
                        <div class="stat-value">{current_stats['cpu']:.1f}%</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">Memory Usage</div>
                        <div class="stat-value">{current_stats['memory']:.1f}%</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">Disk Usage</div>
                        <div class="stat-value">{current_stats['disk']:.1f}%</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">Network Sent</div>
                        <div class="stat-value">{current_stats['network_sent'] / (1024 * 1024):.1f} MB</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label">Network Received</div>
                        <div class="stat-value">{current_stats['network_recv'] / (1024 * 1024):.1f} MB</div>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h2>System Resource Usage</h2>
                <div class="chart-container">
                    <canvas id="systemChart"></canvas>
                </div>
            </div>
            
            <div class="card">
                <h2>File Operations</h2>
                <div class="chart-container">
                    <canvas id="fileChart"></canvas>
                </div>
                <h3>Operation Summary</h3>
                <table>
                    <tr>
                        <th>Operation</th>
                        <th>Count</th>
                        <th>Size (MB)</th>
                    </tr>
                    {''.join([f'<tr><td>{op["type"]}</td><td>{op["count"]}</td><td>{op["size"] / (1024 * 1024):.1f}</td></tr>' for op in file_stats['operations']])}
                </table>
                <p>Total size: {file_stats['total_size'] / (1024 * 1024):.1f} MB</p>
            </div>
            
            <div class="card">
                <h2>User Activity</h2>
                <h3>Top Users</h3>
                <table>
                    <tr>
                        <th>User</th>
                        <th>Actions</th>
                    </tr>
                    {''.join([f'<tr><td>{user["user"]}</td><td>{user["count"]}</td></tr>' for user in user_stats['users']])}
                </table>
                <h3>Action Breakdown</h3>
                <table>
                    <tr>
                        <th>Action</th>
                        <th>Count</th>
                    </tr>
                    {''.join([f'<tr><td>{action["action"]}</td><td>{action["count"]}</td></tr>' for action in user_stats['actions']])}
                </table>
            </div>
        </div>
        
        <script>
            // System chart
            const systemCtx = document.getElementById('systemChart').getContext('2d');
            const systemLabels = {json.dumps([time.strftime('%H:%M:%S', time.localtime(s['timestamp'])) for s in system_stats])};
            const systemData = {{
                labels: systemLabels,
                datasets: [
                    {{
                        label: 'CPU Usage (%)',
                        data: {json.dumps([s['cpu'] for s in system_stats])},
                        borderColor: 'rgba(255, 99, 132, 1)',
                        backgroundColor: 'rgba(255, 99, 132, 0.1)',
                        tension: 0.1
                    }},
                    {{
                        label: 'Memory Usage (%)',
                        data: {json.dumps([s['memory'] for s in system_stats])},
                        borderColor: 'rgba(54, 162, 235, 1)',
                        backgroundColor: 'rgba(54, 162, 235, 0.1)',
                        tension: 0.1
                    }},
                    {{
                        label: 'Disk Usage (%)',
                        data: {json.dumps([s['disk'] for s in system_stats])},
                        borderColor: 'rgba(75, 192, 192, 1)',
                        backgroundColor: 'rgba(75, 192, 192, 0.1)',
                        tension: 0.1
                    }}
                ]
            }};
            
            new Chart(systemCtx, {{
                type: 'line',
                data: systemData,
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            max: 100
                        }}
                    }}
                }}
            }});
            
            // File operations chart
            const fileCtx = document.getElementById('fileChart').getContext('2d');
            const fileLabels = {json.dumps([op['type'] for op in file_stats['operations']])};
            const fileData = {{
                labels: fileLabels,
                datasets: [{{
                    label: 'File Operations',
                    data: {json.dumps([op['count'] for op in file_stats['operations']])},
                    backgroundColor: [
                        'rgba(255, 99, 132, 0.6)',
                        'rgba(54, 162, 235, 0.6)',
                        'rgba(255, 206, 86, 0.6)',
                        'rgba(75, 192, 192, 0.6)',
                        'rgba(153, 102, 255, 0.6)',
                        'rgba(255, 159, 64, 0.6)'
                    ]
                }}]
            }};
            
            new Chart(fileCtx, {{
                type: 'bar',
                data: fileData,
                options: {{
                    responsive: true,
                    maintainAspectRatio: false
                }}
            }});
        </script>
    </body>
    </html>
    '''
    
    return html

# Main handler function
def main():
    # Initialize database if it doesn't exist
    if not os.path.exists(DB_FILE):
        init_db()
    
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    method = inf.get("method", "GET")
    
    # Handle monitoring dashboard request
    if path == "/monitoring":
        # Log system stats
        log_system_stats()
        
        # Generate dashboard HTML
        dashboard = generate_dashboard()
        
        # Return dashboard
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "text/html"
            },
            "body": dashboard
        }
        print(json.dumps(response))
        return
    
    # Log file operations
    if method == "POST" and path.endswith("?upload"):
        # Log upload
        filename = inf.get("filename", "")
        size = inf.get("size", 0)
        user = inf.get("user", "anonymous")
        ip = inf.get("ip", "")
        log_file_operation("upload", filename, size, user, ip)
        log_user_activity(user, ip, "upload", path)
    
    elif method == "GET" and ("?dl" in path or "?download" in path):
        # Log download
        filename = path.split("/")[-1].split("?")[0]
        user = inf.get("user", "anonymous")
        ip = inf.get("ip", "")
        log_file_operation("download", filename, 0, user, ip)
        log_user_activity(user, ip, "download", path)
    
    # Log other user activities
    elif method == "POST" and ("?delete" in path or "?move" in path or "?copy" in path):
        user = inf.get("user", "anonymous")
        ip = inf.get("ip", "")
        action = "delete" if "?delete" in path else "move" if "?move" in path else "copy"
        log_user_activity(user, ip, action, path)
    
    # Return empty response for other requests
    print(json.dumps({}))


if __name__ == "__main__":
    main()
