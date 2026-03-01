#!/usr/bin/env python3

import json
import sys
import os
import subprocess
import configparser
import re
from datetime import datetime


_ = r"""
Content Security Scan hook for copyparty

usage as global config:
    --xau f,t30,j,bin/hooks/content-security-scan.py

parameters explained,
    xau = execute after upload
    f   = fork; don't delay other hooks while this is running
    t30 = timeout if it's still running after 30 sec
    j   = this hook needs upload information as json (not just the filename)

usage as a volflag (per-volume config):
    -v srv/files:files:r:rw,ed:c,xau=f,t30,j,bin/hooks/content-security-scan.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

This hook provides:
1. Detection of malicious code and scripts
2. Scanning for sensitive information (e.g., credit card numbers, passwords)
3. Content classification and filtering
4. Security report generation

Configuration:
- Create a config file at ~/.copyparty/content-security-scan.conf
- See example config below

Example config (~/.copyparty/content-security-scan.conf):
[general]
enabled = true
quarantine_folder = ~/.copyparty/quarantine
report_folder = ~/.copyparty/security-reports

[scanning]
scan_malicious_code = true
scan_sensitive_info = true
scan_content_type = true
max_file_size = 52428800  # 50MB

[rules]
banned_extensions = .exe,.bat,.cmd,.sh,.py,.js,.php
allowed_content_types = image/,text/,application/pdf

[sensitive_info]
credit_card_pattern = \b(?:\d[ -]*?){13,16}\b
ssn_pattern = \b\d{3}-\d{2}-\d{4}\b
password_pattern = password\s*[:=]\s*[\w!@#$%^&*]{6,}
api_key_pattern = api[_-]?key\s*[:=]\s*[\w-]{16,}
"""

# Configuration file path
CONFIG_FILE = os.path.expanduser("~/.copyparty/content-security-scan.conf")

# Load configuration
def load_config():
    """Load configuration from file"""
    config = configparser.ConfigParser()
    if os.path.exists(CONFIG_FILE):
        config.read(CONFIG_FILE)
    return config

# Check if security scan is enabled
def is_scan_enabled():
    """Check if security scan is enabled"""
    config = load_config()
    try:
        return config.getboolean("general", "enabled", fallback=True)
    except:
        return True

# Get quarantine folder
def get_quarantine_folder():
    """Get quarantine folder from config"""
    config = load_config()
    try:
        return os.path.expanduser(config.get("general", "quarantine_folder", fallback="~/.copyparty/quarantine"))
    except:
        return os.path.expanduser("~/.copyparty/quarantine")

# Get report folder
def get_report_folder():
    """Get report folder from config"""
    config = load_config()
    try:
        return os.path.expanduser(config.get("general", "report_folder", fallback="~/.copyparty/security-reports"))
    except:
        return os.path.expanduser("~/.copyparty/security-reports")

# Ensure folders exist
def ensure_folders():
    """Ensure quarantine and report folders exist"""
    quarantine_folder = get_quarantine_folder()
    report_folder = get_report_folder()
    
    os.makedirs(quarantine_folder, exist_ok=True)
    os.makedirs(report_folder, exist_ok=True)

# Check file size
def check_file_size(file_path, max_size):
    """Check if file size is within limits"""
    try:
        file_size = os.path.getsize(file_path)
        return file_size <= max_size
    except:
        return False

# Scan for malicious code
def scan_malicious_code(file_path):
    """Scan file for malicious code"""
    issues = []
    
    # Check file extension
    config = load_config()
    banned_extensions = config.get("rules", "banned_extensions", fallback=".exe,.bat,.cmd,.sh,.py,.js,.php").split(",")
    
    file_ext = os.path.splitext(file_path)[1].lower()
    if file_ext in banned_extensions:
        issues.append(f"Banned file extension: {file_ext}")
    
    # Check for known malicious patterns
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
            # Check for suspicious code patterns
            suspicious_patterns = [
                r'eval\s*\(',
                r'exec\s*\(',
                r'system\s*\(',
                r'os\.system',
                r'subprocess\.call',
                r'__import__',
                r'file\(.*\)',
                r'open\(.*\)',
                r'\bexec\b',
                r'\beval\b',
                r'\bexecfile\b',
                r'\bcompile\b',
                r'\bglobals\(\)',
                r'\blocals\(\)',
                r'\bvars\(\)',
                r'\bdir\(\)',
                r'\bgetattr\(\)',
                r'\bsetattr\(\)',
                r'\bdelattr\(\)',
                r'\b__dict__\b',
                r'\b__class__\b',
                r'\b__subclasses__\b',
                r'\b__import__\b',
                r'\b__builtins__\b',
                r'\b__file__\b',
                r'\b__name__\b',
                r'\b__package__\b',
                r'\b__module__\b',
                r'\b__doc__\b',
                r'\b__qualname__\b',
                r'\b__annotations__\b',
                r'\b__cached__\b',
                r'\b__file__\b',
                r'\b__spec__\b',
                r'\b__loader__\b',
                r'\b__path__\b',
                r'\b__package__\b',
                r'\b__module__\b',
                r'\b__doc__\b',
                r'\b__qualname__\b',
                r'\b__annotations__\b',
                r'\b__cached__\b',
                r'\b__file__\b',
                r'\b__spec__\b',
                r'\b__loader__\b',
                r'\b__path__\b',
            ]
            
            for pattern in suspicious_patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    issues.append(f"Suspicious code pattern detected: {pattern}")
                    break
    except:
        pass
    
    return issues

# Scan for sensitive information
def scan_sensitive_info(file_path):
    """Scan file for sensitive information"""
    issues = []
    
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
            # Load patterns from config
            config = load_config()
            
            # Credit card numbers
            cc_pattern = config.get("sensitive_info", "credit_card_pattern", fallback=r"\b(?:\d[ -]*?){13,16}\b")
            if re.search(cc_pattern, content):
                issues.append("Credit card number detected")
            
            # Social security numbers
            ssn_pattern = config.get("sensitive_info", "ssn_pattern", fallback=r"\b\d{3}-\d{2}-\d{4}\b")
            if re.search(ssn_pattern, content):
                issues.append("Social security number detected")
            
            # Passwords
            password_pattern = config.get("sensitive_info", "password_pattern", fallback=r"password\s*[:=]\s*[\w!@#$%^&*]{6,}")
            if re.search(password_pattern, content, re.IGNORECASE):
                issues.append("Password detected")
            
            # API keys
            api_key_pattern = config.get("sensitive_info", "api_key_pattern", fallback=r"api[_-]?key\s*[:=]\s*[\w-]{16,}")
            if re.search(api_key_pattern, content, re.IGNORECASE):
                issues.append("API key detected")
    except:
        pass
    
    return issues

# Check content type
def check_content_type(file_path):
    """Check if content type is allowed"""
    issues = []
    
    try:
        # Use file command to detect content type
        result = subprocess.run(['file', '--mime-type', '-b', file_path], 
                              capture_output=True, text=True, timeout=10)
        content_type = result.stdout.strip()
        
        # Check against allowed content types
        config = load_config()
        allowed_types = config.get("rules", "allowed_content_types", fallback="image/,text/,application/pdf").split(",")
        
        is_allowed = False
        for allowed_type in allowed_types:
            if content_type.startswith(allowed_type.strip()):
                is_allowed = True
                break
        
        if not is_allowed:
            issues.append(f"Disallowed content type: {content_type}")
    except:
        pass
    
    return issues

# Generate security report
def generate_report(file_path, issues):
    """Generate security report"""
    report_folder = get_report_folder()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = os.path.join(report_folder, f"scan_report_{timestamp}.json")
    
    report = {
        "timestamp": datetime.now().isoformat(),
        "file_path": file_path,
        "file_name": os.path.basename(file_path),
        "file_size": os.path.getsize(file_path),
        "issues": issues,
        "status": "PASS" if not issues else "FAIL"
    }
    
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    return report_file

# Quarantine file
def quarantine_file(file_path):
    """Move file to quarantine"""
    quarantine_folder = get_quarantine_folder()
    file_name = os.path.basename(file_path)
    quarantine_path = os.path.join(quarantine_folder, f"quarantined_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file_name}")
    
    try:
        os.rename(file_path, quarantine_path)
        return quarantine_path
    except:
        return None

# Main scanning function
def scan_file(file_path):
    """Scan file for security issues"""
    issues = []
    
    # Load config
    config = load_config()
    
    # Check file size
    max_file_size = config.getint("scanning", "max_file_size", fallback=52428800)  # 50MB
    if not check_file_size(file_path, max_file_size):
        issues.append(f"File size exceeds limit: {os.path.getsize(file_path)} bytes")
        return issues
    
    # Scan for malicious code
    if config.getboolean("scanning", "scan_malicious_code", fallback=True):
        issues.extend(scan_malicious_code(file_path))
    
    # Scan for sensitive information
    if config.getboolean("scanning", "scan_sensitive_info", fallback=True):
        issues.extend(scan_sensitive_info(file_path))
    
    # Check content type
    if config.getboolean("scanning", "scan_content_type", fallback=True):
        issues.extend(check_content_type(file_path))
    
    return issues

# Generate security status page
def generate_security_status_page():
    """Generate security status page"""
    config = load_config()
    report_folder = get_report_folder()
    quarantine_folder = get_quarantine_folder()
    
    # Get recent reports
    recent_reports = []
    if os.path.exists(report_folder):
        report_files = [f for f in os.listdir(report_folder) if f.endswith('.json')]
        report_files.sort(reverse=True)[:10]  # Get 10 most recent reports
        
        for report_file in report_files[:10]:
            try:
                with open(os.path.join(report_folder, report_file), 'r') as f:
                    report = json.load(f)
                    recent_reports.append(report)
            except:
                pass
    
    # Count quarantined files
    quarantine_count = 0
    if os.path.exists(quarantine_folder):
        quarantine_count = len([f for f in os.listdir(quarantine_folder) if os.path.isfile(os.path.join(quarantine_folder, f))])
    
    # Generate HTML
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Content Security Scan Status</title>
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
            .report {{ 
                background-color: #e3f2fd;
                padding: 10px;
                border-radius: 4px;
                margin: 10px 0;
            }}
            .report.fail {{ 
                background-color: #ffebee;
            }}
            .report.pass {{ 
                background-color: #e8f5e8;
            }}
            .issue {{ 
                color: #c62828;
                margin: 5px 0;
            }}
            .success {{ 
                color: #2e7d32;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Content Security Scan Status</h1>
            
            <div class="status">
                <h2>Configuration</h2>
                <p><strong>Enabled:</strong> {config.getboolean("general", "enabled", fallback=True)}</p>
                <p><strong>Quarantine Folder:</strong> {quarantine_folder}</p>
                <p><strong>Report Folder:</strong> {report_folder}</p>
                <p><strong>Quarantined Files:</strong> {quarantine_count}</p>
            </div>
            
            <h2>Recent Scan Reports</h2>
            {''.join([f'''
            <div class="report {'fail' if r['status'] == 'FAIL' else 'pass'}">
                <h3>{r['file_name']}</h3>
                <p><strong>Timestamp:</strong> {r['timestamp']}</p>
                <p><strong>Status:</strong> <span class="{'issue' if r['status'] == 'FAIL' else 'success'}">{r['status']}</span></p>
                {''.join([f'<p class="issue">- {issue}</p>' for issue in r['issues']])}
            </div>
            ''' for r in recent_reports])}
            
            {'' if recent_reports else '<p>No recent reports</p>'}
        </div>
    </body>
    </html>
    '''
    
    return html

# Main handler function
def main():
    # Check if security scan is enabled
    if not is_scan_enabled():
        print(json.dumps({}))
        return
    
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    method = inf.get("method", "GET")
    
    # Handle security status page
    if path == "/security-scan/status":
        html = generate_security_status_page()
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
        
        # Ensure folders exist
        ensure_folders()
        
        # Scan file
        issues = scan_file(file_path)
        
        # Generate report
        report_file = generate_report(file_path, issues)
        
        # Quarantine file if issues found
        if issues:
            quarantine_path = quarantine_file(file_path)
            if quarantine_path:
                print(f"Quarantined file: {quarantine_path}", file=sys.stderr)
            print(f"Security issues found: {len(issues)}", file=sys.stderr)
            for issue in issues:
                print(f"- {issue}", file=sys.stderr)
        else:
            print("File passed security scan", file=sys.stderr)
    
    # Return empty response
    print(json.dumps({}))


if __name__ == "__main__":
    main()
