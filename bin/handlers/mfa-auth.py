#!/usr/bin/env python3

import json
import sys
import os
import sqlite3
import base64
import time
import secrets
import pyotp
import qrcode
from io import BytesIO


_ = r"""
Multi-factor authentication handler for copyparty

usage as global config:
    --handlers mfa-auth=bin/handlers/mfa-auth.py

usage as a volflag (per-volume config):
    -v srv/files:files:r:rw,ed:c,handlers=mfa-auth=bin/handlers/mfa-auth.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

This handler provides:
1. TOTP (Time-based One-Time Password) support
2. QR code generation for easy setup
3. Backup codes for emergency access
4. Per-user MFA configuration

Requirements:
- pyotp library: pip install pyotp
- qrcode library: pip install qrcode[pil]
"""

# Database file for MFA secrets
MFA_DB = "copyparty_mfa.db"

# Initialize database
def init_db():
    """Initialize the MFA database"""
    conn = sqlite3.connect(MFA_DB)
    c = conn.cursor()
    
    # Create tables
    c.execute('''CREATE TABLE IF NOT EXISTS mfa_secrets
                 (username TEXT PRIMARY KEY, secret TEXT, backup_codes TEXT, enabled INTEGER)''')
    
    conn.commit()
    conn.close()

# Generate TOTP secret
def generate_totp_secret():
    """Generate a new TOTP secret"""
    return base64.b32encode(os.urandom(16)).decode('utf-8')

# Generate backup codes
def generate_backup_codes():
    """Generate backup codes for emergency access"""
    codes = []
    for _ in range(10):
        code = secrets.token_hex(4).upper()
        codes.append(code)
    return codes

# Get MFA secret for user
def get_mfa_secret(username):
    """Get MFA secret for a user"""
    conn = sqlite3.connect(MFA_DB)
    c = conn.cursor()
    c.execute('''SELECT secret, enabled FROM mfa_secrets WHERE username = ?''', (username,))
    result = c.fetchone()
    conn.close()
    
    if result:
        return result[0], result[1]
    return None, False

# Set MFA secret for user
def set_mfa_secret(username, secret, backup_codes, enabled):
    """Set MFA secret for a user"""
    conn = sqlite3.connect(MFA_DB)
    c = conn.cursor()
    c.execute('''INSERT OR REPLACE INTO mfa_secrets VALUES (?, ?, ?, ?)''',
              (username, secret, json.dumps(backup_codes), 1 if enabled else 0))
    conn.commit()
    conn.close()

# Verify TOTP code
def verify_totp_code(secret, code):
    """Verify a TOTP code"""
    totp = pyotp.TOTP(secret)
    return totp.verify(code)

# Verify backup code
def verify_backup_code(username, code):
    """Verify a backup code and mark it as used"""
    conn = sqlite3.connect(MFA_DB)
    c = conn.cursor()
    c.execute('''SELECT backup_codes FROM mfa_secrets WHERE username = ?''', (username,))
    result = c.fetchone()
    
    if not result:
        conn.close()
        return False
    
    backup_codes = json.loads(result[0])
    if code in backup_codes:
        # Remove used code
        backup_codes.remove(code)
        c.execute('''UPDATE mfa_secrets SET backup_codes = ? WHERE username = ?''',
                  (json.dumps(backup_codes), username))
        conn.commit()
        conn.close()
        return True
    
    conn.close()
    return False

# Generate QR code for TOTP setup
def generate_qr_code(username, secret):
    """Generate QR code for TOTP setup"""
    totp = pyotp.TOTP(secret)
    provisioning_uri = totp.provisioning_uri(username, issuer_name="Copyparty")
    
    qr = qrcode.make(provisioning_uri)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    buffer.seek(0)
    
    return base64.b64encode(buffer.getvalue()).decode('utf-8')

# Generate MFA setup page
def generate_mfa_setup_page(username, secret, backup_codes):
    """Generate MFA setup page"""
    qr_code = generate_qr_code(username, secret)
    
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>MFA Setup</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }}
            .container {{
                max-width: 600px;
                margin: 0 auto;
                background-color: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            h1, h2, h3 {{
                color: #333;
            }}
            .qr-code {{
                text-align: center;
                margin: 20px 0;
            }}
            .backup-codes {{
                background-color: #f9f9f9;
                padding: 15px;
                border-radius: 4px;
                margin: 20px 0;
            }}
            .backup-code {{
                display: inline-block;
                background-color: #e9e9e9;
                padding: 5px 10px;
                margin: 5px;
                border-radius: 4px;
                font-family: monospace;
            }}
            .form-group {{
                margin: 15px 0;
            }}
            label {{
                display: block;
                margin-bottom: 5px;
                font-weight: bold;
            }}
            input[type="text"] {{
                width: 100%;
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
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
            .warning {{
                background-color: #fff3cd;
                border: 1px solid #ffeaa7;
                color: #856404;
                padding: 10px;
                border-radius: 4px;
                margin: 15px 0;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>MFA Setup for {username}</h1>
            
            <div class="warning">
                <strong>Important:</strong> Save these backup codes in a safe place. They can be used to access your account if you lose your MFA device.
            </div>
            
            <h2>Step 1: Scan QR Code</h2>
            <div class="qr-code">
                <img src="data:image/png;base64,{qr_code}" alt="QR Code">
            </div>
            <p>Scan this QR code with your authenticator app (Google Authenticator, Authy, etc.).</p>
            
            <h2>Step 2: Enter Verification Code</h2>
            <form action="/mfa/verify" method="post">
                <input type="hidden" name="username" value="{username}">
                <input type="hidden" name="secret" value="{secret}">
                <input type="hidden" name="backup_codes" value="{json.dumps(backup_codes)}">
                
                <div class="form-group">
                    <label for="code">Enter the code from your authenticator app:</label>
                    <input type="text" id="code" name="code" required>
                </div>
                
                <button type="submit">Verify and Enable MFA</button>
            </form>
            
            <h2>Backup Codes</h2>
            <div class="backup-codes">
                <p>Use these codes if you lose access to your authenticator app:</p>
                <div>
                    {''.join([f'<span class="backup-code">{code}</span>' for code in backup_codes])}
                </div>
            </div>
        </div>
    </body>
    </html>
    '''
    
    return html

# Generate MFA verification page
def generate_mfa_verify_page(username, error=None):
    """Generate MFA verification page"""
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>MFA Verification</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }}
            .container {{
                max-width: 400px;
                margin: 0 auto;
                background-color: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            h1 {{
                color: #333;
            }}
            .error {{
                background-color: #f8d7da;
                border: 1px solid #f5c6cb;
                color: #721c24;
                padding: 10px;
                border-radius: 4px;
                margin: 15px 0;
            }}
            .form-group {{
                margin: 15px 0;
            }}
            label {{
                display: block;
                margin-bottom: 5px;
                font-weight: bold;
            }}
            input[type="text"] {{
                width: 100%;
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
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
            .alt-option {{
                margin-top: 15px;
                text-align: center;
            }}
            a {{
                color: #007bff;
                text-decoration: none;
            }}
            a:hover {{
                text-decoration: underline;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>MFA Verification</h1>
            
            {f'<div class="error">{error}</div>' if error else ''}
            
            <form action="/mfa/verify" method="post">
                <input type="hidden" name="username" value="{username}">
                
                <div class="form-group">
                    <label for="code">Enter the code from your authenticator app:</label>
                    <input type="text" id="code" name="code" required>
                </div>
                
                <button type="submit">Verify</button>
            </form>
            
            <div class="alt-option">
                <a href="/mfa/backup">Use backup code</a>
            </div>
        </div>
    </body>
    </html>
    '''
    
    return html

# Generate backup code verification page
def generate_backup_verify_page(username, error=None):
    """Generate backup code verification page"""
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Backup Code Verification</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }}
            .container {{
                max-width: 400px;
                margin: 0 auto;
                background-color: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            h1 {{
                color: #333;
            }}
            .error {{
                background-color: #f8d7da;
                border: 1px solid #f5c6cb;
                color: #721c24;
                padding: 10px;
                border-radius: 4px;
                margin: 15px 0;
            }}
            .form-group {{
                margin: 15px 0;
            }}
            label {{
                display: block;
                margin-bottom: 5px;
                font-weight: bold;
            }}
            input[type="text"] {{
                width: 100%;
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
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
            .alt-option {{
                margin-top: 15px;
                text-align: center;
            }}
            a {{
                color: #007bff;
                text-decoration: none;
            }}
            a:hover {{
                text-decoration: underline;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Backup Code Verification</h1>
            
            {f'<div class="error">{error}</div>' if error else ''}
            
            <form action="/mfa/verify-backup" method="post">
                <input type="hidden" name="username" value="{username}">
                
                <div class="form-group">
                    <label for="code">Enter your backup code:</label>
                    <input type="text" id="code" name="code" required>
                </div>
                
                <button type="submit">Verify</button>
            </form>
            
            <div class="alt-option">
                <a href="/mfa/verify">Use authenticator app</a>
            </div>
        </div>
    </body>
    </html>
    '''
    
    return html

# Main handler function
def main():
    # Initialize database if it doesn't exist
    if not os.path.exists(MFA_DB):
        init_db()
    
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    method = inf.get("method", "GET")
    user = inf.get("user", "")
    
    # Handle MFA setup
    if path == "/mfa/setup":
        # Generate new MFA secret and backup codes
        secret = generate_totp_secret()
        backup_codes = generate_backup_codes()
        
        # Generate setup page
        setup_page = generate_mfa_setup_page(user, secret, backup_codes)
        
        # Return setup page
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "text/html"
            },
            "body": setup_page
        }
        print(json.dumps(response))
        return
    
    # Handle MFA verification
    elif path == "/mfa/verify" and method == "POST":
        # Get form data
        form_data = inf.get("body", "").split("&")
        form = {}
        for item in form_data:
            if "=" in item:
                key, value = item.split("=", 1)
                form[key] = value
        
        username = form.get("username", "")
        code = form.get("code", "")
        secret = form.get("secret", "")
        backup_codes_str = form.get("backup_codes", "[]")
        
        if secret:
            # First-time setup verification
            backup_codes = json.loads(backup_codes_str)
            if verify_totp_code(secret, code):
                # Enable MFA for user
                set_mfa_secret(username, secret, backup_codes, True)
                
                # Return success page
                response = {
                    "status": 200,
                    "headers": {
                        "Content-Type": "text/html"
                    },
                    "body": "<h1>MFA Enabled Successfully</h1><p>Your MFA has been enabled. You will be prompted for a code on your next login.</p>"
                }
            else:
                # Invalid code, redirect back to setup
                setup_page = generate_mfa_setup_page(username, secret, backup_codes)
                response = {
                    "status": 200,
                    "headers": {
                        "Content-Type": "text/html"
                    },
                    "body": setup_page
                }
        else:
            # Regular MFA verification
            secret, enabled = get_mfa_secret(username)
            if enabled and secret and verify_totp_code(secret, code):
                # MFA verified, set session flag
                response = {
                    "headers": {
                        "Set-Cookie": "mfa_verified=1; Path=/"
                    }
                }
            else:
                # Invalid code, show error
                verify_page = generate_mfa_verify_page(username, "Invalid verification code")
                response = {
                    "status": 200,
                    "headers": {
                        "Content-Type": "text/html"
                    },
                    "body": verify_page
                }
        
        print(json.dumps(response))
        return
    
    # Handle backup code verification
    elif path == "/mfa/verify-backup" and method == "POST":
        # Get form data
        form_data = inf.get("body", "").split("&")
        form = {}
        for item in form_data:
            if "=" in item:
                key, value = item.split("=", 1)
                form[key] = value
        
        username = form.get("username", "")
        code = form.get("code", "")
        
        if verify_backup_code(username, code):
            # Backup code verified, set session flag
            response = {
                "headers": {
                    "Set-Cookie": "mfa_verified=1; Path=/"
                }
            }
        else:
            # Invalid code, show error
            backup_page = generate_backup_verify_page(username, "Invalid backup code")
            response = {
                "status": 200,
                "headers": {
                    "Content-Type": "text/html"
                },
                "body": backup_page
            }
        
        print(json.dumps(response))
        return
    
    # Handle backup code page
    elif path == "/mfa/backup":
        backup_page = generate_backup_verify_page(user)
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "text/html"
            },
            "body": backup_page
        }
        print(json.dumps(response))
        return
    
    # Check if MFA is required for this user
    secret, enabled = get_mfa_secret(user)
    if enabled and secret:
        # Check if user has already verified MFA
        cookies = inf.get("headers", {}).get("Cookie", "")
        if "mfa_verified=1" not in cookies:
            # MFA required, redirect to verification page
            verify_page = generate_mfa_verify_page(user)
            response = {
                "status": 200,
                "headers": {
                    "Content-Type": "text/html"
                },
                "body": verify_page
            }
            print(json.dumps(response))
            return
    
    # Return empty response for other requests
    print(json.dumps({}))


if __name__ == "__main__":
    main()
