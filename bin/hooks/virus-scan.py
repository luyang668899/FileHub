#!/usr/bin/env python3

import json
import os
import sys
import subprocess
import tempfile


_ = r"""
virus scanner hook for copyparty

usage as global config:
    --xbu j,c1,bin/hooks/virus-scan.py

parameters explained,
    xbu = execute before upload
    j   = this hook needs upload information as json (not just the filename)
    c1  = this hook returns json on stdout, so tell copyparty to read that

usage as a volflag (per-volume config):
    -v srv/inc:inc:r:rw,ed:c,xbu=j,c1,bin/hooks/virus-scan.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

    (share filesystem-path srv/inc as volume /inc,
     readable by everyone, read-write for user 'ed',
     running this plugin on all uploads with the params explained above)

This hook scans uploaded files for viruses using ClamAV.

Requirements:
- clamscan (from ClamAV package)
"""

# Check if clamscan is available
try:
    subprocess.run(["clamscan", "--version"], capture_output=True, check=True)
    HAS_CLAMSCAN = True
except (subprocess.SubprocessError, FileNotFoundError):
    HAS_CLAMSCAN = False
    print("clamscan not found, virus scanning will be disabled", file=sys.stderr)

# List of file extensions to skip scanning (optional)
SKIP_EXTENSIONS = ["txt", "md", "json", "xml", "csv"]

# Path to ClamAV database (optional, leave empty to use default)
CLAMAV_DB = ""

def scan_file(file_path):
    """Scan file for viruses using ClamAV"""
    if not HAS_CLAMSCAN:
        return {"clean": True, "message": "ClamAV not available, skipping scan"}
    
    try:
        # Build clamscan command
        cmd = ["clamscan", "--infected", "--no-summary"]
        if CLAMAV_DB:
            cmd.extend(["--database", CLAMAV_DB])
        cmd.append(file_path)
        
        # Run scan
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False
        )
        
        # Parse results
        if result.returncode == 0:
            # No viruses found
            return {"clean": True, "message": "No viruses found"}
        elif result.returncode == 1:
            # Viruses found
            return {"clean": False, "message": result.stdout.strip()}
        else:
            # Error occurred
            return {"clean": True, "message": f"Scan error: {result.stderr.strip()}"}
    except Exception as e:
        print(f"Error scanning file: {e}", file=sys.stderr)
        return {"clean": True, "message": f"Scan error: {str(e)}"}

def main():
    # Read upload information from copyparty
    inf = json.loads(sys.argv[1])
    vpath = inf["vp"]
    
    # Extract file extension
    try:
        _, ext = vpath.rsplit(".", 1)
        ext = ext.lower()
    except:
        ext = ""
    
    # Skip scanning certain file types
    if ext in SKIP_EXTENSIONS:
        print(json.dumps({}))
        return
    
    # For xbu hook, we need to create a temporary file from stdin
    # because the file hasn't been saved yet
    if "xbu" in inf.get("hook", ""):
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='wb', delete=False) as temp:
            temp_path = temp.name
            # Read file content from stdin
            temp.write(sys.stdin.buffer.read())
        
        # Scan the temporary file
        scan_result = scan_file(temp_path)
        
        # Clean up
        try:
            os.unlink(temp_path)
        except:
            pass
    else:
        # For xau hook, the file already exists
        file_path = inf.get("path", "")
        if not file_path or not os.path.exists(file_path):
            print(json.dumps({}))
            return
        
        # Scan the file
        scan_result = scan_file(file_path)
    
    # Check scan result
    if not scan_result["clean"]:
        # Virus found, reject upload
        response = {
            "reject": True,
            "message": f"Virus detected: {scan_result['message']}"
        }
        print(json.dumps(response))
    else:
        # No virus found, allow upload
        print(json.dumps({}))


if __name__ == "__main__":
    main()
